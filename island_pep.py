# -*- coding: utf-8 -*-
"""WG Island -- picture/video engine.

Reads and writes the Vu+/Broadcom PEP (Picture Enhancement Processor) proc
interface at /proc/stb/vmpeg/0/pep_* and the video aspect/policy under
/proc/stb/video/*.

A PEP proc file holds the control value (0..255) shifted left 8 bits, written
as eight hex digits -- 128 -> "00008000" (neutral). After writing one or more
values, pep_apply is pulsed to commit them to the picture. Only controls whose
proc file actually exists on this box are exposed, so the UI never shows a
dead row.

Values are handled in the UI as 0..100 % and quantised to the box's native
0..255 before writing, which keeps the on-screen numbers clean (like 56 %).
"""
import json
import os

PEP_DIR = "/proc/stb/vmpeg/0"
VID_DIR = "/proc/stb/video"
STATE = "/etc/enigma2/wg_island.json"

# Each control: (key, label, proc_name, kind)
#   kind "bi"  -> bipolar, neutral is 50 % (brightness/contrast/colour/hue)
#   kind "uni" -> unipolar, neutral/off is 0 % (sharpness, noise reduction, ...)
PICTURE = [
    ("brightness", "Brightness", "pep_brightness", "bi"),
    ("contrast",   "Contrast",   "pep_contrast",   "bi"),
    ("saturation", "Colour",     "pep_saturation", "bi"),
    ("hue",        "Hue",        "pep_hue",        "bi"),
    ("sharpness",  "Sharpness",  "pep_sharpness",  "uni"),
]
ENHANCE = [
    ("scaler_sharpness", "Scaler sharpness",         "pep_scaler_sharpness",          "uni"),
    ("dynamic_contrast", "Dynamic contrast",         "pep_dynamic_contrast",          "uni"),
    ("block_nr",         "Block noise reduction",    "pep_block_noise_reduction",     "uni"),
    ("mosquito_nr",      "Mosquito noise reduction", "pep_mosquito_noise_reduction",  "uni"),
    ("analog_nr",        "Analog noise reduction",   "pep_analog_noise_reduction",    "uni"),
    ("contour",          "Digital contour removal",  "pep_digital_contour_removal",   "uni"),
    ("dejagging",        "Vertical dejagging",       "pep_scaler_vertical_dejagging", "uni"),
    ("auto_flesh",       "Auto flesh tone",          "pep_auto_flesh",                "uni"),
    ("blue_boost",       "Blue boost",               "pep_blue_boost",                "uni"),
    ("green_boost",      "Green boost",              "pep_green_boost",               "uni"),
]

# label -> proc lookup is handy for presets
_BY_KEY = {c[0]: c for c in (PICTURE + ENHANCE)}


# ── low level ────────────────────────────────────────────────────────────────
def _pep_path(proc):
    return os.path.join(PEP_DIR, proc)


def have(proc):
    return os.path.exists(_pep_path(proc))


def available(controls):
    """Filter a control list to the ones this box actually has."""
    return [c for c in controls if have(c[2])]


def _read_raw(proc):
    try:
        with open(_pep_path(proc)) as f:
            return int((f.read().strip() or "0"), 16)
    except Exception:
        return None


def read_pct(proc):
    v = _read_raw(proc)
    if v is None:
        return None
    c = (v >> 8) & 0xFF
    return int(round(c * 100.0 / 255.0))


def write_pct(proc, pct, commit=True):
    pct = max(0, min(100, int(pct)))
    c = int(round(pct * 255.0 / 100.0))
    try:
        with open(_pep_path(proc), "w") as f:
            f.write("%08X" % (c << 8))
        if commit:
            apply_pep()
        return True
    except Exception:
        return False


def apply_pep():
    try:
        with open(_pep_path("pep_apply"), "w") as f:
            f.write("1")
    except Exception:
        pass


def neutral_pct(kind):
    return 50 if kind == "bi" else 0


def split_supported():
    return have("pep_split")


