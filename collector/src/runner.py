import json, logging, re, time, urllib.error, urllib.request
from dataclasses import replace
from pathlib import Path
from .history import price_change, stock_change
from .models import now_iso
from .parsers import ParseError, parse_series_html
log = logging.getLogger("cardnyang")

def save_parse_debug(series_code, html):
    path = Path("collector/debug") / f"{series_code or 'unknown'}.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html[:300000], encoding="utf-8", errors="replace")
    title = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    title_text = re.sub(r"\\s+", " ", title.group(1)).strip() if title else "(no title)"
    log.error("parse_response_debug code=%s html_length=%d title=%s debug_file=%s", series_code, len(html), title_text[:160], path)

def fetch(url, delay_seconds=2):
    time.sleep(delay_seconds)
    request = urllib.request.Request(url, headers={"User-Agent":"pokemon-cardnyang/1.0 (respectful scheduled collector)"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            if response.status != 200: raise RuntimeError(f"http_error:{response.status}")
            body = response.read()
            if not body.strip(): raise RuntimeError("empty_page")
            return body.decode(response.headers.get_content_charset() or "utf-8", errors="replace")
    except urllib.error.HTTPError as exc: raise RuntimeError(f"http_error:{exc.code}") from exc
    except urllib.error.URLError as exc: raise RuntimeError(f"network_error:{type(exc.reason).__name__}") from exc

def load_json(path): return json.loads(Path(path).read_text(encoding="utf-8")) if Path(path).exists() else {}

def collect(config_path, state_path="data/state.json", delay_seconds=2, series_from_sheets=False):
    config, state = load_json(config_path), load_json(state_path); old_cards = state.get("cards", {})
    artist_overrides = load_json(Path(config_path).with_name("artist_overrides.json"))
    if series_from_sheets:
        from .sheets import load_or_seed_series_from_google_sheets
        config["series"] = load_or_seed_series_from_google_sheets(config.get("series", []))
    cards, price_events, stock_events, failures = {}, [], [], []; checked_at = now_iso()
    for series in config.get("series", []):
        try:
            html = fetch(series["url"], delay_seconds)
            for card in parse_series_html(html, {**series, "source_base_url":config.get("source_base_url","https://cardnyang.com")}, checked_at):
                artist = artist_overrides.get(card.number)
                if artist: card = replace(card, artist=artist)
                previous = old_cards.get(card.card_id); previous_obj = type("Previous", (), previous) if previous else None
                if event := price_change(previous_obj, card): price_events.append(event.__dict__)
                if event := stock_change(previous_obj, card): stock_events.append(event.__dict__)
                cards[card.card_id] = card.to_dict()
        except ParseError as exc:
            save_parse_debug(series.get("code"), html)
            failures.append({"series_code":series.get("code"),"reason":str(exc),"type":"parse_error"})
        except Exception as exc: failures.append({"series_code":series.get("code"),"reason":str(exc),"type":"fetch_error"})
    result = {"cards":cards,"price_history":price_events,"stock_history":stock_events,"failures":failures,"run_log":{"checked_at":checked_at,"status":"failed" if failures else "success","failure_count":len(failures)}}
    Path(state_path).parent.mkdir(parents=True, exist_ok=True); Path(state_path).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    return result

