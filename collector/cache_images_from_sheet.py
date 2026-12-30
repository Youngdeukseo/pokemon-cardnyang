import json
import logging
import time
import urllib.error
import urllib.request
from urllib.parse import urljoin
from pathlib import Path
import re

from .src.image_cache import cache_image
from .src.sheets import load_previous_cards_from_google_sheets, sync_to_google_sheets

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "data" / "state.json"
IMAGE_DIR = ROOT / "app" / "public" / "images"
OFFICIAL_CARD_PAGES = {
    "S8:S8-110": "https://pokemoncard.co.kr/cards/detail/BS2021018110",
    "S11a:S11a-025": "https://pokemoncard.co.kr/cards/detail/BS2022016025",
}

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def cached_image_path(card_id):
    safe_id = re.sub(r"[^A-Za-z0-9._-]+", "_", card_id)
    return IMAGE_DIR / f"{safe_id}.webp"


def official_image_url(card_id):
    page_url = OFFICIAL_CARD_PAGES.get(card_id)
    if not page_url:
        return ""
    request = urllib.request.Request(page_url, headers={"User-Agent": "pokemon-cardnyang-image-cache/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        html = response.read().decode(response.headers.get_content_charset() or "utf-8", errors="replace")
    patterns = [
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)',
        r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)',
        r'<img[^>]+src=["\']([^"\']+)',
    ]
    for pattern in patterns:
        for match in __import__("re").findall(pattern, html, __import__("re").I):
            candidate = urljoin(page_url, match)
            if "/cards/" not in candidate and candidate.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                return candidate
    return ""


def main():
    cards = load_previous_cards_from_google_sheets()
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    downloaded = 0
    skipped = 0
    failed = 0
    total = len(cards)
    for index, (card_id, card) in enumerate(cards.items(), 1):
        before = card.get("image_url", "")
        was_cached = cached_image_path(card_id).is_file() and cached_image_path(card_id).stat().st_size > 0
        try:
            after = cache_image(before, card_id, IMAGE_DIR)
            if card_id in OFFICIAL_CARD_PAGES and not after.startswith("images/"):
                official_url = official_image_url(card_id)
                if official_url:
                    after = cache_image(official_url, card_id, IMAGE_DIR)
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
        # Existing cached files never make a network request, so do not delay
        # for them. Keep a small pause only after a real cache miss/request.
        if not was_cached:
            time.sleep(0.25)

    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps({"cards": cards, "price_history": [], "stock_history": [], "failures": [], "run_log": {"status": "success", "image_downloaded": downloaded, "image_failed": failed}}, ensure_ascii=False, indent=2), encoding="utf-8")
    sync_to_google_sheets(list(cards.values()), [], [], {"checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "status": "image_cache", "failure_count": failed})
    logging.info("image_cache_done total=%d downloaded=%d skipped=%d failed=%d", total, downloaded, skipped, failed)


if __name__ == "__main__":
    main()
