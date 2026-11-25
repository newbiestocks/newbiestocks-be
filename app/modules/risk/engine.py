"""Pemeriksaan risiko deterministik untuk simulasi; tanpa akses database atau ML."""
from decimal import Decimal, ROUND_HALF_UP, localcontext

class RiskError(ValueError):
    """Masukan/order tidak memenuhi batas risiko yang dikonfigurasi."""

def validate_paper_order(account, order):
    if order.quantity % account['lot_size'] != 0:
        raise RiskError('Jumlah saham harus kelipatan ukuran lot akun')
    if order.liquid_shares is None or order.quantity > order.liquid_shares:
        raise RiskError('Jumlah melampaui batas likuiditas yang dimasukkan')

def validate_paper_buy(account, order, position_quantity, position_summary, total_cost):
    """Hitung kerugian stop simulasi dan uji kas, posisi, eksposur, dan risiko."""
    with localcontext() as context:
        context.prec = 60
        if position_quantity > 0: raise RiskError('Tutup posisi sebelum membuka kembali simbol yang sama')
        if position_summary['count'] >= account['max_positions']: raise RiskError('Batas jumlah posisi tercapai')
        book_equity = account['cash'] + position_summary['total_cost']
        stop_fill = (order.stop_price * (Decimal(1) - account['slippage'])).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        stop_gross = (stop_fill * order.quantity).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        stop_fee = (stop_gross * account['sell_fee']).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        risk = total_cost - (stop_gross - stop_fee)
        if stop_fill <= 0 or risk <= 0: raise RiskError('Stop tidak menghasilkan risiko yang valid')
        if total_cost > account['cash']: raise RiskError('Kas simulasi tidak cukup')
        if total_cost > book_equity * account['max_allocation']: raise RiskError('Melebihi batas alokasi per saham')
        if risk > book_equity * account['risk_fraction']: raise RiskError('Melebihi batas risiko per transaksi')
        if position_summary['total_risk'] + risk > book_equity * account['max_portfolio_risk']: raise RiskError('Melebihi batas risiko portofolio')
        return risk
