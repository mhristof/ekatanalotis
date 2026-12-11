import net


def test_paginate_stops_at_first_empty_page():
    pages = {1: [["a"]], 2: [["b"]], 3: [], 4: [["never"]]}
    assert net.paginate(lambda page: pages[page]) == [["a"], ["b"]]


def test_paginate_max_pages():
    assert net.paginate(lambda page: [[page]], max_pages=2) == [[1], [2]]


def test_crawl_skips_failing_section():
    def fetch_page(section, page):
        if section == "bad":
            raise ValueError("boom")
        return [[section, page]] if page == 1 else []

    assert net.crawl("t", ["a", "bad", "b"], fetch_page) == [["a", 1], ["b", 1]]


def test_paginate_concurrent_keeps_page_order():
    import time

    def fetch_page(page):
        time.sleep(0.01 * (5 - page) if page < 5 else 0)
        return [[page]] if page <= 6 else []

    assert net.paginate(fetch_page, workers=4) == [[p] for p in range(1, 7)]


def test_crawl_records_empty_and_failing_sections(monkeypatch):
    monkeypatch.setattr(net, "EMPTY", {})

    def fetch_page(section, page):
        if section == "bad":
            raise ValueError("boom")
        return [[section, page]] if page == 1 and section != "empty" else []

    net.crawl("t", ["a", "bad", "empty"], fetch_page, label=str.upper)

    assert sorted(net.EMPTY["t"]) == ["BAD", "EMPTY"]


def test_discover_uses_the_site(capsys):
    assert net.discover("t", lambda: ["a", "b", "new"], ["a", "b", "gone"]) == ["a", "b", "new"]
    out = capsys.readouterr().out
    assert "::warning::[t] new sections, not in SECTIONS: new" in out
    assert "::warning::[t] sections gone, still in SECTIONS: gone" in out


def test_discover_keeps_names(capsys):
    assert net.discover("t", lambda: {"1": "A", "2": "B"}, {"1": "A", "2": "B"}) == {"1": "A", "2": "B"}
    assert capsys.readouterr().out == ""


def test_discover_falls_back(capsys):
    fallback = ["a", "b", "c", "d"]

    def down():
        raise OSError("down")

    assert net.discover("t", down, fallback) is fallback
    # too few to be the real list, e.g. a changed page or a challenge page
    assert net.discover("t", lambda: ["a"], fallback) is fallback
    assert net.discover("t", lambda: [], fallback) is fallback
    assert capsys.readouterr().out.count("using SECTIONS") == 3
