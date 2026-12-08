# -*- coding: utf-8 -*-
"""WG Island -- location helper.

Two ways to set where the box is:
  * detect()  -- ask a free IP-geolocation service (runs on a background
                 thread; never blocks the GUI) and return city/lat/lon.
  * CITIES    -- a worldwide pick-list for a manual override, so the user
                 never has to type coordinates.

The result feeds island_pep, which both the weather notch and the prayer-time
engine read from.
"""
import json
import threading

try:
    from urllib.request import urlopen, Request
except Exception:                                   # pragma: no cover
    from urllib2 import urlopen, Request


# ── manual pick-list (name, country, lat, lon) ───────────────────────────────
CITIES = [
    ("Cairo", "Egypt", 30.0444, 31.2357),
    ("Giza", "Egypt", 30.0131, 31.2089),
    ("Sheikh Zayed City", "Egypt", 30.0711, 30.9769),
    ("6th of October", "Egypt", 29.9361, 30.9269),
    ("New Cairo", "Egypt", 30.0300, 31.4700),
    ("Alexandria", "Egypt", 31.2001, 29.9187),
    ("Mecca", "Saudi Arabia", 21.3891, 39.8579),
    ("Medina", "Saudi Arabia", 24.5247, 39.5692),
    ("Riyadh", "Saudi Arabia", 24.7136, 46.6753),
    ("Jeddah", "Saudi Arabia", 21.4858, 39.1925),
    ("Dubai", "UAE", 25.2048, 55.2708),
    ("Abu Dhabi", "UAE", 24.4539, 54.3773),
    ("Doha", "Qatar", 25.2854, 51.5310),
    ("Kuwait City", "Kuwait", 29.3759, 47.9774),
    ("Manama", "Bahrain", 26.2285, 50.5860),
    ("Muscat", "Oman", 23.5880, 58.3829),
    ("Amman", "Jordan", 31.9454, 35.9284),
    ("Jerusalem", "Palestine", 31.7683, 35.2137),
    ("Beirut", "Lebanon", 33.8938, 35.5018),
    ("Damascus", "Syria", 33.5138, 36.2765),
    ("Baghdad", "Iraq", 33.3152, 44.3661),
    ("Tehran", "Iran", 35.6892, 51.3890),
    ("Istanbul", "Turkey", 41.0082, 28.9784),
    ("Ankara", "Turkey", 39.9334, 32.8597),
    ("Casablanca", "Morocco", 33.5731, -7.5898),
    ("Rabat", "Morocco", 34.0209, -6.8416),
    ("Tunis", "Tunisia", 36.8065, 10.1815),
    ("Algiers", "Algeria", 36.7538, 3.0588),
    ("Tripoli", "Libya", 32.8872, 13.1913),
    ("Khartoum", "Sudan", 15.5007, 32.5599),
    ("Karachi", "Pakistan", 24.8607, 67.0011),
    ("Lahore", "Pakistan", 31.5204, 74.3587),
    ("Islamabad", "Pakistan", 33.6844, 73.0479),
    ("Delhi", "India", 28.6139, 77.2090),
    ("Mumbai", "India", 19.0760, 72.8777),
    ("Hyderabad", "India", 17.3850, 78.4867),
    ("Dhaka", "Bangladesh", 23.8103, 90.4125),
    ("Kuala Lumpur", "Malaysia", 3.1390, 101.6869),
    ("Jakarta", "Indonesia", -6.2088, 106.8456),
    ("Singapore", "Singapore", 1.3521, 103.8198),
    ("Kabul", "Afghanistan", 34.5553, 69.2075),
    ("London", "UK", 51.5074, -0.1278),
    ("Manchester", "UK", 53.4808, -2.2426),
    ("Birmingham", "UK", 52.4862, -1.8904),
    ("Paris", "France", 48.8566, 2.3522),
    ("Berlin", "Germany", 52.5200, 13.4050),
    ("Frankfurt", "Germany", 50.1109, 8.6821),
    ("Amsterdam", "Netherlands", 52.3676, 4.9041),
    ("Brussels", "Belgium", 50.8503, 4.3517),
    ("Stockholm", "Sweden", 59.3293, 18.0686),
    ("Oslo", "Norway", 59.9139, 10.7522),
    ("Moscow", "Russia", 55.7558, 37.6173),
    ("New York", "USA", 40.7128, -74.0060),
    ("Chicago", "USA", 41.8781, -87.6298),
    ("Houston", "USA", 29.7604, -95.3698),
    ("Los Angeles", "USA", 34.0522, -118.2437),
    ("Toronto", "Canada", 43.6532, -79.3832),
    ("Sydney", "Australia", -33.8688, 151.2093),
    ("Lagos", "Nigeria", 6.5244, 3.3792),
    ("Nairobi", "Kenya", -1.2921, 36.8219),
    ("Cape Town", "South Africa", -33.9249, 18.4241),
]


# ── IP geolocation (background, never blocks) ────────────────────────────────
def _fetch_once(url, parse):
    try:
        req = Request(url, headers={"User-Agent": "WGIsland/1.0"})
        raw = urlopen(req, timeout=8).read()
        j = json.loads(raw.decode("utf-8", "ignore"))
        return parse(j)
    except Exception:
        return None


def _p_ipapi(j):
    lat, lon = j.get("latitude"), j.get("longitude")
    if lat is None or lon is None:
        return None
    return {"city": j.get("city") or "", "country": j.get("country_name") or "",
            "lat": float(lat), "lon": float(lon)}


def _p_ipapicom(j):
    if j.get("status") not in (None, "success"):
        return None
    lat, lon = j.get("lat"), j.get("lon")
    if lat is None or lon is None:
        return None
    return {"city": j.get("city") or "", "country": j.get("country") or "",
            "lat": float(lat), "lon": float(lon)}


def detect_sync():
    """Blocking detect (call only off the main thread). Returns a dict with
    city/country/lat/lon, or None."""
    for url, parse in (
        ("https://ipapi.co/json/", _p_ipapi),
        ("http://ip-api.com/json/?fields=status,country,city,lat,lon", _p_ipapicom),
    ):
        r = _fetch_once(url, parse)
        if r:
            return r
    return None


def detect(callback):
    """Run detect_sync() on a daemon thread; call callback(result-or-None).
    The callback runs on the worker thread, so the caller must marshal any GUI
    work back to the main loop itself."""
    def work():
        res = None
        try:
            res = detect_sync()
        except Exception:
            res = None
        try:
            callback(res)
        except Exception:
            pass
    try:
        t = threading.Thread(target=work)
        t.daemon = True
        t.start()
    except Exception:
        callback(None)
