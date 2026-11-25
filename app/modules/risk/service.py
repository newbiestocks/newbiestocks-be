"""Estimasi posisi long deterministik; tidak mengirim order."""
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP, localcontext
from fastapi import HTTPException
from app.modules.auth import repository as auth_repository
from app.modules.auth import service as auth_service

def authorize(token):
    user = auth_service.current_user(token)
    if not user: raise HTTPException(401, 'Silakan login')
    _, permissions = auth_repository.account_permissions(user['id'])
    if 'risk.calculate' not in permissions: raise HTTPException(403, 'Anda tidak memiliki izin kalkulator risiko')
    return user['id']

def calculate(p):
    with localcontext() as ctx:
        ctx.prec = 60  # Perhitungan desimal tidak bergantung floating point.
        buy = p.entry * (Decimal(1) + p.slippage_fraction) * (Decimal(1) + p.buy_fee_fraction)
        sell = p.stop * (Decimal(1) - p.slippage_fraction) * (Decimal(1) - p.sell_fee_fraction)
        risk_per_share = buy - sell
        risk_budget = p.equity * p.risk_fraction
        allocation_budget = p.equity * p.max_allocation_fraction
        lot_cost = buy * p.lot_size
        lot_risk = risk_per_share * p.lot_size
        limits = {
            'risk': int((risk_budget / lot_risk).to_integral_value(rounding=ROUND_DOWN)),
            'cash': int((p.cash / lot_cost).to_integral_value(rounding=ROUND_DOWN)),
            'allocation': int((allocation_budget / lot_cost).to_integral_value(rounding=ROUND_DOWN)),
            'liquidity': p.max_liquid_shares // p.lot_size,
        }
        lots = min(limits.values())
        shares = lots * p.lot_size
        def money(value): return str(value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
        return {'lots': lots, 'shares': shares, 'estimated_entry_cost': money(buy * shares), 'estimated_loss_at_stop': money(risk_per_share * shares), 'risk_budget': money(risk_budget), 'allocation_budget': money(allocation_budget), 'limits_lots': {name: str(value) for name, value in limits.items()}, 'limiting_factors': [name for name, value in limits.items() if value == lots], 'assumptions': 'Simulasi long dengan fee dan slippage tetap; tidak menjamin harga eksekusi atau membatasi kerugian aktual.'}
