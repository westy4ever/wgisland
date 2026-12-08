# -*- coding: utf-8 -*-
"""Prayer times -- a compact, offline implementation of the standard
astronomical algorithm (as used by PrayTimes.org).

Defaults to Cairo with the Egyptian General Authority of Survey angles
(Fajr 19.5 deg, Isha 17.5 deg). The timezone is taken from the box's own clock
(time.localtime().tm_gmtoff), so DST is handled automatically. Minute
resolution is plenty for a notch display.
"""
import math
import time

CAIRO_LAT = 30.0444
CAIRO_LON = 31.2357

# Active location / calculation config. island_pep.sync_prayer_config() pushes
# the user's chosen values in here; defaults keep the plugin working as Cairo /
# Egyptian out of the box.
LAT = CAIRO_LAT
LON = CAIRO_LON
FAJR_ANGLE = 19.5
ISHA_ANGLE = 17.5
ISHA_INTERVAL = 0                 # minutes after Maghrib (0 = use the Isha angle)
MAGHRIB_ANGLE = 0.0              # degrees below horizon (0 = Maghrib == sunset)
ASR_FACTOR = 1                    # 1 = Shafi/Maliki/Hanbali, 2 = Hanafi
IMSAK_OFFSET = 10                 # minutes before Fajr that Imsak begins
PRAYER_ADJ = {}                  # per-prayer manual minute corrections {key: mins}

# Worldwide calculation methods (Fajr/Isha angles, PrayTimes conventions).
# isha_int > 0 means Isha is a fixed interval after Maghrib (Umm al-Qura etc.).
# maghrib > 0 means Maghrib is an angle below the horizon (Shia methods).
METHODS = [
    ("Muslim World League", 18.0, 17.0, 0, 0.0),
    ("Egyptian (EGAS)",     19.5, 17.5, 0, 0.0),
    ("Umm al-Qura (Makkah)", 18.5, 0.0, 90, 0.0),
    ("Islamic Society N.A.", 15.0, 15.0, 0, 0.0),
    ("Univ. Karachi",       18.0, 18.0, 0, 0.0),
    ("Gulf / Dubai",        18.2, 18.2, 0, 0.0),
    ("Kuwait",              18.0, 17.5, 0, 0.0),
    ("Qatar",               18.0, 0.0, 90, 0.0),
    ("Singapore (MUIS)",    20.0, 18.0, 0, 0.0),
    ("Turkey (Diyanet)",    18.0, 17.0, 0, 0.0),
    ("France (UOIF)",       12.0, 12.0, 0, 0.0),
    ("Russia",              16.0, 15.0, 0, 0.0),
    ("Tehran (IoG)",        17.7, 14.0, 0, 4.5),
    ("Jafari (Shia)",       16.0, 14.0, 0, 4.0),
]

ORDER = [("Fajr", "fajr"), ("Dhuhr", "dhuhr"), ("Asr", "asr"),
         ("Maghrib", "maghrib"), ("Isha", "isha")]


def configure(lat=None, lon=None, fajr=None, isha=None,
              isha_int=None, maghrib=None, asrf=None,
              imsak_offset=None, adj=None):
    """Set the active location / method globals (called by island_pep)."""
    global LAT, LON, FAJR_ANGLE, ISHA_ANGLE, ISHA_INTERVAL, MAGHRIB_ANGLE
    global ASR_FACTOR, IMSAK_OFFSET, PRAYER_ADJ
    if lat is not None:
        LAT = float(lat)
    if lon is not None:
        LON = float(lon)
    if fajr is not None:
        FAJR_ANGLE = float(fajr)
    if isha is not None:
        ISHA_ANGLE = float(isha)
    if isha_int is not None:
        ISHA_INTERVAL = int(isha_int)
    if maghrib is not None:
        MAGHRIB_ANGLE = float(maghrib)
    if asrf is not None:
        ASR_FACTOR = int(asrf)
    if imsak_offset is not None:
        IMSAK_OFFSET = int(imsak_offset)
    if adj is not None and isinstance(adj, dict):
        PRAYER_ADJ = {k: int(v) for k, v in adj.items()}


def _dtr(d): return d * math.pi / 180.0
def _rtd(r): return r * 180.0 / math.pi
def _sin(d): return math.sin(_dtr(d))
def _cos(d): return math.cos(_dtr(d))
def _tan(d): return math.tan(_dtr(d))
def _arcsin(x): return _rtd(math.asin(x))
def _arccos(x): return _rtd(math.acos(x))
def _arctan2(y, x): return _rtd(math.atan2(y, x))
def _arccot(x): return _rtd(math.atan2(1.0, x))


