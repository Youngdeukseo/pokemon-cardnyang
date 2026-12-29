import json, logging, re, time, urllib.error, urllib.request
from urllib.parse import parse_qs, urljoin, urlparse
from dataclasses import replace
from pathlib import Path
from .history import price_change, stock_change
from .image_cache import cache_image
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

def discover_page_urls(html, series_url):
    """Find all pagination links for the configured Cardnyang series URL."""
    source_set = parse_qs(urlparse(series_url).query).get("set", [""])[0]
    urls = {series_url}
    for href in re.findall(r"href=[\"']([^\"']+)[\"']", html, re.I):
        candidate = urljoin(series_url, href)
        query = parse_qs(urlparse(candidate).query)
        if query.get("set", [""])[0] == source_set and query.get("page"):
            urls.add(candidate)
    return sorted(urls, key=lambda value: int(parse_qs(urlparse(value).query).get("page", ["1"])[0]))

def collect(config_path, state_path="data/state.json", delay_seconds=2, series_from_sheets=False):
    config, state = load_json(config_path), load_json(state_path); old_cards = state.get("cards", {})
    artist_overrides = load_json(Path(config_path).with_name("artist_overrides.json"))
    if series_from_sheets:
        from .sheets import load_or_seed_series_from_google_sheets, load_previous_cards_from_google_sheets
        config["series"] = load_or_seed_series_from_google_sheets(config.get("series", []))
        old_cards.update(load_previous_cards_from_google_sheets())
    # 수집 실패한 시리즈의 기존 카드는 유지한다.
    cards, price_events, stock_events, failures = dict(old_cards), [], [], []; checked_at = now_iso()
    for series in config.get("series", []):
        try:
            html = fetch(series["url"], delay_seconds)
            page_urls = discover_page_urls(html, series["url"])
            page_html = [(series["url"], html)]
            for page_url in page_urls:
                if page_url == series["url"]: continue
                page_html.append((page_url, fetch(page_url, delay_seconds)))
            parsed_cards = []
            for page_url, page_body in page_html:
                parsed_cards.extend(parse_series_html(page_body, {**series, "url": page_url, "source_base_url":config.get("source_base_url","https://cardnyang.com")}, checked_at))
            for card in parsed_cards:
                artist = artist_overrides.get(card.number)
                if artist: card = replace(card, artist=artist)
                previous = old_cards.get(card.card_id); previous_obj = type("Previous", (), previous) if previous else None
                # 품절/매물 없음으로 가격이 표시되지 않아도 마지막 참고가격은 유지한다.
                # 파싱할 수 없는 재고 상태도 기존 상태를 보존해 일시적인 HTML 변형으로 덮어쓰지 않는다.
                if previous:
                    preserved = {}
                    if card.cardnyang_price is None and previous.get("cardnyang_price") is not None:
                        preserved["cardnyang_price"] = previous["cardnyang_price"]
                    if card.sold_out is None and previous.get("sold_out") is not None:
                        preserved["sold_out"] = previous["sold_out"]
                    if preserved: card = replace(card, **preserved)
                cached_image = cache_image(card.image_url, card.card_id, Path("app/public/images"), previous.get("image_url", "") if previous else "")
                if cached_image != card.image_url: card = replace(card, image_url=cached_image)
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

