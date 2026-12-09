"""The web version's ad spaces: where they go at each browser width, and reading ads.json."""

import json

from ui.ads import NARROW_MAX, layout_for, load_ads
from ui.web_layout import MAX_CONTENT, column_width, content_width


def test_layout_for_breakpoints():
    assert layout_for(1600) == ("wide", 160)
    assert layout_for(1280) == ("wide", 160)
    assert layout_for(1279) == ("wide", 120)
    assert layout_for(900) == ("wide", 120)
    assert layout_for(899) == ("narrow", 0)
    assert layout_for(390) == ("narrow", 0)
    assert layout_for(None) == ("narrow", 0)  # size not known yet: the phone layout fits anywhere
    assert NARROW_MAX < 900


def test_website_layout_leaves_most_of_the_width_to_the_screens():
    # The ads only take narrow gutters at the edges
    assert content_width(1280, 160) == 1280 - 2 * (160 + 32)
    assert content_width(1000, 120) == 1000 - 2 * (120 + 32)
    assert content_width(2560, 160) == MAX_CONTENT  # very wide screens: the content stops growing
    # Two cards side by side still have room on the smallest computer layout
    assert column_width(900, 120) > 250


def test_load_ads_reads_slots(tmp_path):
    path = tmp_path / "ads.json"
    path.write_text(json.dumps({
        "_about": "notes",
        "left": {"image": "/ads/bakery.png", "link": "https://example.ge"},
        "right": {"image": "", "link": ""},
        "banner": {"image": "/ads/banner.png"},
        "unknown": {"image": "/ads/x.png"},
    }), encoding="utf-8")
    assert load_ads(path) == {
        "left": {"image": "/ads/bakery.png", "link": "https://example.ge"},
        "banner": {"image": "/ads/banner.png", "link": None},
    }


def test_load_ads_falls_back_on_broken_file(tmp_path):
    broken = tmp_path / "ads.json"
    broken.write_text("{ not json", encoding="utf-8")
    assert load_ads(broken) == {}
    assert load_ads(tmp_path / "missing.json") == {}
    broken.write_text('["a list"]', encoding="utf-8")
    assert load_ads(broken) == {}


def test_shipped_ads_file_is_all_for_rent():
    assert load_ads() == {}
