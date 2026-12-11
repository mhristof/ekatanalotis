import html
import json
import re

import catalog
import net

# fallback when the category list can't be read, see discover_sections()
SECTIONS = [
    "eidi-artozacharoplasteioy",
    "freska-froyta-lachanika",
    "fresko-psari-thalassina",
    "fresko-kreas",
    "galata-rofimata-chymoi-psygeioy",
    "giaoyrtia-kremes-galaktos-epidorpia-psygeioy",
    "turokomika-futika-anapliromata",
    "ayga-voytyra-margarines-nopes-zymes-zomoi-psygeioy",
    "allantika",
    "orektika-delicatessen",
    "etoima-geymata",
    "katepsygmena",
    "kava",
    "anapsyktika-nera-chymoi",
    "xiroi-karpoi-snak",
    "mpiskota-sokolates-zacharodi",
    "eidi-proinoy-rofimata",
    "vrefikes-paidikes-trofes",
    "trofima-pantopoleioy",
    "trofes-eidi-gia-katoikidia",
    "eidi-mias-chrisis-eidi-parti",
    "chartika-panes-servietes",
    "kallyntika-eidi-prosopikis-ygieinis",
    "aporrypantika-eidi-katharismoy",
    "eidi-oikiakis-chrisis",
    "chartopoleio",
]

# one tile per product, since the 2026-12 redesign:
# <div class="product extras-container" ... data-plugin-analyticsevent="[{...view_item_list...}]">
TILE = re.compile(r'<div class="product[ "][^>]*?data-plugin-analyticsevent="([^"]*)"')
# <div class="priceAnagogis"> ... 7,87&#x20AC;<span class="suffix">/&#x3BB;&#x3AF;&#x3C4;&#x3C1;&#x3BF;</span>
UNIT_PRICE = re.compile(
    r'class="priceAnagogis">.*?visually-hidden">[^<]*</span>\s*([^<]*)<span class="suffix">([^<]*)</span>',
    re.DOTALL,
)


# <a href="/katigories/kava/.../les-romarins-...-750ml-1416642/" class="product__title">
PRODUCT_LINK = re.compile(r'<a href="(/katigories/[^"]+)"\s+class="product__title"')


def legacy_escape(text):
    """The name as the old site wrote it, and so as the price csvs have it
    since 2023: Greek as is, but &, ', ", <, > and Latin-1 characters
    (e.g. &#233; for é) as entities. The new site encodes every non-ASCII
    character; keep the csvs comparable across the redesign."""
    out = []

    for c in text:
        if c in "&'\"<>" or 160 <= ord(c) <= 255:
            out.append({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}.get(c, f"&#{ord(c)};"))
        else:
            out.append(c)

    return "".join(out)


def parse(html_content):
    rows = []
    tiles = list(TILE.finditer(html_content))

    for i, tile in enumerate(tiles):
        events = json.loads(html.unescape(tile.group(1)))
        item = events[0]["data"]["ecommerce"]["items"][0]
        block = html_content[tile.end() : tiles[i + 1].start() if i + 1 < len(tiles) else None]
        name = html.unescape(item["item_name"])
        details = {
            "name": name,
            "brand": item.get("item_brand"),
            "category": item.get("item_category"),
        }
        unit_price = UNIT_PRICE.search(block)
        link = PRODUCT_LINK.search(block)

        if link:
            details["url"] = "https://www.sklavenitis.gr" + html.unescape(link.group(1))

        if unit_price:
            details["unit_price"] = catalog.price(html.unescape(unit_price.group(1)))
            details["unit"] = catalog.unit(html.unescape(unit_price.group(2)))

        rows.append([item["item_id"], legacy_escape(name), float(item["price"]), details])

    return rows


def fetch_page(section, page):
    # /<section>/ redirects here and drops ?pg, so every page would be page 1
    return parse(net.get_text(f"https://www.sklavenitis.gr/katigories/{section}/?pg={page}"))


# <a href="/katigories/kava/pota/" class="catNav__subLink ">: the section
# is the first path segment
SECTION_LINK = re.compile(r'href="/katigories/([a-z0-9-]+)/')


def parse_sections(html_content):
    return list(dict.fromkeys(SECTION_LINK.findall(html_content)))


def discover_sections():
    return net.discover(
        "sklavenitis",
        lambda: parse_sections(net.get_text("https://www.sklavenitis.gr/katigories/")),
        SECTIONS,
    )


def sklavenitis(sections=None, max_pages=None):
    # the redesigned site (2026-12) answers 403 to the default 16 requests
    # in flight, which the old one never did
    return net.crawl(
        "sklavenitis",
        sections or discover_sections(),
        fetch_page,
        max_pages,
        page_workers=2,
        section_workers=2,
    )
