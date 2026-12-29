import json, os
from urllib.parse import parse_qs, urlparse
SHEETS = ["카드 기본정보", "현재 가격", "가격 변동 이력", "품절 이력", "판매 묶음", "자동 수집 실행 로그"]
SERIES_SHEET = "시리즈 URL 설정"
class SheetsSyncError(RuntimeError): pass

def _authorize_book():
    try: import gspread
    except ImportError as exc: raise SheetsSyncError("google_sheets_dependencies_missing") from exc
    key_json, sheet_id = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON"), os.environ.get("GOOGLE_SHEETS_ID")
    if not key_json or not sheet_id: raise SheetsSyncError("GOOGLE_SERVICE_ACCOUNT_JSON or GOOGLE_SHEETS_ID missing")
    try:
        from google.oauth2.service_account import Credentials
        credentials = Credentials.from_service_account_info(json.loads(key_json), scopes=["https://www.googleapis.com/auth/spreadsheets"])
        return gspread.authorize(credentials).open_by_key(sheet_id)
    except Exception as exc: raise SheetsSyncError("google_sheets_authorization_failed") from exc

def _validate_series(rows):
    result, seen = [], set()
    for row in rows:
        url = str(row.get("url", "")).strip()
        if not url: continue
        parsed = urlparse(url); query = parse_qs(parsed.query)
        if parsed.netloc != "cardnyang.com" or not parsed.path.startswith("/poketcg/") or "set" not in query:
            raise SheetsSyncError(f"invalid_cardnyang_series_url:{url}")
        code = str(row.get("code", "")).strip() or query["set"][0].removeprefix("poketcg")
        if code in seen: continue
        seen.add(code)
        result.append({"code":code, "name":str(row.get("name", "")).strip() or code, "release_date":row.get("release_date") or None, "url":url})
    if not result: raise SheetsSyncError("series_url_sheet_is_empty")
    return result

def load_or_seed_series_from_google_sheets(config_series):
    """Use the native Google Sheet tab as the URL source; seed it once from config."""
    try:
        import gspread
        book = _authorize_book()
        try:
            worksheet = book.worksheet(SERIES_SHEET)
            rows = worksheet.get_all_records()
            existing = _validate_series(rows) if rows else []
            existing_codes = {row["code"] for row in existing}
            missing = [series for series in config_series if series.get("code") not in existing_codes]
            if missing:
                worksheet.append_rows([[s.get("code", ""), s.get("name", ""), s.get("release_date") or "", s["url"]] for s in missing])
                existing.extend(_validate_series(missing))
            return existing
        except gspread.WorksheetNotFound:
            worksheet = book.add_worksheet(title=SERIES_SHEET, rows=max(100, len(config_series)+1), cols=4)
            worksheet.update([['code','name','release_date','url']] + [[s.get('code',''),s.get('name',''),s.get('release_date') or '',s['url']] for s in config_series])
            return _validate_series(config_series)
    except SheetsSyncError: raise
    except Exception as exc: raise SheetsSyncError("series_url_sheet_read_failed") from exc

def load_previous_cards_from_google_sheets():
    """Read the last published prices so each fresh GitHub runner has history."""
    try:
        book = _authorize_book()
        try:
            rows = book.worksheet("현재 가격").get_all_records()
        except Exception:
            return {}
        previous = {}
        for row in rows:
            card_id = str(row.get("card_id", "")).strip()
            if not card_id: continue
            price = row.get("cardnyang_price")
            try: price = int(float(str(price).replace(",", ""))) if str(price).strip() else None
            except (TypeError, ValueError): price = None
            sold_out = row.get("sold_out")
            if isinstance(sold_out, str):
                sold_out = sold_out.strip().lower() in {"true", "1", "yes", "품절"} if sold_out.strip() else None
            previous[card_id] = {**row, "card_id": card_id, "cardnyang_price": price, "sold_out": sold_out}
        return previous
    except SheetsSyncError: raise
    except Exception as exc: raise SheetsSyncError("google_sheets_previous_price_read_failed") from exc

def sync_to_google_sheets(cards, price_history, stock_history, run_log):
    try:
        import gspread
        book = _authorize_book()
        sheet_cards = []
        public_base = os.environ.get("PUBLIC_BASE_URL", "https://youngdeukseo.github.io/pokemon-cardnyang").rstrip("/")
        for card in cards:
            row = dict(card)
            if str(row.get("image_url", "")).startswith("images/"):
                row["image_url"] = f"{public_base}/{row['image_url']}"
            sheet_cards.append(row)
        for name in SHEETS:
            try: book.worksheet(name)
            except gspread.WorksheetNotFound: book.add_worksheet(title=name, rows=1000, cols=30)
        card_headers = list(sheet_cards[0].keys()) if sheet_cards else ["card_id"]
        _replace_sheet(book.worksheet("카드 기본정보"), card_headers, sheet_cards)
        _replace_sheet(book.worksheet("현재 가격"), card_headers, sheet_cards)
        _append_history(book.worksheet("가격 변동 이력"), price_history, ["card_id", "checked_at", "previous_price", "new_price", "change_amount", "change_rate"])
        _append_history(book.worksheet("품절 이력"), stock_history, ["card_id", "checked_at", "previous_sold_out", "new_sold_out"])
        book.worksheet("자동 수집 실행 로그").append_row(list(run_log.values()))
    except Exception as exc: raise SheetsSyncError("google_sheets_write_failed") from exc

def _replace_sheet(worksheet, headers, rows):
    values = [headers] + [list(row.values()) for row in rows]
    worksheet.clear()
    worksheet.resize(rows=max(1000, len(values) + 10), cols=max(30, len(headers)))
    worksheet.update(values, "A1")

def _append_history(worksheet, rows, headers):
    if not rows: return
    if not worksheet.get_all_values(): worksheet.append_row(headers)
    worksheet.append_rows([list(row.values()) for row in rows])

