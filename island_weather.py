# -*- coding: utf-8 -*-
"""WG Island -- weather for the resting notch.

Pulls the current conditions for Cairo from Open-Meteo (free, no API key) and
caches them to disk for 30 minutes. The fetch runs in a background thread so it
never blocks the Enigma2 main loop; the notch always renders from the last
cached reading and picks up the fresh one on the next tick.
"""
import json
import os
import threading
import time

try:
    from urllib.request import urlopen            # py3
except Exception:                                   # pragma: no cover
    from urllib2 import urlopen

CACHE = "/etc/enigma2/wg_island_weather.json"
TTL = 30 * 60                                       # 30 minutes
_DEFAULT_LATLON = (30.0444, 31.2357)                # Cairo fallback

_URL = ("https://api.open-meteo.com/v1/forecast"
        "?latitude=%.4f&longitude=%.4f"
        "&current=temperature_2m,weather_code"
        "&daily=temperature_2m_max,temperature_2m_min,weather_code"
        "&timezone=auto&forecast_days=3")


def _latlon():
    """Current location from island_pep (shared with prayer times)."""
    try:
        from . import island_pep
        loc = island_pep.get_location()
        return float(loc["lat"]), float(loc["lon"])
    except Exception:
        return _DEFAULT_LATLON

# WMO weather-code -> (short text, glyph)
_CODES = {
    0: ("Clear", u"☀"), 1: ("Mainly clear", u"🌤"), 2: ("Partly cloudy", u"⛅"),
    3: ("Overcast", u"☁"), 45: ("Fog", u"🌫"), 48: ("Rime fog", u"🌫"),
    51: ("Light drizzle", u"🌦"), 53: ("Drizzle", u"🌦"), 55: ("Heavy drizzle", u"🌦"),
    61: ("Light rain", u"🌧"), 63: ("Rain", u"🌧"), 65: ("Heavy rain", u"🌧"),
    66: ("Freezing rain", u"🌧"), 67: ("Freezing rain", u"🌧"),
    71: ("Light snow", u"🌨"), 73: ("Snow", u"🌨"), 75: ("Heavy snow", u"🌨"),
    77: ("Snow grains", u"🌨"), 80: ("Showers", u"🌦"), 81: ("Showers", u"🌦"),
    82: ("Violent showers", u"⛈"), 85: ("Snow showers", u"🌨"),
    86: ("Snow showers", u"🌨"), 95: ("Thunderstorm", u"⛈"),
    96: ("Thunderstorm", u"⛈"), 99: ("Thunderstorm", u"⛈"),
}

_lock = threading.Lock()
_fetching = False


def describe(code):
    return _CODES.get(int(code), ("", u""))


def _load_cache():
    try:
        with open(CACHE) as f:
            d = json.load(f)
            return d if isinstance(d, dict) else None
    except Exception:
        return None


def _save_cache(d):
    try:
        tmp = CACHE + ".tmp"
        with open(tmp, "w") as f:
            json.dump(d, f)
        os.replace(tmp, CACHE)
    except Exception:
        pass


def _fetch():
    global _fetching
    try:
        lat, lon = _latlon()
        raw = urlopen(_URL % (lat, lon), timeout=8).read()
        j = json.loads(raw.decode("utf-8", "ignore"))
        cur = j.get("current", {})
        daily = j.get("daily", {})
        hiA = daily.get("temperature_2m_max") or []
        loA = daily.get("temperature_2m_min") or []
        cdA = daily.get("weather_code") or []

        def at(a, i):
            return a[i] if i < len(a) else None

        rec = {
            "ts": int(time.time()),
            "temp": cur.get("temperature_2m"),
            "code": cur.get("weather_code", 0),
            "hi": at(hiA, 0), "lo": at(loA, 0),
            "hi2": at(hiA, 1), "lo2": at(loA, 1), "code2": at(cdA, 1),
            "hi3": at(hiA, 2), "lo3": at(loA, 2), "code3": at(cdA, 2),
            "lat": round(lat, 3), "lon": round(lon, 3),
        }
        if rec["temp"] is not None:
            _save_cache(rec)
    except Exception:
        pass
    finally:
        with _lock:
            _fetching = False


def _moved(rec):
    """True if the stored reading is for a different location than now."""
    try:
        lat, lon = _latlon()
        return (round(lat, 3) != rec.get("lat")) or (round(lon, 3) != rec.get("lon"))
    except Exception:
        return False


def _maybe_refresh(rec):
    """Kick a background refresh if the cache is missing, stale, or the user
    has changed location since it was fetched."""
    global _fetching
    stale = (not rec) or (int(time.time()) - int(rec.get("ts", 0)) > TTL) or _moved(rec)
    if not stale:
        return
    with _lock:
        if _fetching:
            return
        _fetching = True
    try:
        t = threading.Thread(target=_fetch)
        t.daemon = True
        t.start()
    except Exception:
        with _lock:
            _fetching = False


def current():
    """Last known weather as {'temp','code','hi','lo','desc','glyph','stale'},
    or None if nothing has ever been fetched. Triggers a background refresh
    when the reading is old."""
    rec = _load_cache()
    _maybe_refresh(rec)
    if not rec or rec.get("temp") is None or _moved(rec):
        return None                       # no data yet for the current location
    desc, glyph = describe(rec.get("code", 0))
    return {
        "temp": rec.get("temp"),
        "hi": rec.get("hi"), "lo": rec.get("lo"),
        "hi2": rec.get("hi2"), "lo2": rec.get("lo2"), "code2": rec.get("code2"),
        "hi3": rec.get("hi3"), "lo3": rec.get("lo3"), "code3": rec.get("code3"),
        "code": rec.get("code", 0),
        "desc": desc, "glyph": glyph,
        "stale": int(time.time()) - int(rec.get("ts", 0)) > TTL,
    }