def _fixhour(a):
    a = a - 24.0 * math.floor(a / 24.0)
    return a + 24.0 if a < 0 else a


def _julian(y, m, d):
    if m <= 2:
        y -= 1
        m += 12
    a = math.floor(y / 100.0)
    b = 2 - a + math.floor(a / 4.0)
    return math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (m + 1)) + d + b - 1524.5


def _sun_position(jd):
    d = jd - 2451545.0
    g = (357.529 + 0.98560028 * d) % 360.0
    q = (280.459 + 0.98564736 * d) % 360.0
    L = (q + 1.915 * _sin(g) + 0.020 * _sin(2 * g)) % 360.0
    e = 23.439 - 0.00000036 * d
    decl = _arcsin(_sin(e) * _sin(L))
    ra = _arctan2(_cos(e) * _sin(L), _cos(L)) / 15.0
    eqt = q / 15.0 - _fixhour(ra)
    return decl, eqt


def _mid_day(jd, t):
    _, eqt = _sun_position(jd + t / 24.0)
    return _fixhour(12.0 - eqt)


def _sun_angle_time(jd, t, lat, angle, ccw):
    decl, _ = _sun_position(jd + t / 24.0)
    noon = _mid_day(jd, t)
    v = (-_sin(angle) - _sin(decl) * _sin(lat)) / (_cos(decl) * _cos(lat))
    v = max(-1.0, min(1.0, v))
    hours = _arccos(v) / 15.0
    return noon + (-hours if ccw else hours)


def _asr_time(jd, t, lat, factor):
    decl, _ = _sun_position(jd + t / 24.0)
    angle = -_arccot(factor + _tan(abs(lat - decl)))
    return _sun_angle_time(jd, t, lat, angle, False)


def times_for(y, mo, da, lat=None, lon=None, tz=None,
              fajr=None, isha=None, asrf=None, isha_int=None, maghrib_ang=None):
    """Dict of prayer -> clock hours (float) for the given date.

    Any argument left as None falls back to the active module config (set by
    island_pep.sync_prayer_config), so plain times_for(y, mo, da) follows the
    user's chosen location and method."""
    lat = LAT if lat is None else lat
    lon = LON if lon is None else lon
    fajr = FAJR_ANGLE if fajr is None else fajr
    isha = ISHA_ANGLE if isha is None else isha
    asrf = ASR_FACTOR if asrf is None else asrf
    isha_int = ISHA_INTERVAL if isha_int is None else isha_int
    maghrib_ang = MAGHRIB_ANGLE if maghrib_ang is None else maghrib_ang
    if tz is None:
        tz = (time.localtime().tm_gmtoff or 7200) / 3600.0
    jd = _julian(y, mo, da) - lon / (15.0 * 24.0)
    t = {"fajr": 5, "sunrise": 6, "dhuhr": 12, "asr": 13, "sunset": 18, "isha": 18}
    out = {}
    for _ in range(3):                       # a couple of refinement passes
        out["dhuhr"] = _mid_day(jd, t["dhuhr"])
        out["fajr"] = _sun_angle_time(jd, t["fajr"], lat, fajr, True)
        out["sunrise"] = _sun_angle_time(jd, t["sunrise"], lat, 0.833, True)
        out["asr"] = _asr_time(jd, t["asr"], lat, asrf)
        out["sunset"] = _sun_angle_time(jd, t["sunset"], lat, 0.833, False)
        if maghrib_ang > 0:
            out["maghrib"] = _sun_angle_time(jd, t["sunset"], lat, maghrib_ang, False)
        if isha_int <= 0:
            out["isha"] = _sun_angle_time(jd, t["isha"], lat, isha, False)
        t = {k: v for k, v in out.items() if k in
             ("fajr", "sunrise", "dhuhr", "asr", "sunset", "isha")}
        t.setdefault("isha", 18)
    adj = tz - lon / 15.0
    res = {}
    for k, v in out.items():
        res[k] = _fixhour(v + adj)
    if "maghrib" not in res:
        res["maghrib"] = res["sunset"]
    if isha_int > 0:                          # fixed interval after Maghrib
        res["isha"] = _fixhour(res["maghrib"] + isha_int / 60.0)
    # per-prayer manual minute corrections (match the local mosque exactly)
    for k, mins in PRAYER_ADJ.items():
        if k in res and mins:
            res[k] = _fixhour(res[k] + mins / 60.0)
    # Imsak: a set number of minutes before (the corrected) Fajr
    res["imsak"] = _fixhour(res["fajr"] - IMSAK_OFFSET / 60.0)
    return res


