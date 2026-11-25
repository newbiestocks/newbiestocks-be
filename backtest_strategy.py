"""Backtest SMA crossover yang bebas look-ahead, read-only, dan satu sumber data."""
from __future__ import annotations

import argparse
import json
from datetime import date
from decimal import Decimal, localcontext
from statistics import pstdev

from sqlalchemy import text

from app.db.connection import get_engine


D = Decimal
BPS = D("10000")


def _quant(value: Decimal | None, places: str = "0.0001"):
    return value.quantize(D(places)) if value is not None else None


def _metrics(equity_curve: list[Decimal], daily_returns: list[Decimal], sessions: int):
    if not equity_curve:
        return {
            "total_return_pct": None, "cagr_pct": None, "annualized_volatility_pct": None,
            "sharpe_zero_rf": None, "max_drawdown_pct": None,
        }
    total_return = equity_curve[-1] / equity_curve[0] - 1
    cagr = (equity_curve[-1] / equity_curve[0]) ** (D("252") / D(max(sessions, 1))) - 1 if equity_curve[-1] > 0 else None
    volatility = D(str(pstdev([float(item) for item in daily_returns]) * (252 ** 0.5))) if len(daily_returns) >= 2 else None
    mean_return = sum(daily_returns, D("0")) / len(daily_returns) if daily_returns else None
    sharpe = D(str((float(mean_return) / pstdev([float(item) for item in daily_returns])) * (252 ** 0.5))) if len(daily_returns) >= 2 and pstdev([float(item) for item in daily_returns]) > 0 else None
    peak = equity_curve[0]
    drawdown = D("0")
    for value in equity_curve:
        peak = max(peak, value)
        if peak > 0:
            drawdown = min(drawdown, value / peak - 1)
    return {
        "total_return_pct": _quant(total_return * 100),
        "cagr_pct": _quant(cagr * 100) if cagr is not None else None,
        "annualized_volatility_pct": _quant(volatility * 100) if volatility is not None else None,
        "sharpe_zero_rf": _quant(sharpe, "0.00001") if sharpe is not None else None,
        "max_drawdown_pct": _quant(drawdown * 100),
    }


