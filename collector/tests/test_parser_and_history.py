from pathlib import Path
from src.history import price_change, stock_change
from src.models import Card
from src.parsers import parse_series_html
from src import runner
from src.sheets import _validate_series

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "sample-series.html"

def card(**kw):
    data=dict(card_id="S:001",name="피카츄",number="001/100",series_name="샘플",series_code="S",cardnyang_price=1200,sold_out=False,checked_at="2026-01-01T00:00:00+09:00"); data.update(kw); return Card(**data)

def test_sample_parsing():
    html=FIXTURE.read_text(encoding="utf-8"); result=parse_series_html(html,{"code":"S","name":"샘플","url":"https://cardnyang.com/s"},"now")
    assert result[0].name=="피카츄" and result[0].number=="001/100" and result[0].cardnyang_price==1200 and result[0].sold_out is False

def test_price_and_stock_history():
    old,new=card(),card(cardnyang_price=1500,sold_out=True,checked_at="2026-01-15T00:00:00+09:00")
    assert price_change(old,new).change_amount==300 and price_change(old,new).change_rate==25.0 and stock_change(old,new).new_sold_out is True

def test_missing_price_keeps_last_reference_price(tmp_path, monkeypatch):
    html = FIXTURE.read_text(encoding="utf-8").replace("1,200원", "품절")
    monkeypatch.setattr(runner, "fetch", lambda url, delay_seconds=2: html)
    config = tmp_path / "series.json"; state = tmp_path / "state.json"
    config.write_text('{"series":[{"code":"S","name":"샘플","url":"https://x/good"}]}', encoding="utf-8")
    state.write_text('{"cards":{"S:001/100":{"card_id":"S:001/100","name":"피카츄","number":"001/100","series_name":"샘플","series_code":"S","cardnyang_price":1200,"sold_out":false}}}', encoding="utf-8")
    result = runner.collect(config, state, 0)
    assert result["cards"]["S:001/100"]["cardnyang_price"] == 1200
    assert result["cards"]["S:001/100"]["sold_out"] is True
    assert result["price_history"] == []

def test_failed_series_does_not_stop_other_series(tmp_path, monkeypatch):
    html=FIXTURE.read_text(encoding="utf-8")
    def fake_fetch(url, delay_seconds=2):
        if url.endswith("bad"): raise RuntimeError("http_error:503")
        return html
    monkeypatch.setattr(runner, "fetch", fake_fetch)
    config=tmp_path/"series.json"; state=tmp_path/"state.json"
    config.write_text('{"series":[{"code":"BAD","name":"실패","url":"https://x/bad"},{"code":"GOOD","name":"정상","url":"https://x/good"}]}', encoding="utf-8")
    result=runner.collect(config, state, 0)
    assert result["failures"][0]["series_code"]=="BAD"
    assert "GOOD:001/100" in result["cards"]

def test_sheet_series_urls_are_validated_and_codes_derived():
    result=_validate_series([{"name":"Mega 1","url":"https://cardnyang.com/poketcg/index.php?mode=list&set=poketcgM1L&ln=48&page=1"}])
    assert result[0]["code"]=="M1L"

