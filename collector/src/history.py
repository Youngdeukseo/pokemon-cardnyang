from .models import PriceHistory, StockHistory

def price_change(previous, current):
    if previous is None or previous.cardnyang_price == current.cardnyang_price: return None
    old, new = previous.cardnyang_price, current.cardnyang_price
    rate = None if old in (None, 0) or new is None else round((new-old)/old*100, 4)
    return PriceHistory(current.card_id, current.checked_at, old, new, None if old is None or new is None else new-old, rate)

def stock_change(previous, current):
    if previous is None or previous.sold_out == current.sold_out or current.sold_out is None: return None
    return StockHistory(current.card_id, current.checked_at, previous.sold_out, current.sold_out)

