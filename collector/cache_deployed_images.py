import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from src.image_cache import cache_image


def expected_path(card_id, cache_dir, url):
    safe_id = re.sub(r"[^A-Za-z0-9._-]+", "_", card_id)
    return Path(cache_dir) / f"{safe_id}.webp"


def main(source):
    payload = json.loads(Path(source).read_text(encoding="utf-8"))
    cards = payload.get("cards", [])
    cache_dir = Path("app/public/images")
    cache_dir.mkdir(parents=True, exist_ok=True)
    downloaded = 0

    def process(card):
        url = card.get("image_url", "")
        target = expected_path(card["card_id"], cache_dir, url) if url.startswith("http") else None
        needs_download = target is not None and not target.exists()
        if needs_download: time.sleep(0.2)
        card["image_url"] = cache_image(url, card["card_id"], cache_dir, card.get("image_url", ""))
        return card, needs_download

    with ThreadPoolExecutor(max_workers=3) as pool:
      for index, (card, needs_download) in enumerate(pool.map(process, cards), 1):
        if needs_download: downloaded += 1
        if index % 100 == 0 or index == len(cards):
            print(f"{index}/{len(cards)} images checked; downloaded={downloaded}", flush=True)
    output = Path("app/public/data/cards.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"cards": cards}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"done cards={len(cards)} downloaded={downloaded} output={output}")


if __name__ == "__main__":
    main(sys.argv[1])
