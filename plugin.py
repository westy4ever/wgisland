# -*- coding: utf-8 -*-
"""WG Island -- plugin entry points.

Launch paths:
  * Blue -> Extensions -> "WG Island"   (always available while watching TV)
  * Plugins menu -> "WG Island"
  * Any button you assign in Settings -> Hotkey (short or long press): WG Island
    is in the plugin menu, so it shows up as an assignable action there. This is
    the flexible, conflict-aware way to summon it -- OK itself can't be used
    because it opens the channel list the instant it is pressed.

On session start the saved picture is re-applied, so settings survive a reboot.
"""
from Plugins.Plugin import PluginDescriptor

from . import island_pep as pep

def _open_island(session, tab=0):
    # hide the resting notch so it doesn't double-draw under the opening card
    try:
        r = getattr(session, "wg_island_rest", None)
        if r:
            r.hide_now()
    except Exception:
        pass
    try:
        from .island_ui import WGIsland
        session.open(WGIsland, tab)
    except Exception:
        import traceback
        tb = traceback.format_exc()
        print("[WGIsland] open failed:\n", tb)
        try:
            from Screens.MessageBox import MessageBox
            session.open(MessageBox, "WG Island could not open:\n\n" + tb[-900:],
                         MessageBox.TYPE_ERROR)
        except Exception:
            pass