def set_split(on):
    try:
        with open(_pep_path("pep_split"), "w") as f:
            f.write("1" if on else "0")
        apply_pep()
        return True
    except Exception:
        return False


# ── Size (aspect / scaling policy) ───────────────────────────────────────────
def _vid_read(name):
    try:
        with open(os.path.join(VID_DIR, name)) as f:
            return f.read().strip()
    except Exception:
        return ""


def _vid_choices(name):
    try:
        with open(os.path.join(VID_DIR, name)) as f:
            return f.read().split()
    except Exception:
        return []


def policy_choices():
    return _vid_choices("policy_choices")


def get_policy():
    return _vid_read("policy")


def set_policy(value):
    try:
        with open(os.path.join(VID_DIR, "policy"), "w") as f:
            f.write(value)
        return True
    except Exception:
        return False


def size_supported():
    return bool(policy_choices())


# ── state & presets ──────────────────────────────────────────────────────────
DEFAULT_OPACITY = 92             # % opaque of the island background

# resting-notch appearance
CLOCK_COLORS = [("White", "#F5F5F7"), ("Yellow", "#FFE24D"), ("Blue", "#7FB2FF"),
                ("Green", "#7CE0A3"), ("Amber", "#FFC466"), ("Pink", "#FF8FB3"),
                ("Purple", "#C7B8FF")]
NOTCH_MODES = [("Clock", "clock"), ("Date + time", "datetime"), ("Hijri date", "hijri"),
               ("All prayers", "prayer_all"), ("Prayer countdown", "prayer_cd"),
               ("Prayer board", "prayer_board"), ("Prayer bar", "prayer_bar"),
               ("Prayer ticker", "prayer_ticker"), ("Ramadan", "ramadan"),
               ("Now / Next", "nownext"), ("Signal", "signal"),
               ("Box stats", "stats"), ("Weather", "weather"),
               ("Qibla", "qibla"), ("Off", "off")]

# accent colour for tabs / arrows / highlights / the coming prayer (Nusa tones)
ACCENT_COLORS = [("Blue", "#7FB2FF"), ("Lavender", "#C7B8FF"), ("Green", "#7CE0A3"),
                 ("Amber", "#FFC466"), ("Pink", "#FF8FB3"), ("Cyan", "#71D5E0"),
                 ("Coral", "#FF8B8B")]


def clock_24h():
    v = load_state().get("clock24", True)
    if isinstance(v, bool):
        return v
    return str(v).lower() not in ("0", "false", "no")


def cycle_clock_format(d=1):
    st = load_state()
    st["clock24"] = not clock_24h()
    save_state(st)


def clock_format_name():
    return "24-hour" if clock_24h() else "12-hour"


def _sync_hijri(v):
    try:
        from . import island_prayer
        island_prayer.HIJRI_ADJUST = v
    except Exception:
        pass


def get_hijri_adj():
    try:
        v = int(load_state().get("hijri_adj", 0))
    except Exception:
        v = 0
    return max(-2, min(2, v))


def sync_hijri_adj():
    _sync_hijri(get_hijri_adj())


def cycle_hijri_adj(d):
    v = max(-2, min(2, get_hijri_adj() + d))
    st = load_state()
    st["hijri_adj"] = v
    save_state(st)
    _sync_hijri(v)


def hijri_adj_name():
    v = get_hijri_adj()
    s = "+%d" % v if v > 0 else str(v)
    return "%s day" % s if abs(v) == 1 else "%s days" % s


def _idx(key, n):
    try:
        return int(load_state().get(key, 0)) % n
    except Exception:
        return 0


def _set_idx(key, i, n):
    st = load_state()
    st[key] = int(i) % n
    save_state(st)


def clock_color_idx():
    return _idx("clock_color", len(CLOCK_COLORS))


def cycle_clock_color(d):
    _set_idx("clock_color", clock_color_idx() + d, len(CLOCK_COLORS))


def clock_color_name():
    return CLOCK_COLORS[clock_color_idx()][0]


