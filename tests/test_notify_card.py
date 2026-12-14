"""The weather card in notifications and the jungle leaves, drawn with Pillow."""

import io
from types import SimpleNamespace

from PIL import Image

from app import App
from core.fwi import FWIResult
from translations import translate
from ui import notify_card
from ui.leaves import corner
from ui.notify_card import Card, draw_card, fit, runs
from ui.theme import DANGER_COLORS


def card(**changes) -> Card:
    values = dict(place="Isani-Samgori, Tbilisi", temp="9", unit="°C", picture="weather_cloud.png",
                  condition="Cloudy", temp_range="7° ~ 1°", danger_label="Fire danger", danger_word="Very low",
                  danger_colors=DANGER_COLORS["Very low"], message="Rain is expected: take an umbrella.")
    values.update(changes)
    return Card(**values)


def test_card_is_a_2_to_1_png_with_round_corners():
    image = Image.open(io.BytesIO(draw_card(card()))).convert("RGBA")
    assert image.size == (notify_card.WIDTH, notify_card.HEIGHT) == (1080, 540)
    assert image.getpixel((0, 0))[3] == 0  # the corner outside the rounding is see-through
    assert image.getpixel((540, 270))[3] >= 250  # solid inside (256 colours round it a little)


def test_card_stays_small_enough_to_schedule_a_week_of_them():
    assert len(draw_card(card())) < 60_000


def test_georgian_and_long_texts_still_draw():
    long = "იქნება საშიშად ცხელა: შუადღისას მზეზე ნუ იქნებით და დალიეთ წყალი. " * 3
    draw_card(card(place="ისანი-სამგორი, თბილისი " * 3, condition="ღრუბლიანი", danger_word="ძალიან მაღალი",
                   danger_label="ხანძრის საფრთხე", message=long, temp_range=""))


def test_text_is_split_between_the_latin_and_georgian_fonts():
    assert runs("დღეს 9°C, ქარი") == [("georgian", "დღეს "), ("latin", "9°C, "), ("georgian", "ქარი")]


def test_fit_shrinks_then_cuts_with_an_ellipsis():
    size, lines = fit("Rain is expected: take an umbrella.", 400, (32, 29, 26), 900, 2)
    assert size == 32 and len(lines) == 1
    size, lines = fit("word " * 200, 400, (32, 29, 26), 400, 2)
    assert size == 26 and len(lines) == 2 and lines[-1].endswith("…")


def test_card_for_a_forecast_day():
    fake = SimpleNamespace(t=lambda key, **f: translate("en", key, **f), unit="C", city_name=lambda: "Tbilisi")
    day = {"tmax": 7.4, "hours": [1.2, 3.0, 9.0, None], "code": 3, "rain_day": 0.0, "wind": 5,
           "fwi": FWIResult(ffmc=60, dmc=2, dc=20, isi=0.5, bui=3, fwi=0.3)}
    png = App.card_for(fake, day, 9.0, "Rain is expected: take an umbrella.")
    assert png and Image.open(io.BytesIO(png)).size == (1080, 540)
    fake.unit = "F"
    assert App.card_for(fake, {**day, "tmax": None, "hours": []}, 9.0, "x")  # no range known: still a card


def test_leaf_corner_has_leaves_and_see_through_gaps():
    image = corner(120, 120)
    alphas = [image.getpixel((x, y))[3] for x in range(0, 120, 6) for y in range(0, 120, 6)]
    assert max(alphas) > 200 and min(alphas) == 0
    mirrored = corner(120, 120, mirror=True)
    assert mirrored.getpixel((119 - 5, 119 - 5)) == image.getpixel((5, 5))  # turned to the other corner