class _RestNotch:
    """Owns the resting clock notch: shows it only while live TV is the active
    screen (so menus, the EPG and the island card all hide it), and refreshes
    the clock. The notch is shown, never exec'd, so it never grabs remote keys."""

    def __init__(self, session):
        from enigma import eTimer
        from .island_ui import WGIslandRest
        self.session = session
        self.dlg = session.instantiateDialog(WGIslandRest)
        self._visible = False
        # event-detection state (volume / channel zap / recordings)
        self._last_vol = None
        self._last_mute = None
        self._last_ref = None
        self._last_rec = None
        self._acc = 0
        # prayer-alert / overheat / volume-duck state
        self._last_alert_min = None
        self._last_heat_ts = 0
        self._duck_saved = None
        self._duck_timer = None
        # adhan-over-live-TV state
        self._adhan_active = False
        self._adhan_ref = None
        # one-shot "update available" check at launch
        self._upd_pop = None
        self._upd_checked = False
        self._poll = eTimer()
        self._poll.callback.append(self._tick)
        self._poll.start(400, False)              # fast enough for a live volume pop-up

    def rebuild(self):
        """Recreate the notch dialog (after a size / position change)."""
        try:
            from .island_ui import WGIslandRest
            was = self._visible
            try:
                self.dlg.hide()
            except Exception:
                pass
            self.dlg = self.session.instantiateDialog(WGIslandRest)
            self._visible = False
            if was:
                self.dlg.show()
                self._visible = True
                self.dlg.update_time()
        except Exception as e:
            print("[WGIsland] notch rebuild failed:", e)

    def _live_tv(self):
        try:
            from Screens.InfoBar import InfoBar
            return isinstance(self.session.current_dialog, InfoBar)
        except Exception:
            return False

    def _detect_events(self):
        """Watch volume, the tuned service and recordings; flash the matching
        pop-up on a change. Returns True if a pop-up fired this tick."""
        event = False
        try:
            from . import island_box as box
        except Exception:
            return False
        # volume
        try:
            v = box.volume()
            if v is not None:
                if self._last_vol is None:
                    self._last_vol, self._last_mute = v["vol"], v["mute"]
                elif v["vol"] != self._last_vol or v["mute"] != self._last_mute:
                    self._last_vol, self._last_mute = v["vol"], v["mute"]
                    self.dlg.flash_volume(v["vol"], v["mute"])
                    event = True
        except Exception:
            pass
        # channel zap
        try:
            ref = box.service_ref()
            if ref is not None:
                if self._last_ref is None:
                    self._last_ref = ref
                elif ref != self._last_ref:
                    self._last_ref = ref
                    nn = box.now_next() or {}
                    self.dlg.flash_zap(nn.get("channel") or "", nn.get("now_name") or "")
                    event = True
        except Exception:
            pass
        # recordings
        try:
            rec = box.recording_count()
            self.dlg.set_recording(rec > 0)
            if self._last_rec is None:
                self._last_rec = rec
            elif rec != self._last_rec:
                started = rec > self._last_rec
                self._last_rec = rec
                nm = ""
                try:
                    nm = (box.now_next() or {}).get("channel") or ""
                except Exception:
                    nm = ""
                self.dlg.flash_rec(started, nm)
                event = True
        except Exception:
            pass
        return event

    def _tick(self):
        # a playing adhan is watched every tick, regardless of what's on screen,
        # so it is always restored even if the user zaps away or opens a menu.
        self._adhan_tick()
        try:
            off = (pep.notch_mode() == "off")
        except Exception:
            off = False
        live = self._live_tv() and not off
        try:
            if live and not self._visible:
                self.dlg.show()
                self._visible = True
            elif not live and self._visible:
                self.dlg.hide()
                self._visible = False
            if not self._visible:
                return
            event = self._detect_events()
            self._prayer_alert()
            self._overheat_check()
            self._update_check_once()
            if self._upd_pop:
                res = self._upd_pop
                self._upd_pop = None
                try:
                    self.dlg.flash_message(u"⬆  WG Island",
                                           u"Update available — open WG Island",
                                           0x7FB2FF)
                except Exception:
                    pass
            self._acc += 1
            import time as _t
            flashing = getattr(self.dlg, "_flash_until", 0) > _t.time()
            # refresh content every ~1.2 s, or immediately while a pop-up is live
            if event or flashing or self._acc % 3 == 0:
                self.dlg.update_time()
        except Exception:
            pass

    # ── prayer alert (toast + optional chime + optional volume duck) ──────────
    def _prayer_alert(self):
        try:
            if not pep.prayer_alert():
                return
            import time as _t
            lt = _t.localtime()
            key_min = (lt.tm_year, lt.tm_yday, lt.tm_hour, lt.tm_min)
            if key_min == self._last_alert_min:
                return
            from . import island_prayer as ip
            hit = ip.prayer_now(lt)
            self._last_alert_min = key_min
            if not hit:
                return
            label, pkey = hit
            self.dlg.flash_message(u"\U0001F54C  %s" % label, u"It's time for prayer",
                                   0x7CE0A3)
            mode = pep.adhan_mode()
            if mode == "chime":
                self._play_chime()
                self._duck(pep.duck_mode())
            elif mode == "full":
                self._start_adhan(pkey)
        except Exception:
            pass

    # ── background "update available" check (once per session) ───────────────
    def _update_check_once(self):
        if self._upd_checked:
            return
        self._upd_checked = True
        try:
            from . import island_update as upd

            def make_pop(res):
                self._upd_pop = res
            upd.notify_on_launch(self.session, make_pop)
        except Exception:
            pass

    # ── adhan over live TV ────────────────────────────────────────────────────
    def _start_adhan(self, pkey):
        try:
            from . import island_adhan as adhan
            from . import island_box as box
        except Exception:
            return
        try:
            path = pep.adhan_file(pkey)
            if adhan.start(path, pep.adhan_quiet()):
                self._adhan_active = True
                try:
                    self._adhan_ref = box.service_ref()
                except Exception:
                    self._adhan_ref = None
            else:
                # nothing could play -- at least don't leave the moment silent
                self._play_chime()
        except Exception:
            pass

    def _finish_adhan(self, rezap):
        try:
            from . import island_adhan as adhan
            need = adhan.end()
            if rezap and need:
                adhan.rezap(self.session)
        except Exception:
            pass
        self._adhan_active = False
        self._adhan_ref = None

    def _adhan_tick(self):
        if not self._adhan_active:
            return
        try:
            from . import island_adhan as adhan
        except Exception:
            self._adhan_active = False
            return
        try:
            if adhan.finished_now():
                self._finish_adhan(rezap=True)
                return
            abort = False
            try:
                from . import island_box as box
                ref = box.service_ref()
                if (self._adhan_ref is not None and ref is not None
                        and ref != self._adhan_ref):
                    abort = True                      # user zapped away
            except Exception:
                pass
            if not abort:
                try:
                    import Screens.Standby as _sb
                    if getattr(_sb, "inStandby", None):
                        abort = True                  # box went to standby
                except Exception:
                    pass
            if abort:
                adhan.stop()
                self._finish_adhan(rezap=False)
        except Exception:
            self._adhan_active = False

    def _overheat_check(self):
        try:
            if not pep.overheat_on():
                return
            import time as _t
            now = _t.time()
            if now - self._last_heat_ts < 30:       # check at most every 30 s
                return
            self._last_heat_ts = now
            from . import island_box as box
            temp = box.cpu_temp()
            if temp is not None and temp >= pep.heat_threshold():
                self.dlg.flash_message(u"⚠ Box temperature",
                                       u"%d°C" % int(round(temp)), 0xFF6B6B)
        except Exception:
            pass

    # ── volume duck at prayer time ───────────────────────────────────────────
    def _duck(self, mode):
        if mode not in ("lower", "mute"):
            return
        try:
            from enigma import eTimer, eDVBVolumecontrol
            vc = eDVBVolumecontrol.getInstance()
            if vc is None or self._duck_saved is not None:
                return
            self._duck_saved = (vc.getVolume(), vc.isMuted())
            if mode == "mute":
                if not vc.isMuted():
                    vc.volumeToggleMute()
            else:
                vc.setVolume(max(0, int(vc.getVolume() * 0.25)))
            self._duck_timer = eTimer()
            self._duck_timer.callback.append(self._unduck)
            self._duck_timer.start(60000, True)     # restore after 60 s
        except Exception:
            self._duck_saved = None

    def _unduck(self):
        try:
            from enigma import eDVBVolumecontrol
            vc = eDVBVolumecontrol.getInstance()
            if vc is not None and self._duck_saved is not None:
                vol, muted = self._duck_saved
                vc.setVolume(int(vol))
                if vc.isMuted() != muted:
                    vc.volumeToggleMute()
        except Exception:
            pass
        self._duck_saved = None

    def _play_chime(self):
        """Play the short chime (the user's chime.* if present, else the bundled
        chime.wav) over live TV without blocking the GUI and without taking the
        channel over -- a wav mixes via aplay; other formats go through an ALSA
        player if the box has one."""
        import os
        import threading
        try:
            path = pep.chime_file()
        except Exception:
            path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chime.wav")
        if not path or not os.path.exists(path):
            return
        is_wav = path.lower().endswith(".wav")

        def work():
            players = ['aplay -q "%s"'] if is_wav else [
                'mpg123 -q "%s"', 'ffmpeg -hide_banner -loglevel quiet -nostdin -i "%s" -f alsa default',
                'madplay -q "%s"', 'gst-play-1.0 --quiet "%s"', 'aplay -q "%s"']
            for tmpl in players:
                try:
                    if os.system((tmpl % path) + " >/dev/null 2>&1") == 0:
                        return
                except Exception:
                    continue
        try:
            t = threading.Thread(target=work)
            t.daemon = True
            t.start()
        except Exception:
            pass

    def hide_now(self):
        try:
            self.dlg.hide()
            self._visible = False
        except Exception:
            pass

    def refresh(self):
        # re-evaluate show/hide + content immediately (settings changed)
        try:
            self._tick()
        except Exception:
            pass