def clock_color_rgb():
    return int(CLOCK_COLORS[clock_color_idx()][1][1:], 16)


def accent_color_idx():
    return _idx("accent_color", len(ACCENT_COLORS))


def cycle_accent_color(d):
    _set_idx("accent_color", accent_color_idx() + d, len(ACCENT_COLORS))


def accent_color_name():
    return ACCENT_COLORS[accent_color_idx()][0]


def accent_hex():
    return ACCENT_COLORS[accent_color_idx()][1]


def accent_rgb():
    return int(ACCENT_COLORS[accent_color_idx()][1][1:], 16)


# ── simple on/off settings (transient pop-ups) ───────────────────────────────
def get_bool(key, default=True):
    v = load_state().get(key, default)
    if isinstance(v, bool):
        return v
    return str(v).lower() not in ("0", "false", "no", "off")


def toggle_bool(key, default=True):
    st = load_state()
    st[key] = not get_bool(key, default)
    save_state(st)
    return st[key]


def popup_volume():
    return get_bool("popup_volume", True)


def popup_zap():
    return get_bool("popup_zap", True)


def popup_rec():
    return get_bool("popup_rec", True)


def on_off(v):
    return "On" if v else "Off"


def notch_mode_idx():
    return _idx("notch_mode", len(NOTCH_MODES))


def cycle_notch_mode(d):
    _set_idx("notch_mode", notch_mode_idx() + d, len(NOTCH_MODES))


def notch_mode_name():
    return NOTCH_MODES[notch_mode_idx()][0]


def notch_mode():
    return NOTCH_MODES[notch_mode_idx()][1]


# ── screenshot capture mode ──────────────────────────────────────────────────
GRAB_MODES = [("Video only", "video"), ("Full screen", "full"), ("Both", "both")]


def grab_mode_idx():
    return _idx("grab_mode", len(GRAB_MODES))


def cycle_grab_mode(d):
    _set_idx("grab_mode", grab_mode_idx() + d, len(GRAB_MODES))


def grab_mode_name():
    return GRAB_MODES[grab_mode_idx()][0]


def grab_mode():
    return GRAB_MODES[grab_mode_idx()][1]


# ── location (shared by weather + prayer times) ──────────────────────────────
DEFAULT_LOC = {"city": "Cairo", "country": "Egypt", "lat": 30.0444, "lon": 31.2357}
DEFAULT_METHOD = 1               # index into island_prayer.METHODS (Egyptian)


def get_location():
    st = load_state()
    loc = st.get("location")
    if isinstance(loc, dict) and "lat" in loc and "lon" in loc:
        return loc
    return dict(DEFAULT_LOC)


def set_location(city, country, lat, lon):
    st = load_state()
    st["location"] = {"city": city or "", "country": country or "",
                      "lat": float(lat), "lon": float(lon)}
    save_state(st)
    sync_prayer_config()


def location_name():
    loc = get_location()
    return loc.get("city") or "Location"


def location_full():
    loc = get_location()
    c, co = loc.get("city") or "", loc.get("country") or ""
    return ("%s, %s" % (c, co)) if (c and co) else (c or co or "Location")


def auto_located():
    return bool(load_state().get("location_auto"))


def qibla_info():
    """(bearing_deg, dir8, dir16, distance_km, city) toward the Kaaba from here."""
    loc = get_location()
    try:
        from . import island_prayer
        brng, dist = island_prayer.qibla(loc["lat"], loc["lon"])
        return (brng, island_prayer.qibla_dir8(brng),
                island_prayer.qibla_dir16(brng), dist, location_name())
    except Exception:
        return (0.0, "N", "N", 0.0, location_name())


def mark_auto(on):
    st = load_state()
    st["location_auto"] = bool(on)
    save_state(st)


# ── prayer calculation method + Asr school ───────────────────────────────────
def _methods():
    try:
        from . import island_prayer
        return island_prayer.METHODS
    except Exception:
        return [("Egyptian (EGAS)", 19.5, 17.5, 0, 0.0)]


