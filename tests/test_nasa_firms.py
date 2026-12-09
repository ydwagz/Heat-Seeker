"""NASA FIRMS helpers: the Georgia filter and the industrial heat check (no network used)."""

import pytest

from core import nasa_firms as firms


def detection(lat, lon, date="2026-11-10"):
    return {"latitude": str(lat), "longitude": str(lon), "acq_date": date, "acq_time": "2250", "frp": "1.0"}


def test_distance_tbilisi_to_kutaisi():
    # About 186 km in a straight line
    assert firms.distance_km(41.7151, 44.8271, 42.2679, 42.6946) == pytest.approx(186, abs=5)


def test_hot_spot_next_to_zestaponi_plant_is_near_an_industrial_site():
    site = firms.nearby_site(42.1242, 43.01351)
    assert site is not None and site["en"] == "Zestaponi Ferroalloy Factory"


def test_field_fire_in_abasha_is_not_near_any_industrial_site():
    assert firms.nearby_site(42.15375, 42.07586) is None


def test_days_seen_counts_different_days_at_the_same_spot_only():
    history = [
        detection(42.1242, 43.0135, "2026-10-26"),
        detection(42.1250, 43.0140, "2026-10-26"),  # same day: counts once
        detection(42.1239, 43.0121, "2026-10-29"),
        detection(42.1242, 43.0135, "2026-11-10"),
        detection(42.2000, 43.2000, "2026-11-01"),  # far away: ignored
    ]
    assert firms.days_seen(42.1242, 43.0135, history) == 3


# A 1° x 1° square standing in for Georgia's outline, [lon, lat] like the real one
SQUARE = [[44.0, 41.0], [45.0, 41.0], [45.0, 42.0], [44.0, 42.0]]


def test_cell_groups_detections_about_a_kilometre_apart():
    assert firms.cell_of(detection(41.701, 44.801)) == firms.cell_of(detection(41.703, 44.799)) == (41.70, 44.80)


def test_km_to_ring_measures_to_the_nearest_edge():
    # 0.1° of latitude north of the southern edge is about 11 km
    assert firms.km_to_ring(41.1, 44.5, SQUARE) == pytest.approx(11.06, abs=0.1)


def test_where_is_is_sure_only_away_from_the_border():
    assert firms.where_is(41.5, 44.5, SQUARE) == "inside"
    assert firms.where_is(40.5, 44.5, SQUARE) == "outside"  # about 55 km south
    assert firms.where_is(41.03, 44.5, SQUARE) == "border"  # 3 km inside
    assert firms.where_is(40.97, 44.5, SQUARE) == "border"  # 3 km outside: OpenStreetMap decides


def test_real_outline_settles_tbilisi_and_yerevan_without_the_internet():
    from ui.geo import GEORGIA
    assert firms.where_is(41.7151, 44.8271, GEORGIA["outline"]) == "inside"  # Tbilisi
    assert firms.where_is(40.1792, 44.4991, GEORGIA["outline"]) == "outside"  # Yerevan


def test_place_book_remembers_names_per_language_and_between_launches():
    book = firms.PlaceBook()
    book.put((41.7, 44.8), "en", {"village": "Mtskheta", "state": "Mtskheta-Mtianeti", "country_code": "ge",
                                  "postcode": "3300", "road": "Main street"})
    again = firms.PlaceBook(book.dumps())  # next launch
    assert again.get((41.7, 44.8), "en") == {"village": "Mtskheta", "state": "Mtskheta-Mtianeti", "country_code": "ge"}
    assert again.get((41.7, 44.8), "ka") is None  # Georgian names are looked up in Georgian


def test_place_book_survives_broken_saved_text_and_forgets_the_oldest(monkeypatch):
    assert firms.PlaceBook("not json").places == {}
    assert firms.PlaceBook("[1, 2]").places == {}
    monkeypatch.setattr(firms, "MAX_SAVED_PLACES", 2)
    book = firms.PlaceBook()
    for lat in (41.1, 41.2, 41.3):
        book.put((lat, 44.0), "en", {"village": str(lat)})
    assert book.get((41.1, 44.0), "en") is None
    assert book.get((41.3, 44.0), "en") == {"village": "41.3"}


def test_look_up_cells_saves_answers_and_shares_them_between_visitors(monkeypatch):
    asked = []

    def fake_look_up(lat, lon, lang="en"):
        asked.append((lat, lon, lang))
        return {"village": "X", "country_code": "ge"}

    monkeypatch.setattr(firms, "look_up_address", fake_look_up)
    monkeypatch.setattr(firms, "SHARED_PLACES", firms.PlaceBook())
    spots = [((41.7, 44.8), "41.701", "44.801"), ((42.27, 42.69), "42.268", "42.694")]
    book = firms.PlaceBook()
    answers = list(firms.look_up_cells(spots, "ka", book))
    assert [cell for cell, _ in answers] == [(41.7, 44.8), (42.27, 42.69)]
    assert asked == [("41.701", "44.801", "ka"), ("42.268", "42.694", "ka")]
    assert book.get((42.27, 42.69), "ka") == {"village": "X", "country_code": "ge"} and book.changed
    # A second visitor of the web version gets the same names without a single request
    other = firms.PlaceBook()
    assert [address for _, address in firms.look_up_cells(spots, "ka", other)] == [
        {"village": "X", "country_code": "ge"}] * 2
    assert len(asked) == 2 and other.changed
    # ...but another language is its own question
    list(firms.look_up_cells(spots[:1], "en", other))
    assert asked[-1] == ("41.701", "44.801", "en")


def test_fetch_fires_is_shared_but_each_caller_gets_copies(monkeypatch):
    downloads = []

    def fake_download(bbox, days, start):
        downloads.append(bbox)
        return [{"latitude": "41.7", "frp": "3.0"}]

    monkeypatch.setattr(firms, "download_fires", fake_download)
    monkeypatch.setattr(firms, "FIRMS_CACHE", firms.TimedCache(600))
    first = firms.fetch_fires()
    first[0]["frp"] = "changed by one visitor"
    assert firms.fetch_fires() == [{"latitude": "41.7", "frp": "3.0"}]
    assert downloads == [firms.GEORGIA_BBOX]


def test_place_name_prefers_the_settlement_and_region():
    assert firms.place_name({"village": "Sagarejo", "state": "Kakheti"}) == "Sagarejo, Kakheti"
    assert firms.place_name({}) == "Georgia"
