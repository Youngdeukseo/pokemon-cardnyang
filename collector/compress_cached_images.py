import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image


def safe_id(card_id):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", card_id)


def main():
    source = json.loads(Path("cards-current.json").read_text(encoding="utf-8"))
    cache_dir = Path("app/public/images")
    def convert(card):
        key = safe_id(card["card_id"])
        target = cache_dir / f"{key}.webp"
        converted = False
        if not target.exists():
            candidates = list(cache_dir.glob(f"{key}.*"))
            if candidates:
                image = Image.open(candidates[0])
                image.thumbnail((500, 700), Image.Resampling.LANCZOS)
                if "A" in image.getbands():
                    image.save(target, "WEBP", quality=72, method=4)
                else:
                    image.convert("RGB").save(target, "WEBP", quality=72, method=4)
                candidates[0].unlink()
                converted = True
        if target.exists():
            card["image_url"] = f"images/{target.name}"
        return card, converted

    converted = 0
    with ThreadPoolExecutor(max_workers=3) as pool:
        for index, (card, did_convert) in enumerate(pool.map(convert, source.get("cards", [])), 1):
            if did_convert: converted += 1
            if index % 100 == 0 or index == len(source.get("cards", [])):
                print(f"{index}/{len(source['cards'])} converted={converted}", flush=True)
    Path("app/public/data/cards.json").write_text(json.dumps({"cards": source["cards"]}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"converted={converted} cached={sum(1 for card in source['cards'] if str(card.get('image_url','')).startswith('images/'))}")


if __name__ == "__main__":
    main()
