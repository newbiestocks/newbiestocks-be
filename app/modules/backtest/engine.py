"""Simulasi SMA 5/20 point-in-time dengan asumsi fill penutupan terbatas."""
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP, localcontext
from statistics import pstdev
from pydantic import ValidationError
from app.modules.risk.schema import PositionSizeInput
from app.modules.risk.service import calculate as size_position

JAKARTA = timezone(timedelta(hours=7))
CENT = Decimal('0.01')
STRATEGY_VERSIONS = {'sma_5_20': 'sma_5_20_point_in_time_v3', 'ema_9_21': 'ema_9_21_point_in_time_v1', 'rsi_14_reversion': 'rsi_14_reversion_point_in_time_v1'}

def cash_value(value): return value.quantize(CENT, rounding=ROUND_HALF_UP)

def before_day(day):
    return datetime.combine(day, time.min, tzinfo=JAKARTA).astimezone(timezone.utc)



def _ema(values, period):
    if len(values) < period:
        return None
    result = sum(values[:period], Decimal('0')) / Decimal(period)
    factor = Decimal('2') / Decimal(period + 1)
    for value in values[period:]:
        result += factor * (value - result)
    return result


def _rsi(values, period=14):
    if len(values) < period + 1:
        return None
    changes = [values[index] - values[index - 1] for index in range(1, len(values))]
    average_gain = sum((max(change, Decimal('0')) for change in changes[:period]), Decimal('0')) / Decimal(period)
    average_loss = sum((max(-change, Decimal('0')) for change in changes[:period]), Decimal('0')) / Decimal(period)
    for change in changes[period:]:
        average_gain = (average_gain * Decimal(period - 1) + max(change, Decimal('0'))) / Decimal(period)
        average_loss = (average_loss * Decimal(period - 1) + max(-change, Decimal('0'))) / Decimal(period)
    if average_gain == 0 and average_loss == 0:
        return Decimal('50')
    if average_loss == 0:
        return Decimal('100')
    return Decimal('100') - Decimal('100') / (Decimal('1') + average_gain / average_loss)


