import json, logging, os, re, time, urllib.error, urllib.request
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse
from dataclasses import replace
from pathlib import Path
from .history import price_change, stock_change
from .image_cache import cache_image
from .models import now_iso
from .parsers import ParseError, parse_series_html
log = logging.getLogger("cardnyang")
EXPECTED_TOTALS = {"S1W":75,"S1H":75,"S1A":86,"S2":115,"S2A":86,"S3":119,"S3A":94,"S4":121,"S4A":330,"S5I":91,"S5R":91,"S5A":96,"S6H":95,"S6K":95,"S6A":101,"S7D":90,"S7R":90,"S8":129,"S8A":38,"S8B":293,"S9":127,"S9A":93,"S10P":88,"S10D":88,"S10A":99,"S10B":109,"S11":127,"S11A":94,"S12":125,"S12A":262,"SM1S":73,"SM1M":73,"SM1+":77,"SM2K":62,"SM2L":62,"SM2+":75,"SM3H":64,"SM3N":64,"SM3+":91,"SM4S":62,"SM4A":62,"SM4+":125,"SM5S":78,"SM5M":78,"SM5+":72,"SM6":110,"SM6A":75,"SM6B":86,"SM7":112,"SM7A":73,"SM7B":63,"SM8":111,"SM8A":65,"SM8B":250,"SM9":118,"SM9A":70,"SM9B":69,"SM10":116,"SM10A":69,"SM10B":69,"SM11":115,"SM11A":80,"SM11B":75,"SM12":117,"SM12A":235,"SM30A":89,"SV1S":108,"SV1V":108,"SV1A":103,"SV2D":99,"SV2P":99,"SV2A":210,"SV3":141,"SV3A":92,"SV4K":95,"SV4M":95,"SV4A":360,"SV5K":100,"SV5M":100,"SV5A":96,"SV6":133,"SV6A":94,"SV7":135,"SV7A":94,"SV8":138,"SV8A":237,"SV9":132,"SV9A":92,"SV10":132,"SV11B":174,"SV11W":174,"M1S":92,"M1L":92,"M2":116,"M2A":250,"M3":117,"M4":120,"M5":118,"M6":113,"M6A":176,"MF":44,"MG":38}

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

def page_url(series_url, page):
    parsed = urlparse(series_url)
    query = parse_qs(parsed.query)
    query["page"] = [str(page)]
    return urlunparse(parsed._replace(query=urlencode(query, doseq=True)))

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
            parsed_cards = []
            page_size = int(parse_qs(urlparse(series["url"]).query).get("ln", ["24"])[0])
            configured_page = int(parse_qs(urlparse(series["url"]).query).get("page", ["1"])[0])
            seen_page_cards = set()
            expected = EXPECTED_TOTALS.get(str(series.get("code", "")).upper())
            page_count = max(configured_page, ((expected + page_size - 1) // page_size) if expected else configured_page)
            for page_number in range(1, page_count + 1):
                current_url = page_url(series["url"], page_number)
                try:
                    page_body = html if page_number == configured_page else fetch(current_url, delay_seconds)
                    page_cards = parse_series_html(page_body, {**series, "url": current_url, "source_base_url":config.get("source_base_url","https://cardnyang.com")}, checked_at)
                except (ParseError, RuntimeError):
                    if page_number == 1: raise
                    break
                page_card_ids = {card.card_id for card in page_cards}
                if not page_card_ids or page_card_ids.issubset(seen_page_cards): break
                seen_page_cards.update(page_card_ids)
                parsed_cards.extend(page_cards)
                if len(page_cards) < page_size: break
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
                if os.environ.get("CACHE_IMAGES", "true").lower() == "false":
                    cached_image = previous.get("image_url", "") if previous and str(previous.get("image_url", "")).startswith("images/") else card.image_url
                else:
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