def run_backtest(
    symbol: str,
    source: str,
    start: date | None = None,
    end: date | None = None,
    fast_window: int = 20,
    slow_window: int = 50,
    initial_cash: Decimal = D("100000000"),
    fee_bps: Decimal = D("15"),
    slippage_bps: Decimal = D("10"),
):
    if fast_window < 2 or slow_window <= fast_window or slow_window > 250:
        raise ValueError("Window harus memenuhi 2 <= fast_window < slow_window <= 250")
    if initial_cash <= 0 or fee_bps < 0 or slippage_bps < 0:
        raise ValueError("Modal harus positif; fee dan slippage tidak boleh negatif")
    if fee_bps + slippage_bps >= BPS:
        raise ValueError("Total biaya transaksi harus di bawah 10000 bps")

    with localcontext() as context:
        context.prec = 60
        with get_engine().connect() as connection:
            rows = connection.execute(text("""
                SELECT symbol, market_date, close_price, source, source_timestamp, fetched_at
                FROM market_close
                WHERE symbol=:symbol AND source=:source
                  AND (CAST(:start AS date) IS NULL OR market_date >= :start)
                  AND (CAST(:end AS date) IS NULL OR market_date <= :end)
                ORDER BY market_date, id
            """), {
                "symbol": symbol, "source": source, "start": start, "end": end,
            }).mappings().all()

        # Satu candle per sesi diperlukan; konflik tidak diselesaikan dengan memilih harga arbitrer.
        candles = {}
        duplicates = []
        for row in rows:
            day = row["market_date"]
            if day in candles:
                duplicates.append(str(day))
            candles[day] = row
        if duplicates:
            raise ValueError(f"Ada candle duplikat untuk tanggal: {', '.join(sorted(set(duplicates))[:10])}")
        ordered = [candles[day] for day in sorted(candles)]
        if len(ordered) < slow_window + 2:
            raise ValueError(f"Data tidak cukup: perlu minimal {slow_window + 2} sesi, tersedia {len(ordered)}")

        prices = [D(row["close_price"]) for row in ordered]
        if any(price <= 0 for price in prices):
            raise ValueError("Harga penutupan harus positif")
        cost_rate = (fee_bps + slippage_bps) / BPS
        strategy_equity = initial_cash
        benchmark_equity = initial_cash
        strategy_curve = []
        benchmark_curve = []
        strategy_returns = []
        benchmark_returns = []
        position = 0
        trade_count = 0
        total_turnover = D("0")
        invested_sessions = 0
        start_index = slow_window - 1

        # Signal pada close hari i hanya digunakan untuk return close(i) -> close(i+1).
        # Biaya perubahan posisi dikenakan pada close i, sebelum return sesi berikutnya.
        for i in range(start_index, len(prices) - 1):
            fast_sma = sum(prices[i - fast_window + 1:i + 1], D("0")) / fast_window
            slow_sma = sum(prices[i - slow_window + 1:i + 1], D("0")) / slow_window
            target = 1 if fast_sma > slow_sma else 0
            turnover = abs(target - position)
            previous_strategy_equity = strategy_equity
            if turnover:
                trade_count += 1
                total_turnover += D(turnover)
                strategy_equity *= D("1") - cost_rate * turnover
            position = target
            if position:
                invested_sessions += 1

            daily_market_return = prices[i + 1] / prices[i] - 1
            strategy_equity *= D("1") + D(position) * daily_market_return
            strategy_return = strategy_equity / previous_strategy_equity - 1 if previous_strategy_equity else D("0")
            strategy_returns.append(strategy_return)
            strategy_curve.append(strategy_equity)

            previous_benchmark = benchmark_equity
            if i == start_index:
                benchmark_equity *= D("1") - cost_rate
            benchmark_equity *= D("1") + daily_market_return
            benchmark_returns.append(benchmark_equity / previous_benchmark - 1 if previous_benchmark else D("0"))
            benchmark_curve.append(benchmark_equity)

        if not strategy_curve:
            raise ValueError("Tidak ada sesi yang dapat dihitung setelah warm-up")

        return {
            "symbol": symbol,
            "source": source,
            "strategy": "sma_crossover_long_cash",
            "parameters": {
                "fast_window": fast_window, "slow_window": slow_window,
                "initial_cash": str(initial_cash), "fee_bps_per_side": str(fee_bps),
                "slippage_bps_per_side": str(slippage_bps),
                "total_cost_bps_per_side": str(fee_bps + slippage_bps),
            },
            "period": {
                "first_signal_date": str(ordered[start_index]["market_date"]),
                "last_execution_return_date": str(ordered[-1]["market_date"]),
                "source_first_date": str(ordered[0]["market_date"]),
                "source_last_date": str(ordered[-1]["market_date"]),
                "input_sessions": len(ordered),
                "evaluated_returns": len(strategy_returns),
            },
            "strategy_result": {
                "ending_equity": str(strategy_equity),
                "metrics": _metrics([initial_cash, *strategy_curve], strategy_returns, len(strategy_returns)),
                "trade_count": trade_count,
                "invested_session_pct": _quant(D(invested_sessions) / D(len(strategy_returns)) * 100),
                "one_way_turnover_events": str(total_turnover),
            },
            "buy_and_hold_benchmark": {
                "ending_equity": str(benchmark_equity),
                "metrics": _metrics([initial_cash, *benchmark_curve], benchmark_returns, len(benchmark_returns)),
            },
            "provenance": {
                "source": source,
                "price_field": "close_price",
                "latest_source_timestamp": ordered[-1]["source_timestamp"].isoformat() if ordered[-1]["source_timestamp"] else None,
                "latest_fetched_at": ordered[-1]["fetched_at"].isoformat() if ordered[-1]["fetched_at"] else None,
            },
            "status": "historical_backtest_review",
            "limitations": [
                "Signal at close i is applied to the next close-to-close return; no same-bar look-ahead.",
                "Only long/cash exposure; no short selling, leverage, partial fills, or liquidity model.",
                "Fee and slippage are configurable flat basis-point assumptions, not observed broker costs.",
                "Uses unadjusted close prices; corporate actions, dividends, and ticker changes are not reconstructed.",
                "No walk-forward model selection, out-of-sample split, or parameter optimization is performed.",
                "Historical backtest is not a forecast and does not imply future performance."
            ],
        }


def main():
    parser = argparse.ArgumentParser(description="Backtest SMA crossover dari candle tersimpan (read-only).")
    parser.add_argument("symbol")
    parser.add_argument("--source", required=True)
    parser.add_argument("--start", type=date.fromisoformat)
    parser.add_argument("--end", type=date.fromisoformat)
    parser.add_argument("--fast", type=int, default=20)
    parser.add_argument("--slow", type=int, default=50)
    parser.add_argument("--initial-cash", type=Decimal, default=D("100000000"))
    parser.add_argument("--fee-bps", type=Decimal, default=D("15"))
    parser.add_argument("--slippage-bps", type=Decimal, default=D("10"))
    args = parser.parse_args()
    if args.start and args.end and args.start > args.end:
        parser.error("--start tidak boleh melebihi --end")
    result = run_backtest(
        args.symbol.strip().upper(), args.source, args.start, args.end,
        args.fast, args.slow, args.initial_cash, args.fee_bps, args.slippage_bps,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