def run(parameters, bars):
    # Data keputusan harus sudah tersedia sebelum hari eksekusi; bar saat ini hanya harga fill hipotetis.
    with localcontext() as context:
        context.prec = 60
        cash = parameters.initial_cash
        quantity = 0
        cost = Decimal('0')
        stop = None
        previous_above = None
        previous_rsi = None
        curve, trades = [], []
        observed = unavailable = wins = losses = decision_days = invested_days = 0
        benchmark_equity = None
        benchmark_previous_reference = None
        peak = cash
        worst_drawdown = Decimal('0')
        for bar in bars:
            day = bar['market_date']
            cutoff = before_day(day)
            known = [row for row in bars if row['market_date'] < day and row['source_timestamp'] <= cutoff and row['fetched_at'] <= cutoff]
            close_history = [row['close_price'] for row in known]
            above = None
            current_rsi = None
            if parameters.strategy == 'sma_5_20' and len(close_history) >= 20:
                above = sum(close_history[-5:], Decimal('0')) / Decimal('5') > sum(close_history[-20:], Decimal('0')) / Decimal('20')
            elif parameters.strategy == 'ema_9_21' and len(close_history) >= 21:
                fast_ema, slow_ema = _ema(close_history, 9), _ema(close_history, 21)
                above = fast_ema > slow_ema
            elif parameters.strategy == 'rsi_14_reversion':
                current_rsi = _rsi(close_history, 14)
            if parameters.strategy == 'rsi_14_reversion':
                buy_signal = previous_rsi is not None and previous_rsi <= Decimal('30') and current_rsi is not None and current_rsi > Decimal('30')
                sell_signal = current_rsi is not None and current_rsi >= Decimal('55')
                if current_rsi is not None:
                    previous_rsi = current_rsi
                has_decision_history = current_rsi is not None
            else:
                buy_signal = above is True and previous_above is False
                sell_signal = above is False and previous_above is True
                if above is not None:
                    previous_above = above
                has_decision_history = above is not None
            stop_signal = bool(quantity and close_history and close_history[-1] <= stop)
            if day < parameters.start or day > parameters.end: continue
            observed += 1
            decision_days += int(has_decision_history)
            # Harga penutupan hanya digunakan jika telah tersedia paling lambat tengah malam hari berikutnya.
            end_cutoff = before_day(day + timedelta(days=1))
            if bar['source_timestamp'] < cutoff or bar['source_timestamp'] > end_cutoff or bar['fetched_at'] > end_cutoff:
                unavailable += 1
                continue
            reference = cash_value(bar['close_price'])
            if reference <= 0:
                unavailable += 1
                continue
            if quantity and (sell_signal or stop_signal):
                fill = cash_value(reference * (Decimal(1) - parameters.slippage_fraction))
                if fill > 0:
                    gross = cash_value(fill * quantity)
                    fee = cash_value(gross * parameters.sell_fee_fraction)
                    pnl = gross - fee - cost
                    cash += gross - fee
                    wins += int(pnl > 0); losses += int(pnl < 0)
                    trades.append({'date':str(day),'side':'SELL','quantity':quantity,'reference':str(reference),'fill':str(fill),'fee':str(fee),'realized_pnl':str(pnl),'reason':'stop_close' if stop_signal else 'strategy_exit'})
                    quantity = 0; cost = Decimal('0'); stop = None
            elif not quantity and buy_signal and close_history:
                # Ukuran dan limit dihitung dari harga yang diketahui sebelum hari ini.
                prior = cash_value(close_history[-1])
                planned_stop = cash_value(prior * (Decimal(1) - parameters.stop_fraction))
                fill = cash_value(reference * (Decimal(1) + parameters.slippage_fraction))
                if prior > 0 and planned_stop > 0 and planned_stop < prior and fill > planned_stop and fill <= prior:
                    try:
                        sizing = PositionSizeInput(equity=cash,cash=cash,entry=prior,stop=planned_stop,risk_fraction=parameters.risk_fraction,max_allocation_fraction=parameters.max_allocation_fraction,buy_fee_fraction=parameters.buy_fee_fraction,sell_fee_fraction=parameters.sell_fee_fraction,slippage_fraction=parameters.slippage_fraction,lot_size=parameters.lot_size,max_liquid_shares=parameters.max_liquid_shares)
                        candidate = size_position(sizing)['shares']
                    except ValidationError:
                        candidate = 0  # Harga/saldo di luar batas kalkulator tidak dieksekusi.
                    gross = cash_value(fill * candidate)
                    fee = cash_value(gross * parameters.buy_fee_fraction)
                    if candidate > 0 and gross + fee <= cash:
                        cash -= gross + fee; quantity = candidate; cost = gross + fee; stop = planned_stop
                        trades.append({'date':str(day),'side':'BUY','quantity':quantity,'reference':str(reference),'fill':str(fill),'fee':str(fee),'stop':str(stop),'reason':'strategy_entry_limit'})
            if benchmark_equity is None:
                benchmark_equity = parameters.initial_cash * (Decimal('1') - parameters.buy_fee_fraction - parameters.slippage_fraction)
            elif benchmark_previous_reference and benchmark_previous_reference > 0:
                benchmark_equity *= reference / benchmark_previous_reference
            benchmark_previous_reference = reference
            if quantity:
                invested_days += 1
            equity = cash_value(cash + quantity * reference)
            peak = max(peak, equity)
            drawdown = (peak - equity) / peak if peak else Decimal('0')
            worst_drawdown = max(worst_drawdown, drawdown)
            curve.append({'date':str(day),'equity':str(equity)})
        complete = observed > 0 and unavailable == 0 and len(curve) > 0 and decision_days > 0
        ending = Decimal(curve[-1]['equity']) if curve else None
        percent = lambda value: str((value * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
        realized = [Decimal(item['realized_pnl']) for item in trades if item['side'] == 'SELL']
        positive_pnl = sum((item for item in realized if item > 0), Decimal('0'))
        negative_pnl = sum((item for item in realized if item < 0), Decimal('0'))
        win_rate = Decimal(wins) / Decimal(len(realized)) if realized else None
        profit_factor = positive_pnl / abs(negative_pnl) if negative_pnl < 0 else None
        daily_returns = []
        equity_values = [parameters.initial_cash] + [Decimal(item['equity']) for item in curve]
        for index in range(1, len(equity_values)):
            if equity_values[index - 1] > 0:
                daily_returns.append(equity_values[index] / equity_values[index - 1] - 1)
        annualized_volatility = sharpe = cagr = None
        if len(daily_returns) >= 2:
            daily_volatility = pstdev([float(value) for value in daily_returns])
            annualized_volatility = Decimal(str(daily_volatility * (252 ** 0.5)))
            mean_daily = sum(daily_returns, Decimal('0')) / len(daily_returns)
            if daily_volatility > 0:
                sharpe = Decimal(str(float(mean_daily) / daily_volatility * (252 ** 0.5)))
        if ending is not None and ending > 0 and daily_returns:
            cagr = (ending / parameters.initial_cash) ** (Decimal('252') / Decimal(len(daily_returns))) - 1
        benchmark_return = benchmark_equity / parameters.initial_cash - 1 if benchmark_equity is not None else None
        metrics = {
            'ending_equity': str(ending) if complete else None,
            'return_percent': percent((ending - parameters.initial_cash) / parameters.initial_cash) if complete else None,
            'cagr_percent': percent(cagr) if complete and cagr is not None else None,
            'annualized_volatility_percent': percent(annualized_volatility) if complete and annualized_volatility is not None else None,
            'sharpe_zero_rf': str(sharpe.quantize(Decimal('0.0001'))) if complete and sharpe is not None else None,
            'max_drawdown_percent': percent(worst_drawdown) if complete else None,
            'benchmark_buy_hold_return_percent': percent(benchmark_return) if complete and benchmark_return is not None else None,
            'completed_trades': len(realized),
            'wins': wins,
            'losses': losses,
            'win_rate_percent': percent(win_rate) if win_rate is not None else None,
            'profit_factor': str(profit_factor.quantize(Decimal('0.0001'))) if profit_factor is not None else None,
            'average_realized_pnl_per_trade': str((sum(realized, Decimal('0')) / len(realized)).quantize(CENT)) if realized else None,
            'exposure_percent': percent(Decimal(invested_days) / Decimal(len(curve))) if curve else None,
        }
        return {
            'strategy_version': STRATEGY_VERSIONS[parameters.strategy],
            'strategy': parameters.strategy,
            'status':'complete' if complete else 'incomplete',
            'bars_in_period':observed,
            'bars_unavailable_point_in_time':unavailable,
            'decision_days_with_history':decision_days,
            'equity_curve':curve,
            'trades':trades,
            'metrics':metrics,
            'open_quantity':quantity,
            'assumptions':[
                'Sinyal strategi yang dipilih dihitung hanya dari data yang tersedia sebelum tengah malam Asia/Jakarta pada hari eksekusi.',
                'Pembelian memakai limit berdasarkan penutupan terakhir yang sudah diketahui; fill hipotetis menggunakan penutupan hari berikutnya dan slippage.',
                'Stop diperiksa dari penutupan yang telah diketahui dan dieksekusi secara hipotetis pada penutupan hari berikutnya; gap dan kerugian aktual dapat lebih besar.',
                'Likuiditas adalah batas manual; volume, corporate action, dividen, pajak, perubahan komposisi saham dan antrean order tidak dimodelkan.',
                'Benchmark buy-and-hold dikenakan asumsi biaya masuk dan memakai close harian; biaya likuidasi akhir tidak dimasukkan.',
                'CAGR, volatilitas, Sharpe, win rate, dan profit factor adalah metrik historis; Sharpe memakai risk-free rate nol.',
                'Data yang diimpor setelah hari simulasi tidak dianggap tersedia secara historis. Cakupan tanggal bursa tidak diverifikasi.'
            ]
        }