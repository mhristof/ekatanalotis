from unittest import mock

import sklavenitis

PAGE = """
<a href="/katigories/kava/pota/" class="catNav__subLink ">
<a href="/katigories/kava/krasia-sampanies/" class="catNav__subLink ">
<a href="/katigories/chartopoleio/scholika/" class="catNav__subLink ">
<a href="/katigories/" class="catNav__link">
"""


def test_parse_sections():
    assert sklavenitis.parse_sections(PAGE) == ["kava", "chartopoleio"]


def test_discover_sections():
    found = sklavenitis.SECTIONS + ["new-section"]
    page = "".join(f'<a href="/katigories/{s}/x/">' for s in found)

    with mock.patch("net.get_text", return_value=page):
        assert sklavenitis.discover_sections() == found


def test_discover_sections_falls_back():
    # too few sections to be the real list
    with mock.patch("net.get_text", return_value=PAGE):
        assert sklavenitis.discover_sections() == sklavenitis.SECTIONS

    with mock.patch("net.get_text", side_effect=OSError("down")):
        assert sklavenitis.discover_sections() == sklavenitis.SECTIONS


def test_legacy_escape():
    assert sklavenitis.legacy_escape("Café & Τσάι 'x'") == "Caf&#233; &amp; Τσάι &#39;x&#39;"