def _hm(hours):
    hours = _fixhour(hours)
    h = int(hours)
    m = int(round((hours - h) * 60.0))
    if m == 60:
        m = 0
        h = (h + 1) % 24
    return h, m


def next_prayer_countdown(now=None):
    """(name, minutes_until) for the next prayer, or None."""
    try:
        now = now or time.localtime()
        today = times_for(now.tm_year, now.tm_mon, now.tm_mday)
        cur = now.tm_hour * 60 + now.tm_min + now.tm_sec / 60.0
        for label, key in ORDER:
            h, m = _hm(today[key])
            if h * 60 + m >= cur:
                return label, int(round(h * 60 + m - cur))
        t = time.localtime(time.mktime(now) + 86400)
        tom = times_for(t.tm_year, t.tm_mon, t.tm_mday)
        h, m = _hm(tom["fajr"])
        return "Fajr", int(round(h * 60 + m + 24 * 60 - cur))
    except Exception:
        return None


def fmt_hm(h, m, h24=True):
    if h24:
        return "%02d:%02d" % (h, m)
    ap = "AM" if h < 12 else "PM"
    hh = h % 12
    hh = 12 if hh == 0 else hh
    return "%d:%02d %s" % (hh, m, ap)


def _coming_key(t, now):
    cur = now.tm_hour * 60 + now.tm_min + now.tm_sec / 60.0
    for _lbl, key in ORDER:
        h, m = _hm(t[key])
        if h * 60 + m >= cur:
            return key
    return "fajr"                       # all passed -> tomorrow's Fajr (first)


def all_prayers_string(now=None, h24=True):
    """All five prayers on one line, the coming prayer wrapped in › ‹."""
    try:
        now = now or time.localtime()
        t = times_for(now.tm_year, now.tm_mon, now.tm_mday)
        coming = _coming_key(t, now)
        parts = []
        for lbl, key in ORDER:
            h, m = _hm(t[key])
            s = "%s %s" % (lbl, fmt_hm(h, m, h24))
            parts.append(("› %s ‹" % s) if key == coming else s)
        return "   ".join(parts)
    except Exception:
        return None


def _label_for(lbl, key, now):
    """Dhuhr becomes Jumu'ah on Fridays."""
    if key == "dhuhr" and is_friday(now):
        return "Jumu'ah"
    return lbl


def all_prayers_segments(now=None, h24=True):
    """[(text, is_coming)] for the prayers, for multi-label rendering. During
    Ramadan an Imsak segment is prepended; Dhuhr shows as Jumu'ah on Fridays."""
    try:
        now = now or time.localtime()
        t = times_for(now.tm_year, now.tm_mon, now.tm_mday)
        coming = _coming_key(t, now)
        out = []
        if is_ramadan(now):
            h, m = _hm(t["imsak"])
            out.append(("Imsak %s" % fmt_hm(h, m, h24), False))
        for lbl, key in ORDER:
            h, m = _hm(t[key])
            out.append(("%s %s" % (_label_for(lbl, key, now), fmt_hm(h, m, h24)),
                        key == coming))
        return out
    except Exception:
        return None


def ramadan_data(now=None, h24=True):
    """For the Ramadan notch: the Iftar countdown while fasting, else the
    Imsak countdown. {title, big, sub, hijri}."""
    try:
        now = now or time.localtime()
        t = times_for(now.tm_year, now.tm_mon, now.tm_mday)
        cur = now.tm_hour * 60 + now.tm_min + now.tm_sec / 60.0
        fajr = sum(x * y for x, y in zip(_hm(t["fajr"]), (60, 1)))
        mgrb = sum(x * y for x, y in zip(_hm(t["maghrib"]), (60, 1)))
        iy, im, idd = gregorian_to_hijri(now.tm_year, now.tm_mon, now.tm_mday)
        hij = "%d %s" % (idd, _HMONTHS[(im - 1) % 12])
        if fajr <= cur < mgrb:                       # fasting -> count to Iftar
            mh, mm = _hm(t["maghrib"])
            return {"title": "Until Iftar", "big": fmt_countdown_long(int(mgrb - cur)),
                    "sub": "Maghrib %s" % fmt_hm(mh, mm, h24), "hijri": hij}
        ih, imn = _hm(t["imsak"])
        mins = minutes_to("imsak", now)
        return {"title": "Until Imsak", "big": fmt_countdown_long(mins or 0),
                "sub": "Imsak %s" % fmt_hm(ih, imn, h24), "hijri": hij}
    except Exception:
        return None


