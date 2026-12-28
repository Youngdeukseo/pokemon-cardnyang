from pathlib import Path
from src.history import price_change, stock_change
from src.models import Card
from src.parsers import parse_series_html

def card(**kw):
    data=dict(card_id="S:001",name="피카츄",number="001/100",series_name="샘플",series_code="S",cardnyang_price=1200,sold_out=False,checked_at="2026-01-01T00:00:00+09:00"); data.update(kw); return Card(**data)

def test_sample_parsing():
    html=Path("../fixtures/sample-series.html").read_text(encoding="utf-8"); result=parse_series_html(html,{"code":"S","name":"샘플","url":"https://cardnyang.com/s"},"now")
    assert result[0].name=="피카츄" and result[0].number=="001/100" and result[0].cardnyang_price==1200 and result[0].sold_out is False

def test_price_and_stock_history():
    old,new=card(),card(cardnyang_price=1500,sold_out=True,checked_at="2026-01-15T00:00:00+09:00")
    assert price_change(old,new).change_amount==300 and price_change(old,new).change_rate==25.0 and stock_change(old,new).new_sold_out is True

