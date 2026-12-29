import json
import logging
import time
import urllib.error
import urllib.request
from pathlib import Path

from .src.image_cache import cache_image
from .src.sheets import load_previous_cards_from_google_sheets, sync_to_google_sheets

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "data" / "state.json"
IMAGE_DIR = ROOT / "app" / "public" / "images"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def main():
    cards = load_previous_cards_from_google_sheets()
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    downloaded = 0
    skipped = 0
    failed = 0
    total = len(cards)
    for index, (card_id, card) in enumerate(cards.items(), 1):
        before = card.get("image_url", "")
        try:
            after = cache_image(before, card_id, IMAGE_DIR)
            card["image_url"] = after
            if after.startswith("images/"):
                if after != before:
                    downloaded += 1
                else:
                    skipped += 1
            else:
                failed += 1
        except (OSError, urllib.error.URLError, RuntimeError) as exc:
            failed += 1
            logging.warning("image_failed card_id=%s reason=%s", card_id, type(exc).__name__)
        if index % 50 == 0 or index == total:
            logging.info("image_progress=%d/%d downloaded=%d skipped=%d failed=%d", index, total, downloaded, skipped, failed)
        time.sleep(0.25)

    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps({"cards": cards, "price_history": [], "stock_history": [], "failures": [], "run_log": {"status": "success", "image_downloaded": downloaded, "image_failed": failed}}, ensure_ascii=False, indent=2), encoding="utf-8")
    sync_to_google_sheets(list(cards.values()), [], [], {"checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "status": "image_cache", "failure_count": failed})
    logging.info("image_cache_done total=%d downloaded=%d skipped=%d failed=%d", total, downloaded, skipped, failed)


if __name__ == "__main__":
    main()
