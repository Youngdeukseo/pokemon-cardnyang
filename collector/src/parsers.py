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
    if any(word in normalized for word in ("품절", "soldout", "outofstock")): return True
    if any(word in normalized for word in ("판매중", "구매하기", "addtocart", "instock")): return False
    return None

def parse_series_html(html, series, checked_at):
    soup = BeautifulSoup(html, "html.parser")
    products = soup.select(".product, .prdList > li, li.xans-record-, [data-card-number]")
    if not products: raise ParseError("empty_page_or_structure_changed")
    cards = []
    for product in products:
        text = product.get_text(" ", strip=True)
        number = product.get("data-card-number") or _first_text(product, [".card-number", ".number", ".prdModel"])
        name = product.get("data-card-name") or _first_text(product, [".card-name", ".name", ".prdName", "a"])
        if not number or not name: continue
        image = product.select_one("img"); link = product.select_one("a[href]")
        source_url = link.get("href", "") if link else series["url"]
        if source_url.startswith("/"): source_url = series.get("source_base_url", "https://cardnyang.com").rstrip("/") + source_url
        cards.append(Card(card_id=f"{series['code']}:{number}", name=name, number=number, series_name=series["name"], series_code=series["code"], card_type=_first_text(product, [".card-type", ".type"]), rarity=_first_text(product, [".rarity", ".grade"]), artist=_first_text(product, [".artist", ".author"]), cardnyang_price=parse_price(text), sold_out=parse_sold_out(text), checked_at=checked_at, image_url=image.get("src", "") if image else "", source_url=source_url))
    if not cards: raise ParseError("price_or_card_fields_not_found")
    return cards

