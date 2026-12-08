# -*- coding: utf-8 -*-
"""WG Island -- box telemetry.

Read-only helpers that pull live data from the Enigma2 box so the island can
show it: tuner signal (SNR / AGC / BER / lock), system stats (CPU temperature,
RAM, load, uptime), the current channel's now/next EPG, the volume level, how
many recordings are running, and a one-shot screen grab.

Everything here is best-effort and heavily guarded: on a box or image that does
not expose a given value, the function simply returns None/0 and the UI drops
that widget rather than crashing.
"""
import os
import time


# ── tuner / signal ───────────────────────────────────────────────────────────
def signal():
    """{'snr','agc','snr_db','ber','lock'} for the tuned service, or None.

    snr/agc are 0..100 %. snr_db is dB (float) when the driver reports it.
    """
    try:
        from enigma import iFrontendInformation
        import NavigationInstance
        service = NavigationInstance.instance.getCurrentService()
        feinfo = service.frontendInfo() if service else None
        if not feinfo:
            return None
        snr = feinfo.getFrontendInfo(iFrontendInformation.signalQuality) or 0
        agc = feinfo.getFrontendInfo(iFrontendInformation.signalPower) or 0
        ber = feinfo.getFrontendInfo(iFrontendInformation.bitErrorRate) or 0
        lock = feinfo.getFrontendInfo(iFrontendInformation.lockState) or 0
        try:
            snr_db = feinfo.getFrontendInfo(iFrontendInformation.signalQualitydB)
        except Exception:
            snr_db = 0
        if not snr and not agc and not lock:
            return None
        return {
            "snr": int(round(snr * 100.0 / 65535.0)),
            "agc": int(round(agc * 100.0 / 65535.0)),
            "snr_db": (snr_db / 100.0) if snr_db else None,
            "ber": int(ber),
            "lock": bool(lock),
        }
    except Exception:
        return None


# ── system stats ─────────────────────────────────────────────────────────────
_TEMP_PATHS = (
    "/proc/stb/sensors/temp0/value",
    "/proc/stb/sensors/temp/value",
    "/proc/stb/fp/temp_sensor",
    "/proc/stb/fp/temp_sensor_avs",
    "/sys/class/thermal/thermal_zone0/temp",
)


def cpu_temp():
    """CPU/chip temperature in degrees C, or None."""
    for p in _TEMP_PATHS:
        try:
            if not os.path.exists(p):
                continue
            with open(p) as f:
                raw = f.read().strip()
            if not raw:
                continue
            num = "".join(ch for ch in raw if ch in "0123456789.-")
            if not num:
                continue
            v = float(num)
            if p.endswith("thermal_zone0/temp") and v > 200:   # millidegrees
                v /= 1000.0
            if 0 < v < 150:
                return v
        except Exception:
            continue
    return None


def mem():
    """{'total_mb','used_mb','free_mb','pct'} from /proc/meminfo, or None."""
    try:
        d = {}
        with open("/proc/meminfo") as f:
            for line in f:
                k, _, rest = line.partition(":")
                parts = rest.strip().split()
                if parts:
                    d[k] = int(parts[0])            # kB
        total = d.get("MemTotal", 0)
        avail = d.get("MemAvailable", d.get("MemFree", 0))
        if not total:
            return None
        used = max(0, total - avail)
        return {"total_mb": total // 1024, "used_mb": used // 1024,
                "free_mb": avail // 1024,
                "pct": int(round(used * 100.0 / total))}
    except Exception:
        return None


def loadavg():
    try:
        with open("/proc/loadavg") as f:
            return float(f.read().split()[0])
    except Exception:
        return None


