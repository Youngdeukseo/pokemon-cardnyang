from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Optional

@dataclass(frozen=True)
class Card:
    card_id: str
    name: str
    number: str
    series_name: str
    series_code: str
    card_type: str = ""
    rarity: str = ""
    artist: str = ""
    cardnyang_price: Optional[int] = None
    sold_out: Optional[bool] = None
    checked_at: str = ""
    image_url: str = ""
    source_url: str = ""
    def to_dict(self): return asdict(self)

@dataclass(frozen=True)
class PriceHistory:
    card_id: str; checked_at: str; previous_price: Optional[int]; new_price: Optional[int]; change_amount: Optional[int]; change_rate: Optional[float]

@dataclass(frozen=True)
class StockHistory:
    card_id: str; checked_at: str; previous_sold_out: Optional[bool]; new_sold_out: Optional[bool]

def now_iso(): return datetime.now().astimezone().isoformat(timespec="seconds")