def methods_list():
    return _methods()


def method_idx():
    try:
        v = int(load_state().get("method", DEFAULT_METHOD))
    except Exception:
        v = DEFAULT_METHOD
    n = len(_methods())
    return v % n if n else 0


def cycle_method(d):
    n = len(_methods())
    st = load_state()
    st["method"] = (method_idx() + d) % n
    save_state(st)
    sync_prayer_config()


def method_name():
    return _methods()[method_idx()][0]


def asr_hanafi():
    return get_bool("asr_hanafi", False)


def toggle_asr():
    toggle_bool("asr_hanafi", False)
    sync_prayer_config()


def asr_name():
    return "Hanafi" if asr_hanafi() else "Standard"


# ── Imsak + per-prayer fine-tune ─────────────────────────────────────────────
PRAYER_KEYS = [("Fajr", "fajr"), ("Dhuhr", "dhuhr"), ("Asr", "asr"),
               ("Maghrib", "maghrib"), ("Isha", "isha")]


def imsak_offset():
    try:
        v = int(load_state().get("imsak_offset", 10))
    except Exception:
        v = 10
    return max(0, min(30, v))


def cycle_imsak(d):
    st = load_state()
    st["imsak_offset"] = max(0, min(30, imsak_offset() + d))
    save_state(st)
    sync_prayer_config()


def imsak_name():
    return "%d min before Fajr" % imsak_offset()


def get_padj(key):
    try:
        return int((load_state().get("padj") or {}).get(key, 0))
    except Exception:
        return 0


def set_padj(key, mins):
    st = load_state()
    d = st.get("padj") or {}
    d[key] = max(-20, min(20, int(mins)))
    st["padj"] = d
    save_state(st)
    sync_prayer_config()


def padj_name(key):
    v = get_padj(key)
    return ("+%d" % v) if v > 0 else str(v)


def padj_all():
    return {k: get_padj(k) for _n, k in PRAYER_KEYS}


# ── alerts / Ramadan ─────────────────────────────────────────────────────────
DUCK_MODES = [("Off", "off"), ("Lower", "lower"), ("Mute", "mute")]


def prayer_alert():
    return get_bool("prayer_alert", True)


def alert_sound():
    return get_bool("alert_sound", False)


def toggle_alert():
    toggle_bool("prayer_alert", True)


def toggle_alert_sound():
    toggle_bool("alert_sound", False)


def duck_idx():
    return _idx("duck", len(DUCK_MODES))


def cycle_duck(d):
    _set_idx("duck", duck_idx() + d, len(DUCK_MODES))


def duck_name():
    return DUCK_MODES[duck_idx()][0]


def duck_mode():
    return DUCK_MODES[duck_idx()][1]


# ── Adhan (call to prayer over live TV) ──────────────────────────────────────
ADHAN_MODES = [("Silent", "off"), ("Short chime", "chime"), ("Full adhan", "full")]
# how to make room for the sound while it plays
ADHAN_QUIET = [("Mute channel", "decoder"), ("Lower volume", "mixer")]
# where the user drops their own adhan audio (first writable one wins)
ADHAN_DIRS = ("/etc/enigma2/wgisland/adhan", "/media/hdd/wgisland/adhan",
              "/media/usb/wgisland/adhan", "/media/mmc/wgisland/adhan")
_AUDIO_EXT = (".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac", ".opus")


def adhan_mode_idx():
    st = load_state()
    if "adhan_mode" not in st:
        # migrate: an existing "alert sound on" box becomes the short chime
        return 1 if get_bool("alert_sound", False) else 0
    return _idx("adhan_mode", len(ADHAN_MODES))


def cycle_adhan_mode(d):
    _set_idx("adhan_mode", adhan_mode_idx() + d, len(ADHAN_MODES))


def adhan_mode_name():
    return ADHAN_MODES[adhan_mode_idx()][0]


def adhan_mode():
    return ADHAN_MODES[adhan_mode_idx()][1]