def uptime():
    """Human uptime like '3d 2h' / '4h 12m' / '7m', or None."""
    try:
        with open("/proc/uptime") as f:
            s = float(f.read().split()[0])
        d = int(s // 86400)
        h = int((s % 86400) // 3600)
        m = int((s % 3600) // 60)
        if d:
            return "%dd %dh" % (d, h)
        if h:
            return "%dh %dm" % (h, m)
        return "%dm" % m
    except Exception:
        return None


# ── EPG now / next ───────────────────────────────────────────────────────────
def now_next():
    """Current channel + now/next event. Keys present when known:
    channel, now_name, now_begin, now_dur, now_pct, remain_min,
    next_name, next_begin.  None if nothing is playable."""
    try:
        import NavigationInstance
        service = NavigationInstance.instance.getCurrentService()
        info = service.info() if service else None
        if not info:
            return None
        res = {}
        try:
            res["channel"] = info.getName() or ""
        except Exception:
            res["channel"] = ""

        def grab(n):
            try:
                e = info.getEvent(n)
            except Exception:
                e = None
            if not e:
                return None
            try:
                return {"name": e.getEventName() or "",
                        "begin": e.getBeginTime() or 0,
                        "dur": e.getDuration() or 0}
            except Exception:
                return None

        cur = grab(0)
        nxt = grab(1)
        if cur and cur["name"]:
            now_t = time.time()
            el = max(0, now_t - cur["begin"]) if cur["begin"] else 0
            dur = cur["dur"] or 0
            res["now_name"] = cur["name"]
            res["now_begin"] = cur["begin"]
            res["now_dur"] = dur
            res["now_pct"] = max(0, min(100, int(round(el * 100.0 / dur)))) if dur else 0
            res["remain_min"] = max(0, int(round((dur - el) / 60.0))) if dur else 0
        if nxt and nxt["name"]:
            res["next_name"] = nxt["name"]
            res["next_begin"] = nxt["begin"]
        if "now_name" not in res and not res.get("channel"):
            return None
        return res
    except Exception:
        return None


def service_ref():
    """A string id of the currently playing service, for zap detection."""
    try:
        import NavigationInstance
        ref = NavigationInstance.instance.getCurrentlyPlayingServiceReference()
        return ref.toString() if ref else None
    except Exception:
        return None


# ── volume ───────────────────────────────────────────────────────────────────
def volume():
    """{'vol' 0..100, 'mute' bool} or None."""
    try:
        from enigma import eDVBVolumecontrol
        vc = eDVBVolumecontrol.getInstance()
        if not vc:
            return None
        return {"vol": int(vc.getVolume()), "mute": bool(vc.isMuted())}
    except Exception:
        return None


# ── recordings ───────────────────────────────────────────────────────────────
def recording_count():
    try:
        import NavigationInstance
        recs = NavigationInstance.instance.getRecordings()
        return len(recs) if recs else 0
    except Exception:
        return 0


# ── screen grab ──────────────────────────────────────────────────────────────
def grab_dir():
    """Pick a writable place for screenshots, preferring real storage, and put
    them in a WGIsland sub-folder so they're easy to find."""
    for d in ("/media/hdd", "/media/usb", "/media/mmc", "/media/ba", "/tmp"):
        try:
            if os.path.isdir(d) and os.access(d, os.W_OK):
                sub = os.path.join(d, "WGIsland")
                try:
                    os.makedirs(sub, exist_ok=True)
                except Exception:
                    pass
                if os.path.isdir(sub) and os.access(sub, os.W_OK):
                    return sub
                return d
        except Exception:
            continue
    return "/tmp"


def _grab_tool():
    for t in ("/usr/bin/grab", "/usr/sbin/grab"):
        if os.path.exists(t):
            return t
    return "grab"


def grab_screen(mode="video", timeout=6):
    """Grab the screen and return a list of saved file paths (possibly empty).

    Uses the 'grab' tool that ships with OpenATV; the filename is POSITIONAL.
    mode:
      'video' -> video plane only ('-v'): the programme, no OSD / plugin UI.
      'full'  -> full composite (no flag): video + OSD, to check plugin UIs.
      'both'  -> one of each.
    (The old black frame came from passing '-v' and '-o' together; '-v' alone is
    correct for video-only, and no plane flag at all is correct for the full
    composite.) If a video-only grab fails we fall back to the full composite so
    the user still gets something.

    SAFETY: each run goes through subprocess with a hard timeout and the first
    good capture of each kind wins, so a hanging 'grab' can never lock the GUI.
    Call this OFF the Enigma2 main thread.
    """
    import subprocess
    tool = _grab_tool()
    folder = grab_dir()
    stamp = time.strftime("%Y%m%d_%H%M%S")

    def _try(forms, suffix):
        for opts, ext in forms:
            out = os.path.join(folder, "wgisland_%s%s.%s" % (stamp, suffix, ext))
            cmd = [tool] + [o for o in opts.split() if o] + [out]
            try:
                subprocess.call(cmd, timeout=timeout,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                try:
                    if os.path.exists(out):
                        os.remove(out)
                except Exception:
                    pass
                continue
            try:
                if os.path.exists(out) and os.path.getsize(out) > 0:
                    return out
            except Exception:
                pass
        return None

    VID = (("-v -j 95", "jpg"), ("-v", "png"))
    FULL = (("-j 95", "jpg"), ("", "png"))
    out = []
    if mode in ("video", "both"):
        p = _try(VID, "_video" if mode == "both" else "")
        if p:
            out.append(p)
    if mode in ("full", "both"):
        p = _try(FULL, "_full" if mode == "both" else "")
        if p:
            out.append(p)
    if not out and mode == "video":            # video-only failed -> give the full frame
        p = _try(FULL, "")
        if p:
            out.append(p)
    return out
