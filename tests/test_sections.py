"""Reading each store's top level categories from its site; the markup is
cut down from the real pages (2026-12)."""

import ab
import efresh
import galaxias
import marketin
import masoutis
import mymarket
import xalkiadakis


def test_ab():
    page = '<a href="/c/001">x</a><a href="/c/001001">y</a><a href="/c/023?sort=1">z</a><a href="/c/001/">'
    assert ab.parse_sections(page) == ["001", "023"]


def test_efresh():
    page = (
        r'{\"id\":2,\"parent_id\":null,\"slug\":\"proionta\",\"slug_en\":\"products\"},'
        r'{\"id\":3,\"parent_id\":2,\"slug\":\"trofima\",\"slug_en\":\"groceries\",\"path_slugs\":\"proionta\\\/trofima\"},'
        r'{\"id\":7,\"parent_id\":3,\"slug\":\"zymarika\",\"slug_en\":\"pasta\"},'
        r'{\"id\":2023,\"parent_id\":2,\"slug\":\"vegan-shop\",\"slug_en\":\"vegan-shop\"}'
    )
    assert efresh.parse_sections(page) == ["groceries", "vegan-shop"]


def test_marketin():
    page = (
        '<li class="with-submenu"><a href="https://www.market-in.gr/el-gr/manabikh"><span>'
        '<a href="https://www.market-in.gr/el-gr/manabikh-manabikh-freska-frouta">'
        '<li class="with-submenu"><a href="https://www.market-in.gr/el-gr/kreopoleio-1"><span>'
    )
    assert marketin.parse_sections(page) == ["manabikh", "kreopoleio-1"]


def test_mymarket():
    page = """
    <h2 class="text-2xl"><a href="https://www.mymarket.gr/offers" class="x">
    <h2 class="text-2xl">
        <a href="https://www.mymarket.gr/frouta-lachanika" class="x">
    <li><a href="https://www.mymarket.gr/frouta-lachanika/frouta">
    <h2 class="text-2xl"><a href="https://www.mymarket.gr/epochiaka" class="x">
    """
    assert mymarket.parse_sections(page) == ["frouta-lachanika", "epochiaka"]


def test_xalkiadakis():
    page = "".join(
        f'<a class="dropdown-item"\n   href="https://xalkiadakis.gr/category/{s}">'
        for s in ["epochika", "moro", "epochika-paschalina", "moro-vrefikes-trofes", "kritika-prionta-moro"]
    ) + '<a class="dropdown-item"\n   href="https://xalkiadakis.gr/category/kritika-prionta">'
    assert xalkiadakis.parse_sections(page) == ["epochika", "moro", "kritika-prionta"]


def test_masoutis():
    def entry(header, name, item):
        return {"HeaderMenuItem": header, "HeaderMenuItemDescr": name, "MenuItemcode": item}

    menu = [
        # offers lists the departments themselves
        entry("0", "Προσφορές", "1"),
        entry("0", "Προσφορές", "563"),
        entry("566", "Μανάβικο ", "011615"),
        entry("563", "Dressing", "022120"),
        entry("563", "Dressing", "022126"),
    ]
    assert masoutis.parse_sections(menu) == {"566": "Μανάβικο", "563": "Dressing"}


def test_galaxias():
    data = {"data": {"categoryList": [{"children": [
        {"id": 59, "name": "Τρόφιμα", "include_in_menu": 1},
        {"id": 66, "name": "Έτοιμα Γεύματα ", "include_in_menu": 1},
        {"id": 999, "name": "Κρυφή", "include_in_menu": 0},
    ]}]}}
    assert galaxias.parse_sections(data) == {"59": "Τρόφιμα", "66": "Έτοιμα Γεύματα"}