def _session_start(reason, session=None, **kw):
    if reason == 0 and session is not None:
        # re-apply the saved picture on boot so the settings survive a reboot
        try:
            pep.restore_last()
        except Exception:
            pass
        try:
            pep.sync_hijri_adj()          # apply the saved Hijri correction
        except Exception:
            pass
        try:
            pep.sync_prayer_config()      # apply saved location + prayer method
        except Exception:
            pass
        # bring up the resting clock notch
        try:
            session.wg_island_rest = _RestNotch(session)
        except Exception as e:
            print("[WGIsland] resting notch init failed:", e)


def _main(session, **kw):
    _open_island(session)


def _cycle_notch(session, **kw):
    """Assignable action: flip the resting notch to the next enabled widget."""
    try:
        pep.step_cycle(1)
        r = getattr(session, "wg_island_rest", None)
        if r:
            r.refresh()
    except Exception as e:
        print("[WGIsland] cycle notch failed:", e)


def Plugins(**kw):
    return [
        PluginDescriptor(
            name="WG Island",
            description="Dynamic-island picture & video controls",
            where=PluginDescriptor.WHERE_SESSIONSTART,
            fnc=_session_start,
        ),
        PluginDescriptor(
            name="WG Island",
            description="Dynamic-island picture & video controls",
            where=PluginDescriptor.WHERE_EXTENSIONSMENU,
            fnc=_main,
        ),
        PluginDescriptor(
            name="WG Island",
            description="Dynamic-island picture & video controls",
            where=PluginDescriptor.WHERE_PLUGINMENU,
            icon=None,
            fnc=_main,
        ),
        # assign this one to any button (Settings -> Hotkey) to flip the notch
        PluginDescriptor(
            name="WG Island: Next notch widget",
            description="Cycle the resting notch (date / clock / prayer / off)",
            where=[PluginDescriptor.WHERE_EXTENSIONSMENU, PluginDescriptor.WHERE_PLUGINMENU],
            fnc=_cycle_notch,
        ),
    ]
