import html
import json
import re

import catalog
import net

SECTIONS = [
    "groceries",
    "drinks",
    "personal-care",
    "baby",
    "household",
    "clothing",
    "home",
    "biologika-proionta-bio-corner",
    "vegan-shop",
    "christmas-shop",
]

# products are json objects in the page's script, starting with
#   {"kodikos":"4200001851","title":"Beer Can, Fix (6x330ml) 5+1 Free",...
START = '{"kodikos":'


def products(text):
    decoder = json.JSONDecoder()
    i = text.find(START)

    while i >= 0:
        product, end = decoder.raw_decode(text, i)
        yield product
        i = text.find(START, end)


def details(p):
    attrs = p.get("attrs") or {}
    pkg_unit = (attrs.get("pkg_unit") or {}).get("title")
    categories = p.get("categories_data") or [{}]

    return {
        # the price csv keeps the escaped title
        "name": html.unescape(p["title"]),
        "brand": (attrs.get("developer_id") or {}).get("title"),
        "category": categories[0].get("title_el"),
        "size": f"{p['pkg_value']:g} {pkg_unit}" if p.get("pkg_value") and pkg_unit else None,
        "unit": catalog.unit(pkg_unit) if pkg_unit else None,
        "unit_price": round(p["price_per_unit"], 3) if p.get("price_per_unit") else None,
        # the names are in English, the slug is the Greek name in Latin
        # letters, for matching with the other stores
        "slug": p.get("slug"),
        "url": (p.get("links") or {}).get("web"),
    }


def parse(text):
    return [
        [p["kodikos"], p["title"], float(p["price"]), details(p)]
        for p in products(text)
        if p.get("price")
    ]


def fetch_page(section, page):
    return parse(net.get_text(f"https://www.e-fresh.gr/en/{section}?page={page}"))


# the category tree is json in a javascript string on every page:
# {\"id\":3,\"parent_id\":2,\"slug\":\"trofima\",\"slug_en\":\"groceries\",...
# 2 is "products", the root of the shop's categories
SECTION = re.compile(r'\\"parent_id\\":2,\\"slug\\":\\"[^\\"]*\\",\\"slug_en\\":\\"([^\\"]+)')


def parse_sections(html_content):
    return list(dict.fromkeys(SECTION.findall(html_content)))


def discover_sections():
    return net.discover(
        "efresh", lambda: parse_sections(net.get_text("https://www.e-fresh.gr/en/")), SECTIONS
    )


def efresh(sections=None, max_pages=None):
    return net.crawl("efresh", sections or discover_sections(), fetch_page, max_pages)
