import re
from bs4 import BeautifulSoup
from .models import Card

class ParseError(ValueError): pass
PRICE_RE = re.compile(r"([0-9][0-9,]*)\s*원")

def _first_text(node, selectors):
    for selector in selectors:
        found = node.select_one(selector)
        if found and found.get_text(" ", strip=True): return found.get_text(" ", strip=True)
    return ""

def parse_price(text):
    match = PRICE_RE.search(text.replace("₩", ""))
    return int(match.group(1).replace(",", "")) if match else None

def parse_sold_out(text):
    normalized = text.replace(" ", "").lower()
    if any(word in normalized for word in ("품절", "매진", "soldout", "outofstock")): return True
    if any(word in normalized for word in ("판매중", "구매하기", "addtocart", "instock")): return False
    return None

def parse_series_html(html, series, checked_at):
    soup = BeautifulSoup(html, "html.parser")
    products = soup.select(".product, .prdList > li, li.xans-record-, [data-card-number]")
    card_images = soup.select("img.cardboxtablecardimage.obthumbnail[code]")
    if not products and card_images:
        products = [image.find_parent("div", class_="col-sm-2") or image.parent for image in card_images]
    if not products: raise ParseError("empty_page_or_structure_changed")
    cards = []
    for product in products:
        text = product.get_text(" ", strip=True)
        image = product.select_one("img.cardboxtablecardimage.obthumbnail[code]")
        info = product.select_one(".productinfo")
        info_lines = [node.get_text(" ", strip=True) for node in info.select("p")] if info else []
        number = product.get("data-card-number") or _first_text(product, [".card-number", ".number", ".prdModel"]) or (info_lines[1] if len(info_lines) > 1 else "")
        name = product.get("data-card-name") or _first_text(product, [".card-name", ".name", ".prdName", "a"]) or (info_lines[0] if info_lines else "")
        if image and not number:
            number = image.get("code", "")
        if not number or not name: continue
        link = product.select_one("a[href]")
        source_url = link.get("href", "") if link else series["url"]
        if source_url.startswith("/"): source_url = series.get("source_base_url", "https://cardnyang.com").rstrip("/") + source_url
        rarity = _first_text(product, [".rarity", ".grade"])
        if not rarity and info:
            rarity_node = info.select_one("span.cardboxtablecardimage")
            rarity = rarity_node.get_text(" ", strip=True) if rarity_node else ""
        cards.append(Card(card_id=f"{series['code']}:{number}", name=name, number=number, series_name=series["name"], series_code=series["code"], card_type=_first_text(product, [".card-type", ".type"]), rarity=rarity, artist=_first_text(product, [".artist", ".author"]), cardnyang_price=parse_price(text), sold_out=parse_sold_out(text), checked_at=checked_at, image_url=image.get("src", "") if image else "", source_url=source_url))
    if not cards: raise ParseError("price_or_card_fields_not_found")
    return cards

