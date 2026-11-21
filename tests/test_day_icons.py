"""Which weather picture each day of the 7-day forecast gets."""

import pytest

from ui.home import day_icon_name


@pytest.mark.parametrize(
    "code, wind, picture",
    [
        (0, 5, "weather_sun.png"),  # clear
        (2, 5, "weather_sun.png"),  # partly cloudy still reads as a sunny day
        (3, 5, "weather_cloud.png"),  # overcast
        (45, 5, "weather_cloud.png"),  # fog
        (61, 5, "weather_rain.png"),
        (95, 40, "weather_rain.png"),  # thunderstorm: rain beats wind
        (73, 5, "weather_snow.png"),
        (0, 35, "weather_wind.png"),  # dry but windy
        (None, 5, "weather_sun.png"),  # no weather type from the service
    ],
)
def test_day_picture(code, wind, picture):
    assert day_icon_name({"code": code, "wind": wind}) == picture


@pytest.mark.parametrize(
    "code, rain_day, picture",
    [
        (61, 0.1, "weather_cloud.png"),  # a trace of drizzle is not a rainy day
        (61, 0.9, "weather_cloud.png"),
        (61, 1.0, "weather_rain.png"),
        (61, 6.0, "weather_rain.png"),
        (73, 0.2, "weather_cloud.png"),  # a few flakes
        (73, 2.0, "weather_snow.png"),
        (3, 0.0, "weather_cloud.png"),
    ],
)
def test_rain_needs_a_real_amount(code, rain_day, picture):
    assert day_icon_name({"code": code, "wind": 5, "rain_day": rain_day}) == picture