def minutes_to(key, now=None):
    """Whole minutes from now until the given prayer key today/tomorrow."""
    try:
        now = now or time.localtime()
        t = times_for(now.tm_year, now.tm_mon, now.tm_mday)
        if key not in t:
            return None
        cur = now.tm_hour * 60 + now.tm_min + now.tm_sec / 60.0
        h, m = _hm(t[key])
        tgt = h * 60 + m
        d = tgt - cur
        if d < 0:
            d += 1440
        return int(round(d))
    except Exception:
        return None


def prayer_now(now=None):
    """(label, key) if a prayer time matches the current HH:MM exactly (used to
    fire alerts), else None. Only the five obligatory prayers."""
    try:
        now = now or time.localtime()
        t = times_for(now.tm_year, now.tm_mon, now.tm_mday)
        for label, key in ORDER:
            h, m = _hm(t[key])
            if h == now.tm_hour and m == now.tm_min:
                return label, key
        return None
    except Exception:
        return None


def is_ramadan(now=None):
    try:
        now = now or time.localtime()
        _y, mo, _d = gregorian_to_hijri(now.tm_year, now.tm_mon, now.tm_mday)
        return mo == 9
    except Exception:
        return False


def is_friday(now=None):
    now = now or time.localtime()
    return now.tm_wday == 4            # Mon=0 .. Fri=4


# ── Qibla (direction to the Kaaba) ───────────────────────────────────────────
KAABA_LAT = 21.4225
KAABA_LON = 39.8262
_DIR16 = ("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
          "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW")


def qibla(lat=None, lon=None):
    """(bearing_deg_from_true_north, distance_km) to the Kaaba."""
    import math
    lat = LAT if lat is None else lat
    lon = LON if lon is None else lon
    p1 = math.radians(lat)
    p2 = math.radians(KAABA_LAT)
    dl = math.radians(KAABA_LON - lon)
    # initial great-circle bearing to the Kaaba
    y = math.sin(dl)
    x = math.cos(p1) * math.tan(p2) - math.sin(p1) * math.cos(dl)
    brng = (math.degrees(math.atan2(y, x)) + 360.0) % 360.0
    # haversine distance
    r = 6371.0
    dp = math.radians(KAABA_LAT - lat)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    dist = 2 * r * math.asin(min(1.0, math.sqrt(a)))
    return brng, dist


