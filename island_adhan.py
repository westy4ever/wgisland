# -*- coding: utf-8 -*-
"""WG Island -- Adhan playback over live TV.

The box has one audio decoder, so a full call to prayer while the picture keeps
running means: silence the broadcast audio, play the adhan through the (now
free) audio path, then restore the channel's audio. Two ways to make room:

  * "decoder"  -- stop the broadcast MPEG-audio decoder (ioctl on the DVB audio
                  device). The video decoder is untouched, so the picture keeps
                  running. The adhan plays through gstreamer; afterwards we ask
                  the caller to re-zap the service, which fully restores audio.
  * "mixer"    -- just lower/mute the master volume and play. Simple and always
                  reversible; best for the short chime.

No adhan audio is bundled (recordings are copyrighted). The user drops their own
adhan.mp3 (and optionally fajr.mp3) into the adhan folder; the short chime.wav
ships as a fallback. All of this is WG Island's own code -- the prayer/Qibla
maths and this playback plumbing use standard public interfaces only.

Everything here is best-effort and heavily guarded: on a box where a path is
unavailable it fails quietly and the caller falls back or simply shows the toast.

    start(path, quiet, logger=None) -> bool   (call from the main thread)
    running()                       -> bool
    finished_now()                  -> True once, when playback has just ended
    stop()                                     (kill playback now)
    end()                                      (undo the quiet; returns needs_rezap)
    rezap(session)                             (restore broadcast audio cleanly)
"""
import os
import time
import threading
import subprocess

# linux/dvb/audio.h :  _IO('o', n) == (ord('o') << 8) | n == 0x6f00 | n
AUDIO_STOP = 0x6F01
AUDIO_PLAY = 0x6F02
AUDIO_CONTINUE = 0x6F04
AUDIO_SET_MUTE = 0x6F06

_AUDIO_DEVS = (
    "/dev/dvb/adapter0/audio0", "/dev/dvb/adapter0/audio1",
    "/dev/dvb/adapter1/audio0", "/dev/dvb/adapter0/audio2",
)

MAX_SECONDS = 300          # hard cap: never hold the audio longer than this
_LOG = "/tmp/wgisland_adhan.log"

# ── module state (one adhan at a time) ───────────────────────────────────────
_proc = None
_active = False
_quiet = "none"
_dec_fd = None
_saved_vol = None
_start_ts = 0.0
_end_latched = False       # finished_now() returns True exactly once


def _log(msg):
    try:
        with open(_LOG, "a") as f:
            f.write("%s  %s\n" % (time.strftime("%H:%M:%S"), msg))
    except Exception:
        pass


# ── broadcast-audio decoder (picture keeps running) ──────────────────────────
def _audio_dev():
    for d in _AUDIO_DEVS:
        try:
            if os.path.exists(d):
                return d
        except Exception:
            pass
    return None


def _decoder_mute(on):
    """Silence (on=True) or restore (on=False) only the broadcast audio decoder."""
    global _dec_fd
    try:
        import fcntl
    except Exception:
        return False
    try:
        if on:
            if _dec_fd is not None:
                return True
            dev = _audio_dev()
            if not dev:
                _log("no DVB audio device found")
                return False
            try:
                fd = os.open(dev, os.O_RDWR)
            except Exception:
                fd = os.open(dev, os.O_RDWR | os.O_NONBLOCK)
            ok = False
            try:
                fcntl.ioctl(fd, AUDIO_SET_MUTE, 1)
                ok = True
            except Exception:
                try:
                    fcntl.ioctl(fd, AUDIO_STOP)
                    ok = True
                except Exception:
                    ok = False
            if ok:
                _dec_fd = fd
                _log("decoder muted via %s" % dev)
                return True
            try:
                os.close(fd)
            except Exception:
                pass
            return False
        else:
            if _dec_fd is None:
                return True
            try:
                try:
                    fcntl.ioctl(_dec_fd, AUDIO_SET_MUTE, 0)
                except Exception:
                    try:
                        fcntl.ioctl(_dec_fd, AUDIO_CONTINUE)
                    except Exception:
                        pass
                    try:
                        fcntl.ioctl(_dec_fd, AUDIO_PLAY)
                    except Exception:
                        pass
            finally:
                try:
                    os.close(_dec_fd)
                except Exception:
                    pass
                _dec_fd = None
            _log("decoder restored")
            return True
    except Exception as e:
        _log("decoder_mute(%s) error: %s" % (on, e))
        if not on:
            try:
                if _dec_fd is not None:
                    os.close(_dec_fd)
            except Exception:
                pass
            _dec_fd = None
        return False