def adhan_quiet_idx():
    return _idx("adhan_quiet", len(ADHAN_QUIET))


def cycle_adhan_quiet(d):
    _set_idx("adhan_quiet", adhan_quiet_idx() + d, len(ADHAN_QUIET))


def adhan_quiet_name():
    return ADHAN_QUIET[adhan_quiet_idx()][0]


def adhan_quiet():
    return ADHAN_QUIET[adhan_quiet_idx()][1]


def adhan_dir(create=False):
    """The folder the adhan audio lives in: the first that exists, else the
    first default (created when create=True)."""
    for d in ADHAN_DIRS:
        try:
            if os.path.isdir(d):
                return d
        except Exception:
            pass
    if create:
        try:
            os.makedirs(ADHAN_DIRS[0])
            return ADHAN_DIRS[0]
        except Exception:
            pass
    return ADHAN_DIRS[0]


def _scan_adhan(stems):
    """First file in the adhan folder whose name starts with one of `stems`."""
    d = adhan_dir()
    try:
        names = sorted(os.listdir(d))
    except Exception:
        names = []
    for stem in stems:
        for n in names:
            base, ext = os.path.splitext(n)
            if ext.lower() in _AUDIO_EXT and base.lower() == stem:
                return os.path.join(d, n)
    # loose match: any file that merely begins with the stem
    for stem in stems:
        for n in names:
            base, ext = os.path.splitext(n)
            if ext.lower() in _AUDIO_EXT and base.lower().startswith(stem):
                return os.path.join(d, n)
    return ""


def adhan_list():
    """All audio files in the adhan folder (names only, sorted) -- the choices
    the user picks from. Any file names are fine."""
    d = adhan_dir()
    out = []
    try:
        for n in sorted(os.listdir(d)):
            if os.path.splitext(n)[1].lower() in _AUDIO_EXT:
                out.append(n)
    except Exception:
        pass
    return out


# per-slot chosen file. "" = auto-detect; "__same__" (fajr) = use default adhan;
# "__builtin__" (chime) = the bundled chime. Anything else is a file name.
def get_pick(slot):
    return str(load_state().get(slot + "_pick", "") or "")


def set_pick(slot, name):
    st = load_state()
    st[slot + "_pick"] = name or ""
    save_state(st)


def adhan_file(key=None):
    """Resolve the audio to play for prayer `key`, honouring the user's pick:
    an explicit choice wins; otherwise auto-detect by name (fajr.* / adhan.*),
    then the first file in the folder, then the bundled chime so there is always
    *something*."""
    d = adhan_dir()

    def full(n):
        return os.path.join(d, n) if n else ""

    if key == "fajr":
        fp = get_pick("fajr")
        if fp == "__same__":
            return adhan_file(None)
        if fp and os.path.exists(full(fp)):
            return full(fp)
        if not fp:
            f = _scan_adhan(["fajr", "adhan_fajr", "fajr_adhan"])
            if f:
                return f
        # no fajr choice/file -> fall through to the default adhan
    ap = get_pick("adhan")
    if ap and os.path.exists(full(ap)):
        return full(ap)
    f = _scan_adhan(["adhan", "azan", "athan", "default"])
    if f:
        return f
    lst = adhan_list()
    if lst:
        return full(lst[0])
    return chime_path()


def adhan_files_info():
    """(folder, {'fajr','default','chime': display name}) for the settings
    screen -- the file each slot will actually use."""
    d = adhan_dir()
    def base(p):
        return os.path.basename(p) if p else ""
    return d, {"default": base(adhan_file(None)),
               "fajr": base(adhan_file("fajr")),
               "chime": base(chime_file())}


def chime_file():
    """The short-chime sound: the user's pick, else a chime.* (beep/notify/
    alert/ding), else the bundled chime.wav."""
    d = adhan_dir()
    cp = get_pick("chime")
    if cp == "__builtin__":
        return chime_path()
    if cp and os.path.exists(os.path.join(d, cp)):
        return os.path.join(d, cp)
    if not cp:
        f = _scan_adhan(["chime", "beep", "notify", "alert", "ding"])
        if f:
            return f
    return chime_path()


