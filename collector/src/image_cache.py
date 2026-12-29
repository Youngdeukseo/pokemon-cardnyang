import hashlib
import logging
import mimetypes
import re
import urllib.request
from io import BytesIO
from PIL import Image
from pathlib import Path

log = logging.getLogger("cardnyang")


def cache_image(url, card_id, cache_dir, previous_url=""):
    """Cache an image once and return a stable repo-relative path.

    Existing files are never requested again. A failed download keeps the
    previous cached path, or the source URL when no cache exists yet.
    """
    if not url or not url.startswith(("http://", "https://")):
        return url or previous_url
    safe_id = re.sub(r"[^A-Za-z0-9._-]+", "_", card_id)
    filename = f"{safe_id}.webp"
    path = Path(cache_dir) / filename
    relative = f"images/{filename}"
    if path.exists() and path.stat().st_size > 0:
        return relative
    Path(cache_dir).mkdir(parents=True, exist_ok=True)
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "pokemon-cardnyang-image-cache/1.0"})
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read()
            content_type = response.headers.get_content_type()
        if not body or content_type == "text/html":
            raise RuntimeError("image_response_invalid")
        image = Image.open(BytesIO(body))
        if image.width > 700 or image.height > 700:
            image.thumbnail((700, 700), Image.Resampling.LANCZOS)
        if "A" in image.getbands():
            image.save(path, "WEBP", quality=82, method=6)
        else:
            image.convert("RGB").save(path, "WEBP", quality=82, method=6)
        return relative
    except Exception as exc:
        log.warning("image_cache_failed card_id=%s reason=%s", card_id, type(exc).__name__)
        return previous_url or url