def qibla_dir16(bearing):
    return _DIR16[int((bearing + 11.25) // 22.5) % 16]


_DIR8 = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")


def qibla_dir8(bearing):
    return _DIR8[int((bearing + 22.5) // 45) % 8]


def fmt_countdown(mins):
    h, m = mins // 60, mins % 60
    return ("%dh %02dm" % (h, m)) if h else ("%dm" % m)


def fmt_countdown_long(mins):
    h, m = mins // 60, mins % 60
    hu = "hr" if h == 1 else "hrs"
    if h and m:
        return "%d %s, %d min" % (h, hu, m)
    if h:
        return "%d %s" % (h, hu)
    return "%d min" % m


_BOARD = [("FJR", "fajr"), ("SHK", "sunrise"), ("DHR", "dhuhr"),
          ("ASR", "asr"), ("MGB", "maghrib"), ("ISH", "isha")]


def board_data(now=None, h24=True):
    """Everything the prayer-board widget needs."""
    try:
        now = now or time.localtime()
        t = times_for(now.tm_year, now.tm_mon, now.tm_mday)
        coming = _coming_key(t, now)
        rows = []
        for ab, key in _BOARD:
            h, m = _hm(t[key])
            kind = "next" if key == coming else ("sun" if key == "sunrise" else "normal")
            rows.append((ab, fmt_hm(h, m, h24), kind))
        cd = next_prayer_countdown(now)
        iy, im, idd = gregorian_to_hijri(now.tm_year, now.tm_mon, now.tm_mday)
        return {
            "cd_name": cd[0] if cd else "",
            "cd_text": fmt_countdown_long(cd[1]) if cd else "",
            "hijri": "%d %s" % (idd, _HMONTHS[(im - 1) % 12]),
            "greg": "%d %s %d" % (now.tm_mday, time.strftime("%b", now), now.tm_year),
            "rows": rows,
        }
    except Exception:
        return None


# ── Hijri (tabular Islamic calendar; approximate, +/-1 day vs Umm al-Qura) ────
_HMONTHS = ["Muharram", "Safar", "Rabi I", "Rabi II", "Jumada I", "Jumada II",
            "Rajab", "Shaban", "Ramadan", "Shawwal", "Dhul-Qadah", "Dhul-Hijjah"]


HIJRI_ADJUST = 0                 # +/- day correction vs official sighting (set from settings)


def gregorian_to_hijri(y, mo, da):
    jd = ((1461 * (y + 4800 + (mo - 14) // 12)) // 4
          + (367 * (mo - 2 - 12 * ((mo - 14) // 12))) // 12
          - (3 * ((y + 4900 + (mo - 14) // 12) // 100)) // 4 + da - 32075)
    jd += HIJRI_ADJUST
    l = jd - 1948440 + 10632
    nn = (l - 1) // 10631
    l = l - 10631 * nn + 354
    j = ((10985 - l) // 5316) * ((50 * l) // 17719) + (l // 5670) * ((43 * l) // 15238)
    l = l - ((30 - j) // 15) * ((17719 * j) // 50) - (j // 16) * ((15238 * j) // 43) + 29
    im = (24 * l) // 709
    idd = l - (709 * im) // 24
    iy = 30 * nn + j - 30
    return iy, im, idd


_HMONTHS_AR = ["محرم", "صفر",
               "ربيع الأول",
               "ربيع الآخر",
               "جمادى الأولى",
               "جمادى الآخرة",
               "رجب", "شعبان",
               "رمضان", "شوال",
               "ذو القعدة",
               "ذو الحجة"]


def _ar_digits(s):
    return s.translate({ord(c): d for c, d in zip("0123456789", "٠١٢٣٤٥٦٧٨٩")})


def hijri_string(now=None):
    try:
        now = now or time.localtime()
        iy, im, idd = gregorian_to_hijri(now.tm_year, now.tm_mon, now.tm_mday)
        return "%d %s %d" % (idd, _HMONTHS[(im - 1) % 12], iy)
    except Exception:
        return None


# Islamic occasions by (Hijri month, Hijri day)
_OCCASIONS = {
    (1, 1): "Islamic New Year",
    (1, 10): "Ashura",
    (3, 12): "Mawlid al-Nabi",
    (7, 27): "Isra & Mi'raj",
    (9, 1): "Ramadan begins",
    (10, 1): "Eid al-Fitr",
    (12, 9): "Day of Arafah",
    (12, 10): "Eid al-Adha",
}


def occasion_for(y, mo, da):
    """Name of the Islamic occasion on a Gregorian date, else None.
    (Hijri is tabular here, so dates can be +/-1 day vs the official sighting.)"""
    try:
        _iy, im, idd = gregorian_to_hijri(y, mo, da)
        return _OCCASIONS.get((im, idd))
    except Exception:
        return None


def hijri_day_ar(y, mo, da):
    """Arabic-Indic Hijri day-of-month for a Gregorian date, e.g. '٢٤'."""
    try:
        _iy, _im, idd = gregorian_to_hijri(y, mo, da)
        return _ar_digits(str(idd))
    except Exception:
        return ""


def hijri_month_year_ar(y, mo, da):
    """Arabic Hijri 'month year' for a Gregorian date, e.g. 'جمادى الآخرة ١٤٤٨'."""
    try:
        iy, im, _idd = gregorian_to_hijri(y, mo, da)
        return _ar_digits("%s %d" % (_HMONTHS_AR[(im - 1) % 12], iy))
    except Exception:
        return ""


def hijri_string_ar(now=None):
    """Arabic Hijri date, e.g. '٢٤ جمادى الآخرة ١٤٤٨ هـ'."""
    try:
        now = now or time.localtime()
        iy, im, idd = gregorian_to_hijri(now.tm_year, now.tm_mon, now.tm_mday)
        return _ar_digits("%d %s %d هـ" % (idd, _HMONTHS_AR[(im - 1) % 12], iy))
    except Exception:
        return None


def next_prayer(now=None):
    """(name, 'HH:MM') of the next prayer, rolling to tomorrow's Fajr if the
    day's prayers have all passed. Returns None on any failure."""
    try:
        now = now or time.localtime()
        today = times_for(now.tm_year, now.tm_mon, now.tm_mday)
        cur = now.tm_hour + now.tm_min / 60.0 + now.tm_sec / 3600.0
        for label, key in ORDER:
            h, m = _hm(today[key])
            if h + m / 60.0 >= cur:
                return label, "%02d:%02d" % (h, m)
        # all passed -> tomorrow's Fajr
        t = time.localtime(time.mktime(now) + 86400)
        tom = times_for(t.tm_year, t.tm_mon, t.tm_mday)
        h, m = _hm(tom["fajr"])
        return "Fajr", "%02d:%02d" % (h, m)
    except Exception:
        return None