def chime_path():
    try:
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), "chime.wav")
    except Exception:
        return ""


def ramadan_auto():
    return get_bool("ramadan_auto", True)


def toggle_ramadan_auto():
    toggle_bool("ramadan_auto", True)


# ── notch position / size + language + overheat ──────────────────────────────
NOTCH_POS = [("Centre", "center"), ("Left", "left"), ("Right", "right")]
NOTCH_SIZE = [("Normal", 1.0), ("Large", 1.18), ("Small", 0.86)]
LANGS = [("English", "en"), ("Arabic", "ar")]
HEAT_LEVELS = [75, 80, 85, 90]


def notch_pos_idx():
    return _idx("notch_pos", len(NOTCH_POS))


def cycle_notch_pos(d):
    _set_idx("notch_pos", notch_pos_idx() + d, len(NOTCH_POS))


def notch_pos_name():
    return NOTCH_POS[notch_pos_idx()][0]


def notch_pos():
    return NOTCH_POS[notch_pos_idx()][1]


def notch_size_idx():
    return _idx("notch_size", len(NOTCH_SIZE))


def cycle_notch_size(d):
    _set_idx("notch_size", notch_size_idx() + d, len(NOTCH_SIZE))


def notch_size_name():
    return NOTCH_SIZE[notch_size_idx()][0]


def notch_zoom():
    return NOTCH_SIZE[notch_size_idx()][1]


def lang_idx():
    return _idx("lang", len(LANGS))


def cycle_lang(d):
    _set_idx("lang", lang_idx() + d, len(LANGS))


def lang_name():
    return LANGS[lang_idx()][0]


def lang():
    return LANGS[lang_idx()][1]


def overheat_on():
    return get_bool("overheat", True)


def toggle_overheat():
    toggle_bool("overheat", True)


def heat_threshold():
    try:
        v = int(load_state().get("heat_thr", 80))
    except Exception:
        v = 80
    return v if v in HEAT_LEVELS else 80


def cycle_heat(d):
    cur = heat_threshold()
    i = (HEAT_LEVELS.index(cur) + d) % len(HEAT_LEVELS)
    st = load_state()
    st["heat_thr"] = HEAT_LEVELS[i]
    save_state(st)


def sync_prayer_config():
    """Push the stored location + method + Asr + Imsak + fine-tune into the
    prayer engine."""
    try:
        from . import island_prayer
        loc = get_location()
        m = _methods()[method_idx()]
        # m = (name, fajr, isha_angle, isha_interval, maghrib_angle)
        island_prayer.configure(lat=loc["lat"], lon=loc["lon"],
                                fajr=m[1], isha=m[2], isha_int=m[3], maghrib=m[4],
                                asrf=2 if asr_hanafi() else 1,
                                imsak_offset=imsak_offset(), adj=padj_all())
    except Exception:
        pass


# ── which modes the hotkey "cycle" button steps through ──────────────────────
def cycle_enabled(key):
    """True if this notch mode is included when the cycle button is pressed."""
    return key not in (load_state().get("cycle_excl") or [])


def set_cycle_enabled(key, on):
    st = load_state()
    ex = set(st.get("cycle_excl") or [])
    if on:
        ex.discard(key)
    else:
        ex.add(key)
    st["cycle_excl"] = sorted(ex)
    save_state(st)


def toggle_cycle(key):
    set_cycle_enabled(key, not cycle_enabled(key))


def cycle_enabled_count():
    return sum(1 for _n, k in NOTCH_MODES if cycle_enabled(k))