# ── master volume (mixer) ────────────────────────────────────────────────────
def _mixer_lower(mute=False):
    global _saved_vol
    try:
        from enigma import eDVBVolumecontrol
        vc = eDVBVolumecontrol.getInstance()
        if vc is None or _saved_vol is not None:
            return
        _saved_vol = (vc.getVolume(), vc.isMuted())
        if mute:
            if not vc.isMuted():
                vc.volumeToggleMute()
        else:
            vc.setVolume(max(0, int(vc.getVolume() * 0.25)))
    except Exception:
        _saved_vol = None


def _mixer_restore():
    global _saved_vol
    try:
        from enigma import eDVBVolumecontrol
        vc = eDVBVolumecontrol.getInstance()
        if vc is not None and _saved_vol is not None:
            vol, muted = _saved_vol
            vc.setVolume(int(vol))
            if vc.isMuted() != muted:
                vc.volumeToggleMute()
    except Exception:
        pass
    _saved_vol = None


# ── the external player (first one that starts wins) ─────────────────────────
def _player_cmds(path):
    low = path.lower()
    is_wav = low.endswith(".wav")
    cmds = []
    if not is_wav:
        # after the broadcast decoder is freed, gstreamer plays through it
        cmds.append(["gst-play-1.0", "--quiet", path])
        cmds.append(["gst-launch-1.0", "playbin", "uri=file://" + path])
        cmds.append(["ffmpeg", "-hide_banner", "-loglevel", "quiet",
                     "-nostdin", "-i", path, "-f", "alsa", "default"])
        cmds.append(["mpg123", "-q", path])
        cmds.append(["madplay", "-q", path])
    # wav (or last-ditch for anything aplay can read)
    cmds.append(["aplay", "-q", path])
    cmds.append(["gst-play-1.0", "--quiet", path])
    return cmds


def _spawn(path):
    """Try players in order; return a live Popen or None."""
    for cmd in _player_cmds(path):
        try:
            p = subprocess.Popen(cmd, stdout=open(os.devnull, "wb"),
                                 stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        except Exception:
            continue
        # give it a beat; if it died instantly the player/sink is unusable
        time.sleep(0.25)
        if p.poll() is None:
            _log("playing with: %s" % " ".join(cmd))
            return p
        _log("player exited immediately: %s" % " ".join(cmd))
    _log("no usable player for %s" % path)
    return None


# ── public API ───────────────────────────────────────────────────────────────
def running():
    global _proc
    if not _active:
        return False
    if _proc is not None and _proc.poll() is None:
        if time.time() - _start_ts <= MAX_SECONDS:
            return True
    return False


def finished_now():
    """True exactly once, after playback ends (or the cap is hit), so the caller
    can restore the channel. Stays False until the next start()."""
    global _end_latched
    if not _active or _end_latched:
        return False
    done = (_proc is None) or (_proc.poll() is not None) \
        or (time.time() - _start_ts > MAX_SECONDS)
    if done:
        _end_latched = True
        return True
    return False


def start(path, quiet, logger=None):
    """Silence the channel per `quiet` and start the adhan. Main thread."""
    global _proc, _active, _quiet, _start_ts, _end_latched
    if _active:
        return False
    if not path or not os.path.exists(path):
        _log("adhan file missing: %r" % path)
        return False
    _quiet = quiet or "none"
    if _quiet == "decoder":
        if not _decoder_mute(True):
            # fall back to lowering the master volume
            _quiet = "mixer"
            _mixer_lower(mute=False)
    elif _quiet == "mixer":
        _mixer_lower(mute=False)
    _proc = _spawn(path)
    if _proc is None:
        # nothing played -- undo the quiet immediately
        _quiet_off()
        return False
    _active = True
    _end_latched = False
    _start_ts = time.time()
    return True


def stop():
    """Kill playback now (zap away / standby / EXIT). Leaves the quiet for end()."""
    global _proc
    try:
        if _proc is not None and _proc.poll() is None:
            _proc.terminate()
            for _ in range(10):
                if _proc.poll() is not None:
                    break
                time.sleep(0.05)
            if _proc.poll() is None:
                _proc.kill()
    except Exception:
        pass


def _quiet_off():
    if _quiet == "decoder":
        _decoder_mute(False)
    elif _quiet == "mixer":
        _mixer_restore()


def end():
    """Undo the quiet. Returns True if the caller should re-zap to fully restore
    broadcast audio (decoder path)."""
    global _active, _proc
    need_rezap = (_quiet == "decoder")
    _quiet_off()
    _active = False
    _proc = None
    return need_rezap


def rezap(session):
    """Re-play the current service so its audio decoder restarts cleanly."""
    try:
        ref = session.nav.getCurrentlyPlayingServiceReference()
        if ref:
            session.nav.playService(ref)
            return True
    except Exception as e:
        _log("rezap error: %s" % e)
    return False
