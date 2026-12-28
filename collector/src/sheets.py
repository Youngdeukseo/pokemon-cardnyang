import json, os
SHEETS = ["카드 기본정보", "현재 가격", "가격 변동 이력", "품절 이력", "판매 묶음", "자동 수집 실행 로그"]
class SheetsSyncError(RuntimeError): pass

def sync_to_google_sheets(cards, price_history, stock_history, run_log):
    try:
        import gspread
        from google.oauth2.service_account import Credentials
    except ImportError as exc: raise SheetsSyncError("google_sheets_dependencies_missing") from exc
    key_json, sheet_id = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON"), os.environ.get("GOOGLE_SHEETS_ID")
    if not key_json or not sheet_id: raise SheetsSyncError("GOOGLE_SERVICE_ACCOUNT_JSON or GOOGLE_SHEETS_ID missing")
    try:
        credentials = Credentials.from_service_account_info(json.loads(key_json), scopes=["https://www.googleapis.com/auth/spreadsheets"])
        book = gspread.authorize(credentials).open_by_key(sheet_id)
        for name in SHEETS:
            try: book.worksheet(name)
            except gspread.WorksheetNotFound: book.add_worksheet(title=name, rows=1000, cols=30)
        book.worksheet("카드 기본정보").update([list(cards[0].keys())] + [list(c.values()) for c in cards] if cards else [["card_id"]])
        book.worksheet("자동 수집 실행 로그").append_row(list(run_log.values()))
    except Exception as exc: raise SheetsSyncError("google_sheets_write_failed") from exc