def step_cycle(d=1):
    """Advance the resting notch to the next *enabled* mode (hotkey button).
    Falls back to the full list if the user has turned everything off."""
    enabled = [i for i, (_n, k) in enumerate(NOTCH_MODES) if cycle_enabled(k)]
    if not enabled:
        enabled = list(range(len(NOTCH_MODES)))
    cur = notch_mode_idx()
    if cur in enabled:
        nxt = enabled[(enabled.index(cur) + d) % len(enabled)]
    else:
        nxt = enabled[0 if d >= 0 else -1]
    st = load_state()
    st["notch_mode"] = nxt
    save_state(st)


def get_opacity():
    v = load_state().get("opacity")
    try:
        v = int(v)
    except Exception:
        v = DEFAULT_OPACITY
    return max(0, min(100, v))


def set_opacity(pct):
    pct = max(0, min(100, int(pct)))
    st = load_state()
    st["opacity"] = pct
    save_state(st)
    return pct


def opacity_argb(base=0x101116):
    """Packed AARRGGBB for the card/notch background at the chosen opacity."""
    aa = int(round(get_opacity() / 100.0 * 255))
    return (aa << 24) | base


def load_state():
    try:
        with open(STATE) as f:
            d = json.load(f)
            return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def save_state(d):
    try:
        tmp = STATE + ".tmp"
        with open(tmp, "w") as f:
            json.dump(d, f)
        os.replace(tmp, STATE)
    except Exception:
        pass


def snapshot():
    """Current value of every available control, as {key: pct}, plus size."""
    snap = {}
    for key, _lbl, proc, _kind in (PICTURE + ENHANCE):
        if have(proc):
            v = read_pct(proc)
            if v is not None:
                snap[key] = v
    pol = get_policy()
    if pol:
        snap["_policy"] = pol
    return snap


def apply_snapshot(snap):
    """Write every control named in a snapshot, then commit once."""
    if not isinstance(snap, dict):
        return
    for key, val in snap.items():
        if key == "_policy":
            set_policy(val)
            continue
        c = _BY_KEY.get(key)
        if c and have(c[2]):
            write_pct(c[2], val, commit=False)
    apply_pep()


# Factory presets (same set as WG Media Player), as 0-100% overrides; any key
# not listed falls back to neutral for that control.
_PRESET_DEFS = (
    (u"Normal", {}),
    (u"Vivid", {"contrast": 59, "saturation": 65, "sharpness": 25}),
    (u"Cinema", {"brightness": 47, "contrast": 55, "saturation": 47}),
    (u"Dark scenes", {"brightness": 59, "contrast": 47}),
    (u"Warm", {"saturation": 57, "hue": 47, "brightness": 49}),
    (u"Cool", {"saturation": 44, "hue": 53, "contrast": 53}),
)


def builtin_presets():
    """Factory presets, matching WG Media Player's set."""
    out = {}
    for name, over in _PRESET_DEFS:
        snap = {}
        for key, _lbl, proc, kind in (PICTURE + ENHANCE):
            if not have(proc):
                continue
            snap[key] = over.get(key, neutral_pct(kind))
        out[name] = snap
    return out


def all_presets():
    """Built-in presets merged with the user's saved ones."""
    p = dict(builtin_presets())
    for name, snap in (load_state().get("presets") or {}).items():
        p[name] = snap
    return p


def save_preset(name, snap):
    st = load_state()
    presets = st.get("presets") or {}
    presets[str(name)] = snap
    st["presets"] = presets
    save_state(st)


def delete_preset(name):
    st = load_state()
    presets = st.get("presets") or {}
    if name in presets:
        del presets[name]
        st["presets"] = presets
        save_state(st)


def remember_last():
    """Save the current picture so it can be re-applied after a reboot."""
    st = load_state()
    st["last"] = snapshot()
    save_state(st)


def restore_last():
    snap = load_state().get("last")
    if snap:
        apply_snapshot(snap)


def match_preset():
    """Name of the preset the current picture matches, or None (= Custom)."""
    cur = snapshot()
    cur.pop("_policy", None)
    for name, snap in all_presets().items():
        s = dict(snap)
        s.pop("_policy", None)
        if s == cur:
            return name
    return None
