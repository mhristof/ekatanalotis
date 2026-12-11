import html
import json
import re

import catalog
import net

SECTIONS = [
    "frouta-lachanika",
    "fresko-kreas-psari",
    "galaktokomika-eidi-psygeiou",
    "tyria-allantika-deli",
    "katepsygmena-trofima",
    "mpyres-anapsyktika-krasia-pota",
    "proino-rofimata-kafes",
    "artozacharoplasteio-snacks",
    "trofima",
    "frontida-gia-to-moro-sas",
    "prosopiki-frontida",
    "oikiaki-frontida-chartika",
    "kouzina-mikrosyskeves-spiti",
    "frontida-gia-to-katoikidio-sas",
    "epochiaka",
]


ARTICLE = re.compile(r"<article\b([^>]*)>(.*?)</article>", re.DOTALL)
ITEM_VALUE = re.compile(r'data-google-analytics-item-value="([^"]*)"')
# <span class="font-semibold">1,05€</span> <span>Τιμή λίτρου</span>
# the tile's links to the product page: href="https://www.mymarket.gr/kremmydia-xera-..."
PRODUCT_LINK = re.compile(r'href="(https://www\.mymarket\.gr/[a-z0-9-]+)"')
UNIT_PRICE = re.compile(
    r'class="measure-label-wrapper">\s*<span[^>]*>([^<]*)</span>\s*<span>([^<]*)</span>'
)


def details(data, body):
    unit_price = UNIT_PRICE.search(body)
    # 'Τελ. τιμή' is the product's offer price, not a unit price
    unit = catalog.unit(unit_price.group(2)) if unit_price else None
    categories = [data.get(k) for k in ("category", "category2", "category3")]

    return {
        "brand": data.get("brand"),
        "category": next((c for c in reversed(categories) if c), None),
        "unit_price": catalog.price(unit_price.group(1)) if unit else None,
        "unit": unit or None,
        "url": link.group(1) if (link := PRODUCT_LINK.search(body)) else None,
    }


def parse(html_content):
    rows = []

    for attrs, body in ARTICLE.findall(html_content):
        if 'data-controller="google-analytics"' not in attrs:
            continue

        value = ITEM_VALUE.search(attrs)

        if not value:
            continue

        data = json.loads(html.unescape(value.group(1)))
        price = round(float(data.get("price", "N/A")), 2)
        rows.append(
            [
                data.get("id", "N/A"),
                html.unescape(data.get("name", "N/A")),
                f"{price:.2f}",
                details(data, body),
            ]
        )

    return rows


def fetch_page(section, page):
    url = f"https://www.mymarket.gr/{section}"

    if page > 1:
        url += f"?page={page}"

    return parse(net.get_text(url))


# the top level categories are the headings of the category sitemap:
# <h2 ...><a href="https://www.mymarket.gr/frouta-lachanika" ...>
SECTION = re.compile(r'<h2[^>]*>\s*<a href="https://www\.mymarket\.gr/([a-z0-9-]+)"')


# sitemap headings that list products of the other sections again
NOT_SECTIONS = {"offers"}


def parse_sections(html_content):
    return [s for s in dict.fromkeys(SECTION.findall(html_content)) if s not in NOT_SECTIONS]


def discover_sections():
    return net.discover(
        "mymarket",
        lambda: parse_sections(net.get_text("https://www.mymarket.gr/sitemap/categories-tree")),
        SECTIONS,
    )


def mymarket(sections=None, max_pages=None):
    return net.crawl("mymarket", sections or discover_sections(), fetch_page, max_pages)


def search(text):
    """Rows for the products the site search finds for text, e.g. an EAN."""
    return parse(net.get_text("https://www.mymarket.gr/search", params={"query": text}))
