# -*- coding: utf-8 -*-
"""WG Island -- the on-screen dynamic island.

A transparent overlay shown over live TV. A glass pill at the top morphs open
into a control card (Picture / Enhance tabs) whose rows adjust the box's PEP
picture settings live. It auto-hides after a few seconds idle and closes on
EXIT, remembering the picture so it survives a reboot.
"""
from enigma import eTimer, eSize, ePoint, gRGB, getDesktop
from Screens.Screen import Screen
import os

from Screens.ChoiceBox import ChoiceBox
from Components.ActionMap import NumberActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap

from . import island_pep as pep

# ── design-space geometry (1920x1080), scaled to the real screen ─────────────
try:
    _SW = getDesktop(0).size().width() or 1920
except Exception:
    _SW = 1920
_SCALE = max(0.5, min(2.0, _SW / 1920.0))


def sc(v):
    return int(round(v * _SCALE))


_HERE = os.path.dirname(os.path.abspath(__file__))
_ACCENT_PNG = os.path.join(_HERE, "accent.png")

# ── minimal i18n (English / Arabic) ──────────────────────────────────────────
_I18N_AR = {
    "Picture": u"الصورة", "Enhance": u"تحسين", "Display": u"العرض",
    "Prayer": u"الصلاة", "Calendar": u"التقويم",
    "Preset": u"نمط", "Brightness": u"السطوع", "Contrast": u"التباين",
    "Colour": u"اللون", "Hue": u"تدرج اللون", "Sharpness": u"الحدة",
    "Size": u"الحجم", "Reset all (normal)": u"إعادة الضبط",
    "Background opacity": u"شفافية الخلفية", "Accent colour": u"لون التمييز",
    "Resting notch shows": u"محتوى الشريط", "Choose cycle widgets": u"عناصر التبديل",
    "Clock format": u"صيغة الساعة", "Clock colour": u"لون الساعة",
    "Hijri date adjust": u"ضبط التاريخ الهجري", "Location": u"الموقع",
    "Prayer method": u"طريقة الحساب", "Asr method": u"مذهب العصر",
    "Imsak": u"الإمساك", "Fine-tune prayers": u"ضبط دقيق للأوقات",
    "Prayer alert": u"تنبيه الصلاة", "Alert sound": u"صوت التنبيه",
    "Lower TV at prayer": u"خفض الصوت عند الصلاة", "Ramadan auto": u"وضع رمضان تلقائي",
    "Notch position": u"موضع الشريط", "Notch size": u"حجم الشريط",
    "Language": u"اللغة", "Overheat warning": u"تنبيه الحرارة",
    "Volume pop-up": u"نافذة الصوت", "Channel pop-up": u"نافذة القناة",
    "Recording alerts": u"تنبيه التسجيل", "Screenshot captures": u"لقطة الشاشة",
    "Grab current screen": u"التقاط الشاشة",
    "Fajr": u"الفجر", "Dhuhr": u"الظهر", "Asr": u"العصر",
    "Maghrib": u"المغرب", "Isha": u"العشاء", "Jumu'ah": u"الجمعة",
    "Until Iftar": u"حتى الإفطار", "Until Imsak": u"حتى الإمساك",
    "Left until": u"المتبقي حتى", "Next prayer": u"الصلاة القادمة",
    "loading": u"جار التحميل", "Tomorrow": u"غداً",
    "WG Island": u"جزيرة WG",
    "move": u"تنقل", "adjust": u"ضبط", "tabs": u"تبويبات",
    "choose": u"اختيار", "close": u"إغلاق", "month": u"الشهر", "year": u"السنة",
    "today": u"اليوم",
    # ── Qibla screen ──
    "Qibla direction": u"اتجاه القبلة", "Qibla": u"القبلة",
    "Direction to the Kaaba": u"الاتجاه نحو الكعبة",
    "from true North": u"من الشمال الحقيقي",
    "to the Kaaba": u"إلى الكعبة",
    "Face North, then turn to the arrow": u"اتجه نحو الشمال ثم استدر نحو السهم",
    "Use a phone compass to find North": u"استخدم بوصلة الهاتف لتحديد الشمال",
    "N": u"شمال", "NE": u"شمال شرق", "E": u"شرق", "SE": u"جنوب شرق",
    "S": u"جنوب", "SW": u"جنوب غرب", "W": u"غرب", "NW": u"شمال غرب",
    # ── Adhan ──
    "Adhan": u"الأذان", "During adhan": u"أثناء الأذان",
    "Adhan audio…": u"صوت الأذان…", "Adhan audio": u"صوت الأذان",
    "Silent": u"صامت", "Short chime": u"نغمة قصيرة", "Full adhan": u"أذان كامل",
    "Mute channel": u"كتم القناة", "Lower volume": u"خفض الصوت",
    "Folder": u"المجلد", "Default adhan": u"الأذان الافتراضي",
    "Fajr adhan": u"أذان الفجر", "not set — chime will be used": u"غير محدد — ستُستخدم النغمة",
    "Test now": u"تجربة الآن", "Stop": u"إيقاف", "Playing…": u"يُشغَّل…",
    "built-in chime": u"النغمة المدمجة",
    "Drop any azan files (any name) into the folder above.":
        u"ضع أي ملفات أذان (بأي اسم) في المجلد أعلاه.",
    "OK/YELLOW pick which to use   ·   set Adhan to “Full adhan”.":
        u"OK/الأصفر لاختيار الملف   ·   واضبط الأذان على «أذان كامل».",
    "OK pick   ·   GREEN test   ·   RED stop   ·   EXIT close":
        u"OK اختيار   ·   الأخضر تجربة   ·   الأحمر إيقاف   ·   خروج إغلاق",
    "Set which sound?": u"اختر الصوت لأي خانة؟", "Choose file": u"اختر الملف",
    "Auto-detect": u"تلقائي", "Same as default adhan": u"نفس الأذان الافتراضي",
    "Built-in chime": u"النغمة المدمجة",
    # ── software update ──
    "Check for updates": u"التحقق من التحديثات", "Software update": u"تحديث البرنامج",
    "Checking for updates…": u"جارٍ التحقق من التحديثات…",
    "Couldn't check": u"تعذّر التحقق", "Update available": u"يتوفّر تحديث",
    "You're up to date": u"لديك أحدث إصدار",
    "OK install   ·   EXIT close": u"OK تثبيت   ·   خروج إغلاق",
    "EXIT close": u"خروج إغلاق", "Update ready": u"تحديث جاهز",
    "A WG Island update is available.": u"يتوفّر تحديث لـ WG Island.",
    "Update now?": u"تحديث الآن؟",
    "in": u"خلال", "Prayer ticker": u"شريط متحرك",
}


def T(key):
    try:
        from . import island_pep as pep
        if pep.lang() == "ar":
            return _I18N_AR.get(key, key)
    except Exception:
        pass
    return key

ROWS = 10                        # visible row slots (Enhance has 10 controls)
# a notch flush at the top centre that springs open into the card (Nusa look)
_PILL = (780, 0, 360, 48)        # collapsed notch:  x, y, w, h
_CARD = (360, 0, 1200, 860)      # expanded card:    x, y, w, h
_ROW_TOP, _ROW_H = 196, 58
_CARD_X, _CARD_Y, _CARD_W, _CARD_H = _CARD
_TUCK = 30                       # push the panel's rounded top off-screen -> flush notch
PRAYER_TAB = 3                   # index of the Prayer tab
CAL_TAB = 4                      # index of the Calendar tab
_CAL_LEFT, _CAL_TOP, _CAL_COLW, _CAL_ROWH = 70, 296, 0, 76
_WDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
_MONTHS = ["January", "February", "March", "April", "May", "June", "July",
           "August", "September", "October", "November", "December"]

# ── Nusa palette ─────────────────────────────────────────────────────────────
_ACCENT = "#7FB2FF"              # accent blue
_ACCENT_RGB = 0x7FB2FF
_CARD_BG = "#F2101116"           # surface #101116 at ~95% (AARRGGBB)
_LINE = "#24FFFFFF"              # hairline inset border (~14% white)
_INK = "#F5F5F7"                 # primary text
_MU_RGB = 0xA7A8AE               # muted text (~.64)
_SURF2 = "#16171D"               # pills / chips
_SURF2_RGB = 0x16171D
_SEL_RGB = 0x1E2633              # focused row highlight
_SEL_OFF_RGB = 0x101116          # non-focused row (= card bg, invisible)
_PILLSEL_RGB = 0x24405F          # focused value pill (blue tint)
_INK_RGB = 0xF5F5F7


_CARD_UPD_PROMPTED = False


class WGIsland(Screen):
    def __init__(self, session, start_tab=0):
        Screen.__init__(self, session)
        self.skinName = ["WGIsland"]
        self.skin = self._build_skin()

        self._tabs = [("Picture", self._picture_rows), ("Enhance", self._enhance_rows),
                      ("Display", self._display_rows), ("Prayer", self._prayer_rows),
                      ("Calendar", lambda: [])]
        try:
            self._tab = int(start_tab) if 0 <= int(start_tab) < 5 else 0
        except Exception:
            self._tab = 0
        self._rows = []
        self._sel = 0
        self._base = 0
        self._open = False
        self._closing = False
        import time as _t
        _n = _t.localtime()
        self._cal_y, self._cal_m = _n.tm_year, _n.tm_mon

        self["panel"] = Label("")
        self["accent"] = Pixmap()
        self["title"] = Label("WG Island")
        self["tabPic"] = Label("Picture")
        self["tabEnh"] = Label("Enhance")
        self["tabDsp"] = Label("Display")
        self["tabPray"] = Label("Prayer")
        self["tabCal"] = Label("Calendar")
        self["hint"] = Label(u"▲▼ move   ·   ◀▶ adjust   ·   1–5 tabs   ·   OK choose   ·   EXIT close")
        for i in range(ROWS):
            self["sel%d" % i] = Label("")
            self["pill%d" % i] = Label("")
            self["name%d" % i] = Label("")
            self["val%d" % i] = Label("")
            self["lch%d" % i] = Label(u"◀")
            self["rch%d" % i] = Label(u"▶")
        # calendar widgets (shown only on the Calendar tab)
        self["calTitle"] = Label("")
        self["calToday"] = Label("")
        for c in range(7):
            self["calWd%d" % c] = Label("")
        self["calOcc"] = Label("")
        for i in range(42):
            self["calCell%d" % i] = Label("")
            self["calHij%d" % i] = Label("")
            self["calDot%d" % i] = Label("")

        self["actions"] = NumberActionMap(
            ["DirectionActions", "OkCancelActions", "NumberActions", "ColorActions"],
            {
                "up": self._up, "down": self._down,
                "left": self._left, "right": self._right,
                "ok": self._ok, "cancel": self._close,
                "1": lambda *a: self._set_tab(0), "2": lambda *a: self._set_tab(1),
                "3": lambda *a: self._set_tab(2), "4": lambda *a: self._set_tab(3),
                "5": lambda *a: self._set_tab(4),
                "red": lambda: self._set_tab(0), "green": lambda: self._set_tab(1),
                "yellow": lambda: self._set_tab(2), "blue": lambda: self._set_tab(CAL_TAB),
            }, -1)

        self._anim = eTimer()
        self._anim.callback.append(self._anim_tick)
        self._idle = eTimer()
        self._idle.callback.append(self._close)
        self.onLayoutFinish.append(self._start)
        self.onClose.append(self._on_close)

    # ── skin ─────────────────────────────────────────────────────────────────
    def _build_skin(self):
        px, py, pw, ph = _PILL
        parts = ['<screen name="WGIsland" position="0,0" size="%d,%d" flags="wfNoBorder" backgroundColor="transparent" title="WG Island">' % (sc(1920), sc(1080))]
        # the glass panel: a top-flush notch that springs open into the card.
        # its rounded top is tucked _TUCK px above the screen so only the bottom
        # corners show (no version-specific cornerEdges needed)
        parts.append('<widget name="panel" position="%d,%d" size="%d,%d" backgroundColor="%s" transparent="0" cornerRadius="%d" zPosition="0" />'
                     % (sc(px), sc(py - _TUCK), sc(pw), sc(ph + _TUCK), _CARD_BG, sc(30)))
        # header: title + signature gradient accent bar (Nusa)
        parts.append('<widget name="title" position="%d,%d" size="%d,%d" font="Bold;%d" foregroundColor="%s" transparent="1" zPosition="2" />'
                     % (sc(_CARD_X + 44), sc(_CARD_Y + 40), sc(500), sc(48), sc(30), _INK))
        parts.append('<widget name="accent" position="%d,%d" size="%d,%d" pixmap="%s" scale="1" alphatest="blend" zPosition="2" />'
                     % (sc(_CARD_X + 46), sc(_CARD_Y + 92), sc(176), sc(7), _ACCENT_PNG))
        for name, off in (("tabPic", 820), ("tabEnh", 660), ("tabDsp", 500),
                          ("tabPray", 340), ("tabCal", 180)):
            parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" transparent="1" halign="center" zPosition="2" />'
                         % (name, sc(_CARD_X + _CARD_W - off), sc(_CARD_Y + 44), sc(160), sc(44), sc(24)))
        # rows
        name_x = _CARD_X + 44
        pill_w, pill_h = 300, 50
        pill_x = _CARD_X + _CARD_W - pill_w - 60
        for i in range(ROWS):
            ry = _ROW_TOP + i * _ROW_H
            parts.append('<widget name="sel%d" position="%d,%d" size="%d,%d" backgroundColor="%s" transparent="0" cornerRadius="%d" zPosition="1" />'
                         % (i, sc(_CARD_X + 24), sc(_CARD_Y + ry), sc(_CARD_W - 48), sc(_ROW_H - 6), "#101116", sc(16)))
            parts.append('<widget name="name%d" position="%d,%d" size="%d,%d" font="Regular;%d" transparent="1" foregroundColor="%s" valign="center" zPosition="2" />'
                         % (i, sc(name_x), sc(_CARD_Y + ry), sc(700), sc(_ROW_H - 6), sc(27), _INK))
            parts.append('<widget name="pill%d" position="%d,%d" size="%d,%d" backgroundColor="%s" transparent="0" cornerRadius="%d" zPosition="2" />'
                         % (i, sc(pill_x), sc(_CARD_Y + ry + 3), sc(pill_w), sc(pill_h), _SURF2, sc(14)))
            parts.append('<widget name="lch%d" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="%s" transparent="1" halign="center" valign="center" zPosition="3" />'
                         % (i, sc(pill_x + 10), sc(_CARD_Y + ry + 3), sc(34), sc(pill_h), sc(22), _ACCENT))
            parts.append('<widget name="val%d" position="%d,%d" size="%d,%d" font="Bold;%d" foregroundColor="%s" transparent="1" halign="center" valign="center" zPosition="3" />'
                         % (i, sc(pill_x + 44), sc(_CARD_Y + ry + 3), sc(pill_w - 88), sc(pill_h), sc(25), _INK))
            parts.append('<widget name="rch%d" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="%s" transparent="1" halign="center" valign="center" zPosition="3" />'
                         % (i, sc(pill_x + pill_w - 44), sc(_CARD_Y + ry + 3), sc(34), sc(pill_h), sc(22), _ACCENT))
        parts.append('<widget name="hint" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#7E8088" transparent="1" valign="center" zPosition="2" />'
                     % (sc(_CARD_X + 44), sc(_CARD_Y + _CARD_H - 54), sc(_CARD_W - 88), sc(40), sc(21)))
        # ── calendar grid (Calendar tab) ──────────────────────────────────────
        colw = (_CARD_W - 2 * _CAL_LEFT) // 7
        gx = _CARD_X + _CAL_LEFT
        parts.append('<widget name="calTitle" position="%d,%d" size="%d,%d" font="Bold;%d" foregroundColor="%s" transparent="1" halign="center" zPosition="2" />'
                     % (sc(_CARD_X), sc(_CARD_Y + 200), sc(_CARD_W), sc(48), sc(30), _INK))
        for c in range(7):
            col = "#FF8FB3" if c in (0, 6) else "#7E8088"   # weekend headers tinted
            parts.append('<widget name="calWd%d" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="%s" transparent="1" halign="center" zPosition="2" />'
                         % (c, sc(gx + c * colw), sc(_CARD_Y + _CAL_TOP - 52), sc(colw), sc(36), sc(22), col))
        # today highlight (moved behind today's cell at runtime)
        parts.append('<widget name="calToday" position="0,0" size="%d,%d" backgroundColor="%s" transparent="0" cornerRadius="%d" zPosition="1" />'
                     % (sc(66), sc(66), _ACCENT, sc(33)))
        for i in range(42):
            r, c = i // 7, i % 7
            cx = gx + c * colw
            cy = _CARD_Y + _CAL_TOP + r * _CAL_ROWH
            parts.append('<widget name="calCell%d" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="%s" transparent="1" halign="center" valign="center" zPosition="2" />'
                         % (i, sc(cx), sc(cy), sc(colw), sc(_CAL_ROWH), sc(27), _INK))
            # small Hijri day in the cell's top-right corner
            parts.append('<widget name="calHij%d" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#6E7E8E" transparent="1" halign="right" valign="top" zPosition="2" />'
                         % (i, sc(cx), sc(cy + 4), sc(colw - 12), sc(26), sc(16)))
            # occasion dot at the cell's bottom-centre
            parts.append('<widget name="calDot%d" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="%s" transparent="1" halign="center" valign="bottom" zPosition="3" />'
                         % (i, sc(cx), sc(cy + _CAL_ROWH - 24), sc(colw), sc(20), sc(18), "#FFC466"))
        # occasions legend under the grid
        parts.append('<widget name="calOcc" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#FFC466" transparent="1" halign="center" valign="center" zPosition="2" />'
                     % (sc(_CARD_X + 44), sc(_CARD_Y + _CAL_TOP + 6 * _CAL_ROWH + 6), sc(_CARD_W - 88), sc(34), sc(21)))
        parts.append('</screen>')
        return "".join(parts)

    # ── lifecycle ──────────────────────────────────────────────────────────────
    def _start(self):
        self._hide_content()
        self._apply_opacity()
        self._load_tab()
        self._morph(opening=True)
        self._check_update_prompt()

    # ── auto update check on open: prompt Yes/No if a newer build exists ───────
    def _check_update_prompt(self):
        global _CARD_UPD_PROMPTED
        if _CARD_UPD_PROMPTED:        # at most once per Enigma2 session
            return
        try:
            from . import island_update as upd  # noqa
        except Exception:
            return
        self._upd_res = None
        import threading

        def work():
            try:
                from . import island_update as upd
                self._upd_res = upd.check(force=False)
            except Exception:
                self._upd_res = {}
        threading.Thread(target=work, name="wgi-card-upd", daemon=True).start()
        try:
            self._upd_timer = eTimer()
            self._upd_timer.callback.append(self._upd_prompt_poll)
            self._upd_timer.start(500, False)
        except Exception:
            self._upd_timer = None

    def _upd_prompt_poll(self):
        if getattr(self, "_upd_res", None) is None:
            return
        global _CARD_UPD_PROMPTED
        try:
            if self._upd_timer is not None:
                self._upd_timer.stop()
                self._upd_timer = None
        except Exception:
            pass
        res = self._upd_res or {}
        if not res.get("available"):
            return
        _CARD_UPD_PROMPTED = True
        changes = res.get("changes") or []
        msg = T("A WG Island update is available.") + "\n\n"
        if changes:
            msg += "\n".join(u"• " + c for c in changes[:5]) + "\n\n"
        msg += T("Update now?")
        try:
            self._idle.stop()                 # don't auto-close under the dialog
        except Exception:
            pass

        def ans(yes):
            try:
                from . import island_update as upd
                if yes:
                    upd.open_update(self.session)
                    return
            except Exception:
                pass
            self._kick_idle()

        try:
            from Screens.MessageBox import MessageBox
            self.session.openWithCallback(ans, MessageBox, msg,
                                          MessageBox.TYPE_YESNO, default=True)
        except Exception:
            self._kick_idle()

    def _on_close(self):
        try:
            self._anim.stop()
            self._idle.stop()
        except Exception:
            pass
        pep.remember_last()

    def _kick_idle(self):
        # auto-close disabled: the island stays open until EXIT
        try:
            self._idle.stop()
        except Exception:
            pass

    # ── morph animation (Nusa spring) ────────────────────────────────────────
    _FRAMES = 12

    def _morph(self, opening):
        self._closing = not opening
        self._anim_dir = 1 if opening else -1
        self._anim_f = 0 if opening else self._FRAMES
        try:
            self._anim.start(16, False)
        except Exception:
            self._anim_done(opening)

    def _panel_rect(self, x, y, w, h):
        # tuck the rounded top off-screen so the notch sits flush at the top
        try:
            inst = self["panel"].instance
            if inst is not None:
                inst.move(ePoint(sc(int(x)), sc(int(y - _TUCK))))
                inst.resize(eSize(sc(max(1, int(w))), sc(max(1, int(h + _TUCK)))))
        except Exception:
            pass

    def _anim_tick(self):
        n = self._FRAMES
        self._anim_f += self._anim_dir
        t = max(0.0, min(1.0, self._anim_f / float(n)))
        if self._anim_dir > 0:
            # spring overshoot ~ cubic-bezier(.34,1.32,.5,1): pop past and settle
            s = 1.30
            u = t - 1.0
            e = 1.0 + (s + 1.0) * u * u * u + s * u * u
        else:
            e = t * t                              # ease-in on close
        px, py, pw, ph = _PILL
        cx, cy, cw, ch = _CARD
        self._panel_rect(px + (cx - px) * e, py + (cy - py) * e,
                         pw + (cw - pw) * e, ph + (ch - ph) * e)
        if (self._anim_dir > 0 and self._anim_f >= n) or (self._anim_dir < 0 and self._anim_f <= 0):
            fx = _CARD if self._anim_dir > 0 else _PILL
            self._panel_rect(*fx)                  # snap to the exact final rect
            self._anim.stop()
            self._anim_done(self._anim_dir > 0)

    def _anim_done(self, opened):
        if opened:
            self._open = True
            self._show_content()
            self._paint()
            self._kick_idle()
        else:
            self.close()

    def _apply_opacity(self):
        try:
            inst = self["panel"].instance
            if inst is not None:
                inst.setBackgroundColor(gRGB(pep.opacity_argb()))
                # force a live re-composite with the video behind
                try:
                    inst.invalidate()
                except Exception:
                    try:
                        inst.hide()
                        inst.show()
                    except Exception:
                        pass
        except Exception:
            pass

    def _row_widgets(self):
        return (["sel%d" % i for i in range(ROWS)] + ["pill%d" % i for i in range(ROWS)]
                + ["name%d" % i for i in range(ROWS)] + ["val%d" % i for i in range(ROWS)]
                + ["lch%d" % i for i in range(ROWS)] + ["rch%d" % i for i in range(ROWS)])

    def _cal_widgets(self):
        return (["calTitle", "calToday", "calOcc"] + ["calWd%d" % c for c in range(7)]
                + ["calCell%d" % i for i in range(42)] + ["calHij%d" % i for i in range(42)]
                + ["calDot%d" % i for i in range(42)])

    def _hide_content(self):
        for n in (["accent", "title", "tabPic", "tabEnh", "tabDsp", "tabPray", "tabCal", "hint"]
                  + self._row_widgets() + self._cal_widgets()):
            try:
                self[n].hide()
            except Exception:
                pass

    def _show_content(self):
        for n in ["accent", "title", "tabPic", "tabEnh", "tabDsp", "tabPray", "tabCal", "hint"]:
            try:
                self[n].show()
            except Exception:
                pass

    # ── colour helpers (colours live on the widget .instance, not the component)
    # On this box a bare setBackground/ForegroundColor does not repaint a widget
    # that is already on screen, so a row that loses focus keeps its old tint
    # until something forces a composite. _repaint() forces it.
    def _repaint(self, inst):
        try:
            inst.invalidate()
        except Exception:
            try:
                inst.hide()
                inst.show()
            except Exception:
                pass

    def _fg(self, key, rgb):
        try:
            inst = self[key].instance
            if inst is not None:
                inst.setForegroundColor(gRGB(rgb))
                self._repaint(inst)
        except Exception:
            pass

    def _box(self, key, rgb, show):
        try:
            inst = self[key].instance
            if inst is None:
                return
            inst.setBackgroundColor(gRGB(rgb))
            if show:
                inst.show()
                self._repaint(inst)
            else:
                inst.hide()
        except Exception:
            pass

    # ── tab / rows model ─────────────────────────────────────────────────────
    def _picture_rows(self):
        rows = [{"type": "preset", "label": "Preset"}]
        for key, lbl, proc, kind in pep.available(pep.PICTURE):
            rows.append({"type": "slider", "label": lbl, "proc": proc, "kind": kind})
        if pep.size_supported():
            rows.append({"type": "size", "label": "Size"})
        rows.append({"type": "reset", "label": "Reset all (normal)"})
        return rows

    def _enhance_rows(self):
        rows = []
        for key, lbl, proc, kind in pep.available(pep.ENHANCE):
            rows.append({"type": "slider", "label": lbl, "proc": proc, "kind": kind})
        if not rows:
            rows.append({"type": "info", "label": "No enhancement controls on this box"})
        return rows

    def _display_rows(self):
        return [{"type": "opacity", "label": "Background opacity"},
                {"type": "accent", "label": "Accent colour"},
                {"type": "notch", "label": "Resting notch shows"},
                {"type": "cyclewidgets", "label": "Choose cycle widgets"},
                {"type": "notchpos", "label": "Notch position"},
                {"type": "notchsize", "label": "Notch size"},
                {"type": "clockfmt", "label": "Clock format"},
                {"type": "clockcol", "label": "Clock colour"},
                {"type": "lang", "label": "Language"},
                {"type": "hijriadj", "label": "Hijri date adjust"},
                {"type": "overheat", "label": "Overheat warning"},
                {"type": "pvol", "label": "Volume pop-up"},
                {"type": "pzap", "label": "Channel pop-up"},
                {"type": "prec", "label": "Recording alerts"},
                {"type": "grabmode", "label": "Screenshot captures"},
                {"type": "grab", "label": "Grab current screen"},
                {"type": "update", "label": "Check for updates"}]

    def _prayer_rows(self):
        return [{"type": "location", "label": "Location"},
                {"type": "method", "label": "Prayer method"},
                {"type": "asr", "label": "Asr method"},
                {"type": "imsak", "label": "Imsak"},
                {"type": "padj", "label": "Fine-tune prayers"},
                {"type": "alert", "label": "Prayer alert"},
                {"type": "adhanmode", "label": "Adhan"},
                {"type": "adhanquiet", "label": "During adhan"},
                {"type": "duck", "label": "Lower TV at prayer"},
                {"type": "ramadan", "label": "Ramadan auto"},
                {"type": "qibla", "label": "Qibla direction"},
                {"type": "adhanaudio", "label": "Adhan audio…"}]

    def _load_tab(self):
        self._rows = self._tabs[self._tab][1]()
        self._sel = 0
        self._base = 0
        if self._tab == CAL_TAB:
            import time
            n = time.localtime()
            self._cal_y, self._cal_m = n.tm_year, n.tm_mon

    def _set_tab(self, t):
        if not self._open:
            return
        self._kick_idle()
        if t == self._tab or t >= len(self._tabs):
            return
        self._tab = t
        self._load_tab()
        self._paint()

    # ── painting ───────────────────────────────────────────────────────────────
    def _row_value(self, row):
        rt = row["type"]
        if rt == "slider":
            v = pep.read_pct(row["proc"])
            return "%d%%" % v if v is not None else "--"
        if rt == "preset":
            return pep.match_preset() or "Custom"
        if rt == "size":
            return pep.get_policy() or "--"
        if rt == "opacity":
            return "%d%%" % pep.get_opacity()
        if rt == "notch":
            return pep.notch_mode_name()
        if rt == "clockfmt":
            return pep.clock_format_name()
        if rt == "clockcol":
            return pep.clock_color_name()
        if rt == "hijriadj":
            return pep.hijri_adj_name()
        if rt == "accent":
            return pep.accent_color_name()
        if rt == "pvol":
            return pep.on_off(pep.popup_volume())
        if rt == "pzap":
            return pep.on_off(pep.popup_zap())
        if rt == "prec":
            return pep.on_off(pep.popup_rec())
        if rt == "cyclewidgets":
            return "%d of %d" % (pep.cycle_enabled_count(), len(pep.NOTCH_MODES))
        if rt == "grabmode":
            return pep.grab_mode_name()
        if rt == "location":
            return pep.location_name()
        if rt == "method":
            return pep.method_name()
        if rt == "asr":
            return pep.asr_name()
        if rt == "imsak":
            return "%d min" % pep.imsak_offset()
        if rt == "alert":
            return pep.on_off(pep.prayer_alert())
        if rt == "alertsnd":
            return pep.on_off(pep.alert_sound())
        if rt == "adhanmode":
            return pep.adhan_mode_name()
        if rt == "adhanquiet":
            return pep.adhan_quiet_name()
        if rt == "duck":
            return pep.duck_name()
        if rt == "ramadan":
            return pep.on_off(pep.ramadan_auto())
        if rt == "qibla":
            b, d8, _d16, _dist, _city = pep.qibla_info()
            return u"%d° %s" % (int(round(b)), d8)
        if rt == "notchpos":
            return pep.notch_pos_name()
        if rt == "notchsize":
            return pep.notch_size_name()
        if rt == "lang":
            return pep.lang_name()
        if rt == "overheat":
            return (pep.on_off(pep.overheat_on()) if not pep.overheat_on()
                    else u"%d°C" % pep.heat_threshold())
        if rt == "padj":
            n = sum(1 for _l, k in pep.PRAYER_KEYS if pep.get_padj(k))
            return ("%d set" % n) if n else "none"
        return ""

    # tab label colours: 4 match their colour button (red/green/yellow/blue);
    # Prayer has no colour button so it gets a teal of its own
    _TAB_COL = {0: 0xFF5A5A, 1: 0x5EE08A, 2: 0xFFE24D, 3: 0x66E0C2, CAL_TAB: 0x7FB2FF}

    def _dim(self, rgb, f=0.62):
        r, g, b = (rgb >> 16) & 0xFF, (rgb >> 8) & 0xFF, rgb & 0xFF
        return (int(r * f) << 16) | (int(g * f) << 8) | int(b * f)

    def _paint(self):
        acc = pep.accent_rgb()
        for idx, key, nm in ((0, "tabPic", "Picture"), (1, "tabEnh", "Enhance"),
                             (2, "tabDsp", "Display"), (3, "tabPray", "Prayer"),
                             (CAL_TAB, "tabCal", "Calendar")):
            try:
                self[key].setText(T(nm))
            except Exception:
                pass
            col = self._TAB_COL[idx]
            self._fg(key, col if self._tab == idx else self._dim(col))
        try:
            self["title"].setText(T("WG Island"))
        except Exception:
            pass
        # accent bar is only meaningful on the non-calendar tabs
        try:
            self["accent"].show() if self._tab != CAL_TAB else self["accent"].hide()
        except Exception:
            pass

        if self._tab == CAL_TAB:
            try:
                self["hint"].setText(u"◀▶ %s   ·   ▲▼ %s   ·   OK %s   ·   1–5 %s   ·   EXIT %s" % (
                T("month"), T("year"), T("today"), T("tabs"), T("close")))
            except Exception:
                pass
            for n in self._row_widgets():
                try:
                    self[n].hide()
                except Exception:
                    pass
            self._paint_calendar()
            return
        try:
            self["hint"].setText(u"▲▼ %s   ·   ◀▶ %s   ·   1–5 %s   ·   OK %s   ·   EXIT %s" % (
                T("move"), T("adjust"), T("tabs"), T("choose"), T("close")))
        except Exception:
            pass
        for n in self._cal_widgets():
            try:
                self[n].hide()
            except Exception:
                pass

        n = len(self._rows)
        if self._sel < self._base:
            self._base = self._sel
        elif self._sel >= self._base + ROWS:
            self._base = self._sel - ROWS + 1
        self._base = max(0, min(self._base, max(0, n - ROWS)))

        for i in range(ROWS):
            gi = self._base + i
            name, val, lch, rch = self["name%d" % i], self["val%d" % i], self["lch%d" % i], self["rch%d" % i]
            if gi >= n:
                for w in (name, val, lch, rch):
                    w.hide()
                self._box("sel%d" % i, _SEL_OFF_RGB, False)
                self._box("pill%d" % i, _SURF2_RGB, False)
                continue
            row = self._rows[gi]
            focused = gi == self._sel
            self._box("sel%d" % i, _SEL_RGB if focused else _SEL_OFF_RGB, True)
            name.setText(T(row["label"]))
            self._fg("name%d" % i, _INK_RGB if focused else _MU_RGB)
            name.show()
            has_pill = row["type"] in ("slider", "preset", "size", "opacity", "notch",
                                       "clockfmt", "clockcol", "hijriadj", "accent",
                                       "pvol", "pzap", "prec", "cyclewidgets", "grabmode",
                                       "location", "method", "asr", "imsak", "alert",
                                       "alertsnd", "duck", "ramadan", "notchpos",
                                       "notchsize", "lang", "overheat", "padj",
                                       "qibla", "adhanmode", "adhanquiet")
            val.setText(self._row_value(row) if has_pill else "")
            self._box("pill%d" % i, _PILLSEL_RGB if focused else _SURF2_RGB, has_pill)
            if has_pill and focused:
                self._fg("lch%d" % i, acc)
                self._fg("rch%d" % i, acc)
            for w, on in ((val, has_pill), (lch, has_pill and focused), (rch, has_pill and focused)):
                w.show() if on else w.hide()

    # ── calendar ──────────────────────────────────────────────────────────────
    def _paint_calendar(self):
        import calendar
        import time
        from . import island_prayer as ip
        y, mo = self._cal_y, self._cal_m
        hmy = ip.hijri_month_year_ar(y, mo, 15)
        title = u"‹   %s %d   ›" % (_MONTHS[mo - 1], y)
        if hmy:
            title += u"      ·      %s" % hmy
        self["calTitle"].setText(title)
        self["calTitle"].show()
        for c in range(7):
            self["calWd%d" % c].setText(_WDAYS[c])
            self["calWd%d" % c].show()
        first_wd, ndays = calendar.monthrange(y, mo)   # Mon=0
        start = (first_wd + 1) % 7                      # Sunday-start column
        today = time.localtime()
        is_cur = (y == today.tm_year and mo == today.tm_mon)
        try:
            self["calToday"].instance.hide()
        except Exception:
            pass
        occ_list = []
        for i in range(42):
            day = i - start + 1
            cell = self["calCell%d" % i]
            hij = self["calHij%d" % i]
            dot = self["calDot%d" % i]
            if 1 <= day <= ndays:
                cell.setText(str(day))
                wk = i % 7
                today_cell = is_cur and day == today.tm_mday
                if today_cell:
                    self._fg("calCell%d" % i, 0x0C1017)         # dark on accent
                    self._place_today(i)
                else:
                    self._fg("calCell%d" % i, 0xFF8FB3 if wk in (0, 6) else _INK_RGB)
                cell.show()
                hij.setText(ip.hijri_day_ar(y, mo, day))
                self._fg("calHij%d" % i, 0x0C1017 if today_cell else 0x6E7E8E)
                hij.show()
                occ = ip.occasion_for(y, mo, day)
                if occ:
                    dot.setText(u"●")
                    dot.show()
                    occ_list.append((day, occ))
                else:
                    dot.setText("")
                    dot.hide()
            else:
                for w in (cell, hij, dot):
                    w.setText("")
                    w.hide()
        legend = "   ·   ".join(u"● %d %s" % (d, nm) for d, nm in occ_list)
        self["calOcc"].setText(legend)
        self["calOcc"].show()

    def _place_today(self, i):
        try:
            cell = self["calCell%d" % i].instance
            if cell is None:
                return
            pos, size = cell.position(), cell.size()
            s = min(size.width(), size.height()) - sc(14)
            cx = pos.x() + (size.width() - s) // 2
            cy = pos.y() + (size.height() - s) // 2
            ht = self["calToday"].instance
            try:
                ht.setBackgroundColor(gRGB(pep.accent_rgb()))
            except Exception:
                pass
            ht.move(ePoint(cx, cy))
            ht.resize(eSize(s, s))
            ht.show()
        except Exception:
            pass

    def _cal_shift(self, dm=0, dy=0):
        m = self._cal_m - 1 + dm
        self._cal_y += dy + m // 12
        self._cal_m = m % 12 + 1
        self._paint_calendar()

    def _cal_today(self):
        import time
        n = time.localtime()
        self._cal_y, self._cal_m = n.tm_year, n.tm_mon
        self._paint_calendar()

    # ── navigation / actions ─────────────────────────────────────────────────
    def _up(self):
        if not self._open:
            return
        self._kick_idle()
        if self._tab == CAL_TAB:
            self._cal_shift(dy=1)
            return
        if self._rows:
            self._sel = (self._sel - 1) % len(self._rows)
            self._paint()

    def _down(self):
        if not self._open:
            return
        self._kick_idle()
        if self._tab == CAL_TAB:
            self._cal_shift(dy=-1)
            return
        if self._rows:
            self._sel = (self._sel + 1) % len(self._rows)
            self._paint()

    def _left(self):
        self._adjust(-1)

    def _right(self):
        self._adjust(+1)

    def _adjust(self, d):
        if not self._open:
            return
        self._kick_idle()
        if self._tab == CAL_TAB:
            self._cal_shift(dm=d)
            return
        if not self._rows:
            return
        row = self._rows[self._sel]
        rt = row["type"]
        if rt == "slider":
            v = pep.read_pct(row["proc"])
            if v is None:
                return
            pep.write_pct(row["proc"], max(0, min(100, v + d * 2)))
            self._paint()
        elif rt == "preset":
            self._cycle_preset(d)
        elif rt == "size":
            self._cycle_size(d)
        elif rt == "opacity":
            pep.set_opacity(pep.get_opacity() + d * 4)
            self._apply_opacity()
            self._notch_refresh()
            self._paint()
        elif rt == "notch":
            pep.cycle_notch_mode(d)
            self._notch_refresh()
            self._paint()
        elif rt == "clockfmt":
            pep.cycle_clock_format(d)
            self._notch_refresh()
            self._paint()
        elif rt == "clockcol":
            pep.cycle_clock_color(d)
            self._notch_refresh()
            self._paint()
        elif rt == "hijriadj":
            pep.cycle_hijri_adj(d)
            self._notch_refresh()
            self._paint()
        elif rt == "accent":
            pep.cycle_accent_color(d)
            self._notch_refresh()
            self._paint()
        elif rt in ("pvol", "pzap", "prec"):
            key = {"pvol": "popup_volume", "pzap": "popup_zap", "prec": "popup_rec"}[rt]
            pep.toggle_bool(key)
            self._paint()
        elif rt == "grabmode":
            pep.cycle_grab_mode(d)
            self._paint()
        elif rt == "method":
            pep.cycle_method(d)
            self._notch_refresh()
            self._paint()
        elif rt == "asr":
            pep.toggle_asr()
            self._notch_refresh()
            self._paint()
        elif rt == "imsak":
            pep.cycle_imsak(d)
            self._notch_refresh()
            self._paint()
        elif rt == "alert":
            pep.toggle_alert()
            self._paint()
        elif rt == "alertsnd":
            pep.toggle_alert_sound()
            self._paint()
        elif rt == "adhanmode":
            pep.cycle_adhan_mode(d)
            self._paint()
        elif rt == "adhanquiet":
            pep.cycle_adhan_quiet(d)
            self._paint()
        elif rt == "duck":
            pep.cycle_duck(d)
            self._paint()
        elif rt == "ramadan":
            pep.toggle_ramadan_auto()
            self._notch_refresh()
            self._paint()
        elif rt == "notchpos":
            pep.cycle_notch_pos(d)
            self._notch_rebuild()
            self._paint()
        elif rt == "notchsize":
            pep.cycle_notch_size(d)
            self._notch_rebuild()
            self._paint()
        elif rt == "lang":
            pep.cycle_lang(d)
            self._notch_refresh()
            self._paint()
        elif rt == "overheat":
            # one dial: Off, then each threshold
            states = [None] + list(pep.HEAT_LEVELS)
            cur = pep.heat_threshold() if pep.overheat_on() else None
            i = (states.index(cur) + d) % len(states)
            nxt = states[i]
            if nxt is None:
                if pep.overheat_on():
                    pep.toggle_overheat()
            else:
                if not pep.overheat_on():
                    pep.toggle_overheat()
                st = pep.load_state()
                st["heat_thr"] = nxt
                pep.save_state(st)
            self._paint()

    def _notch_refresh(self):
        try:
            r = getattr(self.session, "wg_island_rest", None)
            if r:
                r.refresh()
        except Exception:
            pass

    def _notch_rebuild(self):
        try:
            r = getattr(self.session, "wg_island_rest", None)
            if r and hasattr(r, "rebuild"):
                r.rebuild()
        except Exception:
            pass

    def _cycle_preset(self, d):
        names = list(pep.all_presets().keys())
        if not names:
            return
        cur = pep.match_preset()
        idx = names.index(cur) if cur in names else -1
        idx = (idx + d) % len(names)
        pep.apply_snapshot(pep.all_presets()[names[idx]])
        self._paint()

    def _cycle_size(self, d):
        ch = pep.policy_choices()
        if not ch:
            return
        cur = pep.get_policy()
        idx = ch.index(cur) if cur in ch else 0
        pep.set_policy(ch[(idx + d) % len(ch)])
        self._paint()

    def _ok(self):
        if not self._open:
            return
        self._kick_idle()
        if self._tab == CAL_TAB:
            self._cal_today()
            return
        if not self._rows:
            return
        row = self._rows[self._sel]
        rt = row["type"]
        if rt == "reset":
            self._reset_all()
        elif rt == "preset":
            self._preset_menu()
        elif rt == "cyclewidgets":
            self._cycle_menu()
        elif rt == "location":
            self._location_menu()
        elif rt == "method":
            self._method_menu()
        elif rt == "padj":
            self._padj_menu()
        elif rt == "grab":
            self._do_grab()
        elif rt == "qibla":
            self._open_qibla()
        elif rt == "adhanaudio":
            self._open_adhan()
        elif rt == "update":
            self._open_update()

    def _open_qibla(self):
        try:
            self._kick_idle()
            self.session.open(WGIslandQibla)
        except Exception:
            pass

    def _open_adhan(self):
        try:
            self._kick_idle()
            self.session.open(WGIslandAdhan)
        except Exception:
            pass

    def _open_update(self):
        try:
            self._kick_idle()
            self.session.open(WGIslandUpdate)
        except Exception:
            pass

    # ── per-prayer fine-tune (±minutes) ──────────────────────────────────────
    def _padj_menu(self):
        items = []
        for name, key in pep.PRAYER_KEYS:
            items.append((u"%s   (%s min)" % (name, pep.padj_name(key)), "p:" + key))
        items.append((u"— Done —", "done"))
        self.session.openWithCallback(self._padj_cb, ChoiceBox,
                                      title="Nudge a prayer (minutes)", list=items)

    def _padj_cb(self, choice):
        self._kick_idle()
        if not choice or choice[1] == "done":
            self._notch_refresh()
            self._paint()
            return
        key = choice[1][2:]
        opts = [(u"%+d min" % v if v else u"0 (default)", v) for v in range(-10, 11)]
        self._padj_key = key
        self.session.openWithCallback(
            self._padj_set, ChoiceBox,
            title="Adjust %s" % key.capitalize(), list=opts)

    def _padj_set(self, choice):
        self._kick_idle()
        if choice is not None:
            pep.set_padj(getattr(self, "_padj_key", ""), choice[1])
            self._notch_refresh()
        self._padj_menu()        # back to the list to tune another

    # ── location + method pickers ─────────────────────────────────────────────
    def _location_menu(self):
        from . import island_geo as geo
        loc = pep.get_location()
        items = [(u"\U0001F4CD  Auto-detect by internet", "auto"),
                 (u"✎  Enter exact coordinates  (now: %.4f, %.4f)" % (loc["lat"], loc["lon"]), "coords")]
        for i, (city, country, _la, _lo) in enumerate(geo.CITIES):
            items.append((u"%s, %s" % (city, country), "c:%d" % i))
        self.session.openWithCallback(self._location_cb, ChoiceBox,
                                      title="Set location", list=items)

    def _location_cb(self, choice):
        self._kick_idle()
        if not choice:
            return
        act = choice[1]
        if act == "auto":
            self._geo_detect()
            return
        if act == "coords":
            self._coords_entry()
            return
        if act.startswith("c:"):
            from . import island_geo as geo
            city, country, la, lo = geo.CITIES[int(act[2:])]
            pep.set_location(city, country, la, lo)
            pep.mark_auto(False)
            self._notch_refresh()
            self._paint()

    def _geo_detect(self):
        from Screens.MessageBox import MessageBox
        self._geo_done = False
        self._geo_res = None

        def cb(res):
            self._geo_res = res
            self._geo_done = True

        try:
            from . import island_geo as geo
            geo.detect(cb)
        except Exception:
            self._geo_done = True
        self._geo_poll = eTimer()
        self._geo_poll.callback.append(self._geo_check)
        self._geo_poll.start(300, False)

    def _geo_check(self):
        if not getattr(self, "_geo_done", False):
            return
        try:
            self._geo_poll.stop()
        except Exception:
            pass
        from Screens.MessageBox import MessageBox
        res = getattr(self, "_geo_res", None)
        if res:
            pep.set_location(res.get("city"), res.get("country"), res["lat"], res["lon"])
            pep.mark_auto(True)
            self._notch_refresh()
            self._paint()
            msg = u"Location set to:\n\n%s" % pep.location_full()
            typ = MessageBox.TYPE_INFO
        else:
            msg = (u"Couldn't detect the location over the internet.\n\n"
                   u"Pick your city from the list instead.")
            typ = MessageBox.TYPE_WARNING
        try:
            self.session.openWithCallback(lambda *a: self._kick_idle(), MessageBox,
                                          msg, typ, timeout=6)
        except Exception:
            pass

    def _coords_entry(self):
        """Two-step exact latitude / longitude entry for Ramadan-grade accuracy."""
        from Screens.VirtualKeyBoard import VirtualKeyBoard
        loc = pep.get_location()
        self.session.openWithCallback(
            self._lat_cb, VirtualKeyBoard,
            title="Latitude  (e.g. 30.0711) -- minus for South",
            text="%.4f" % loc["lat"])

    def _lat_cb(self, val):
        if not val:
            return
        try:
            lat = float(str(val).strip())
        except Exception:
            self._bad_coords()
            return
        if not (-90.0 <= lat <= 90.0):
            self._bad_coords()
            return
        self._tmp_lat = lat
        from Screens.VirtualKeyBoard import VirtualKeyBoard
        loc = pep.get_location()
        self.session.openWithCallback(
            self._lon_cb, VirtualKeyBoard,
            title="Longitude  (e.g. 31.2089) -- minus for West",
            text="%.4f" % loc["lon"])

    def _lon_cb(self, val):
        if not val:
            return
        try:
            lon = float(str(val).strip())
        except Exception:
            self._bad_coords()
            return
        lat = getattr(self, "_tmp_lat", None)
        if lat is None or not (-180.0 <= lon <= 180.0):
            self._bad_coords()
            return
        pep.set_location("My location", "", lat, lon)
        pep.mark_auto(False)
        self._notch_refresh()
        self._paint()
        try:
            from Screens.MessageBox import MessageBox
            self.session.openWithCallback(
                lambda *a: self._kick_idle(), MessageBox,
                u"Location set to your exact point:\n\n%.4f, %.4f" % (lat, lon),
                MessageBox.TYPE_INFO, timeout=5)
        except Exception:
            pass

    def _bad_coords(self):
        self._kick_idle()
        try:
            from Screens.MessageBox import MessageBox
            self.session.open(MessageBox,
                              u"That didn't look like a valid number.\n\nUse decimal "
                              u"degrees, e.g. 30.0711 and 31.2089.",
                              MessageBox.TYPE_WARNING, timeout=6)
        except Exception:
            pass

    def _method_menu(self):
        cur = pep.method_idx()
        items = []
        for i, m in enumerate(pep.methods_list()):
            mark = "• " if i == cur else "   "
            items.append((u"%s%s" % (mark, m[0]), i))
        self.session.openWithCallback(self._method_cb, ChoiceBox,
                                      title="Prayer calculation method", list=items)

    def _method_cb(self, choice):
        self._kick_idle()
        if not choice:
            return
        st = pep.load_state()
        st["method"] = int(choice[1])
        pep.save_state(st)
        pep.sync_prayer_config()
        self._notch_refresh()
        self._paint()

    def _cycle_menu(self):
        items = []
        for name, key in pep.NOTCH_MODES:
            mark = "[x]" if pep.cycle_enabled(key) else "[  ]"
            items.append((u"%s  %s" % (mark, name), "t:" + key))
        items.append((u"— Done —", "done"))
        self.session.openWithCallback(self._cycle_menu_cb, ChoiceBox,
                                      title="Show on the cycle button", list=items)

    def _cycle_menu_cb(self, choice):
        self._kick_idle()
        if not choice or choice[1] == "done":
            self._notch_refresh()
            self._paint()
            return
        act = choice[1]
        if act.startswith("t:"):
            pep.toggle_cycle(act[2:])
            self._notch_refresh()
            self._paint()
            self._cycle_menu()          # reopen so several can be toggled in a row

    def _do_grab(self):
        # Run the capture on a background thread so a slow/hanging 'grab' can
        # never freeze the Enigma2 GUI; poll for the result on the main thread.
        import threading
        self._grab_done = False
        self._grab_paths = []
        mode = pep.grab_mode()

        def work():
            try:
                from . import island_box as box
                self._grab_paths = box.grab_screen(mode) or []
            except Exception:
                self._grab_paths = []
            self._grab_done = True

        try:
            t = threading.Thread(target=work)
            t.daemon = True
            t.start()
        except Exception:
            self._grab_done = True
        self._grab_poll = eTimer()
        self._grab_poll.callback.append(self._grab_check)
        self._grab_poll.start(300, False)

    def _grab_check(self):
        if not getattr(self, "_grab_done", False):
            return
        try:
            self._grab_poll.stop()
        except Exception:
            pass
        from Screens.MessageBox import MessageBox
        paths = getattr(self, "_grab_paths", []) or []
        if paths:
            msg = u"Saved %d screenshot%s:\n\n%s" % (
                len(paths), "" if len(paths) == 1 else "s", "\n".join(paths))
            typ = MessageBox.TYPE_INFO
        else:
            msg, typ = (u"Could not grab the screen.\n\nThis box's image may not "
                        u"include the 'grab' tool.", MessageBox.TYPE_WARNING)
        try:
            self.session.openWithCallback(lambda *a: self._kick_idle(), MessageBox,
                                          msg, typ, timeout=6)
        except Exception:
            pass

    def _reset_all(self):
        for key, lbl, proc, kind in (pep.available(pep.PICTURE) + pep.available(pep.ENHANCE)):
            pep.write_pct(proc, pep.neutral_pct(kind), commit=False)
        pep.apply_pep()
        self._paint()

    def _preset_menu(self):
        items = [(u"Save current picture as a preset", "save")]
        for name in (pep.load_state().get("presets") or {}):
            items.append((u"Delete preset: %s" % name, "del:" + name))
        self.session.openWithCallback(self._preset_menu_cb, ChoiceBox,
                                      title="Presets", list=items)

    def _preset_menu_cb(self, choice):
        self._kick_idle()
        if not choice:
            return
        act = choice[1]
        if act == "save":
            existing = pep.load_state().get("presets") or {}
            name = "My preset %d" % (len(existing) + 1)
            pep.save_preset(name, pep.snapshot())
            self._paint()
        elif act.startswith("del:"):
            pep.delete_preset(act[4:])
            self._paint()

    def _close(self):
        if self._closing:
            return
        self._hide_content()
        self._morph(opening=False)


# ── the resting notch (Nusa): a non-interactive clock pill over live TV ───────
class WGIslandRest(Screen):
    """A small top-centre notch showing date + time. It is only ever shown
    (never exec'd), so it renders over live TV without taking remote input.
    The plugin's session-start manager shows it at the live-TV level and hides
    it whenever a menu or the island card is on top."""

    _W, _H = 400, 48
    _BW, _BH = 800, 164           # prayer-board card size (compact)
    _BX = (1920 - _BW) // 2
    _SX = _BX + 18                # prayer strip left
    _COLW = (_BW - 36) // 6
    _ICONS = ["ic_fjr.png", "ic_shk.png", "ic_dhr.png", "ic_asr.png", "ic_mgb.png", "ic_ish.png"]

    def __init__(self, session):
        Screen.__init__(self, session)
        self.skinName = ["WGIslandRest"]
        # notch size (zoom) + position are read once; the manager rebuilds this
        # dialog when either changes.
        self._z = pep.notch_zoom()
        self._pos = pep.notch_pos()

        def Z(v):
            return int(round(v * self._z))
        # zoomed design metrics (centering stays correct because x is derived
        # from these zoomed widths within the fixed 1920 space)
        self._W, self._H = Z(400), Z(48)
        self._BW, self._BH = Z(800), Z(164)
        self._BX = (1920 - self._BW) // 2
        self._SX = self._BX + Z(18)
        self._COLW = (self._BW - Z(36)) // 6
        w, h = self._W, self._H
        x = (1920 - w) // 2
        bx, cw = self._BX, self._COLW
        inner = self._BW - Z(48)
        cd_x = bx + Z(30)
        cd_w = int(inner * 0.46)
        div_x = bx + Z(24) + int(inner * 0.50)
        date_x = div_x + Z(18)
        date_w = (bx + self._BW - Z(28)) - date_x
        q_x = cd_x + Z(156)                     # compass block, right of the countdown
        board = [
            '<widget name="pcLbl" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#C7CDD6" transparent="1" zPosition="2" />' % (sc(cd_x), sc(Z(12)), sc(Z(150)), sc(Z(24)), sc(Z(18))),
            '<widget name="pcBig" position="%d,%d" size="%d,%d" font="Bold;%d" foregroundColor="%s" transparent="1" zPosition="2" />' % (sc(cd_x), sc(Z(34)), sc(Z(150)), sc(Z(42)), sc(Z(30)), _INK),
            # Qibla as a small compass dial + degree, beside the countdown
            '<widget name="pcQdial" position="%d,%d" size="%d,%d" scale="1" alphatest="blend" zPosition="2" />' % (sc(q_x), sc(Z(6)), sc(Z(64)), sc(Z(64))),
            '<widget name="pcQdeg" position="%d,%d" size="%d,%d" font="Bold;%d" foregroundColor="#7FB2FF" transparent="1" valign="center" zPosition="2" />' % (sc(q_x + Z(72)), sc(Z(14)), sc(Z(150)), sc(Z(48)), sc(Z(21))),
            '<widget name="pcDiv" position="%d,%d" size="%d,%d" backgroundColor="#2A3340" transparent="0" zPosition="1" />' % (sc(div_x), sc(Z(12)), sc(Z(2)), sc(Z(60))),
            '<widget name="pcHijri" position="%d,%d" size="%d,%d" font="Bold;%d" foregroundColor="#FFC466" transparent="1" zPosition="2" />' % (sc(date_x), sc(Z(14)), sc(date_w), sc(Z(32)), sc(Z(22))),
            '<widget name="pcGreg" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="%s" transparent="1" zPosition="2" />' % (sc(date_x), sc(Z(46)), sc(date_w), sc(Z(30)), sc(Z(20)), _INK),
            '<widget name="pcAccent" position="%d,%d" size="%d,%d" pixmap="%s" scale="1" alphatest="blend" zPosition="2" />' % (sc(bx + Z(24)), sc(Z(82)), sc(self._BW - Z(48)), sc(Z(3)), _ACCENT_PNG),
        ]
        for i in range(6):
            colx = self._SX + i * cw
            board.append('<widget name="pcIcon%d" position="%d,%d" size="%d,%d" pixmap="%s" scale="1" alphatest="blend" zPosition="2" />' % (i, sc(colx + (cw - Z(26)) // 2), sc(Z(88)), sc(Z(26)), sc(Z(26)), os.path.join(_HERE, self._ICONS[i])))
            board.append('<widget name="pcName%d" position="%d,%d" size="%d,%d" font="Regular;%d" transparent="1" halign="center" zPosition="2" />' % (i, sc(colx), sc(Z(116)), sc(cw), sc(Z(18)), sc(Z(15))))
            board.append('<widget name="pcTime%d" position="%d,%d" size="%d,%d" font="Bold;%d" transparent="1" halign="center" zPosition="2" />' % (i, sc(colx), sc(Z(134)), sc(cw), sc(Z(20)), sc(Z(17))))
        self.skin = "".join([
            '<screen name="WGIslandRest" position="0,0" size="%d,%d" flags="wfNoBorder" backgroundColor="transparent">' % (sc(1920), sc(self._BH + 80)),
            '<widget name="rpanel" position="%d,%d" size="%d,%d" backgroundColor="%s" transparent="0" cornerRadius="%d" zPosition="0" />'
            % (sc(x), sc(-_TUCK), sc(w), sc(h + _TUCK), _CARD_BG, sc(Z(24))),
            '<widget name="rtime" position="%d,%d" size="%d,%d" font="Bold;%d" foregroundColor="%s" transparent="1" halign="center" valign="center" zPosition="2" />'
            % (sc(x), sc(2), sc(w), sc(h - Z(10)), sc(Z(23)), _INK),
            '<widget name="raccent" position="%d,%d" size="%d,%d" pixmap="%s" scale="1" alphatest="blend" zPosition="2" />'
            % (sc(x + (w - Z(128)) // 2), sc(h - Z(8)), sc(Z(128)), sc(Z(5)), _ACCENT_PNG),
        ] + [
            '<widget name="pseg%d" position="0,%d" size="%d,%d" font="Bold;%d" transparent="1" halign="left" valign="center" zPosition="2" />'
            % (i, sc(2), sc(Z(260)), sc(h - Z(10)), sc(Z(23))) for i in range(6)
        ] + [
            # shared widgets for the info / bar / transient renderers
            '<widget name="infoTop" position="0,0" size="%d,%d" font="Bold;%d" foregroundColor="%s" transparent="1" halign="left" valign="center" zPosition="2" />' % (sc(Z(620)), sc(Z(38)), sc(Z(26)), _INK),
            '<widget name="infoSub" position="0,0" size="%d,%d" font="Regular;%d" foregroundColor="#9AA6B4" transparent="1" halign="left" valign="center" zPosition="2" />' % (sc(Z(620)), sc(Z(30)), sc(Z(20))),
            '<widget name="barTrack" position="0,0" size="%d,%d" backgroundColor="#2A3340" transparent="0" cornerRadius="%d" zPosition="1" />' % (sc(Z(10)), sc(Z(8)), sc(Z(4))),
            '<widget name="barFill" position="0,0" size="%d,%d" backgroundColor="%s" transparent="0" cornerRadius="%d" zPosition="2" />' % (sc(Z(10)), sc(Z(8)), _ACCENT, sc(Z(4))),
            '<widget name="recDot" position="0,0" size="%d,%d" font="Bold;%d" foregroundColor="#FF5A5A" transparent="1" halign="center" valign="center" zPosition="3" />' % (sc(Z(24)), sc(Z(24)), sc(Z(20))),
            # scrolling ticker (a wide label moved left each frame)
            '<widget name="tickr" position="0,0" size="%d,%d" font="Bold;%d" foregroundColor="%s" transparent="1" halign="left" valign="center" zPosition="2" />' % (sc(Z(6000)), sc(Z(40)), sc(Z(24)), _INK),
        ] + board + ['</screen>'])
        self["rpanel"] = Label("")
        self["rtime"] = Label("")
        self["raccent"] = Pixmap()
        for i in range(6):
            self["pseg%d" % i] = Label("")
        for n in ("infoTop", "infoSub", "barTrack", "barFill", "recDot", "tickr"):
            self[n] = Label("")
        # scrolling-ticker state
        self._tick_timer = eTimer()
        self._tick_timer.callback.append(self._tick_scroll)
        self._ticker_on = False
        self._tick_text = ""
        self._tick_x = 0
        self._tick_period = 1
        self._tick_tw = 0
        self._tick_y = 0
        self._px, self._pw = (1920 - self._W) // 2, self._W
        self._recording = False
        self._flash_until = 0
        self._flash_cb = None
        for n in ("pcLbl", "pcBig", "pcDiv", "pcHijri", "pcGreg", "pcQdeg"):
            self[n] = Label("")
        self["pcAccent"] = Pixmap()
        self["pcQdial"] = Pixmap()
        for i in range(6):
            self["pcIcon%d" % i] = Pixmap()
            self["pcName%d" % i] = Label("")
            self["pcTime%d" % i] = Label("")
        self.update_time()

    def _board_widgets(self):
        return (["pcLbl", "pcBig", "pcDiv", "pcHijri", "pcGreg", "pcQdeg", "pcQdial", "pcAccent"]
                + ["pcIcon%d" % i for i in range(6)]
                + ["pcName%d" % i for i in range(6)] + ["pcTime%d" % i for i in range(6)])

    # ── shared geometry / housekeeping ────────────────────────────────────────
    def _dyn_widgets(self):
        """Every content widget that a render path might leave behind."""
        return (["rtime", "raccent", "infoTop", "infoSub", "barTrack", "barFill", "tickr"]
                + ["pseg%d" % i for i in range(6)] + self._board_widgets())

    def _panel_bg(self):
        try:
            self["rpanel"].instance.setBackgroundColor(gRGB(pep.opacity_argb()))
        except Exception:
            pass

    def _Z(self, v):
        return int(round(v * getattr(self, "_z", 1.0)))

    def _anchor(self, w):
        p = getattr(self, "_pos", "center")
        if p == "left":
            return 40
        if p == "right":
            return max(40, 1920 - w - 40)
        return (1920 - w) // 2

    def _set_panel(self, x, w, h):
        self._px, self._pw = int(x), int(w)
        self._place("rpanel", x, -_TUCK, w, h + _TUCK)

    def _place_recdot(self):
        if getattr(self, "_recording", False):
            self["recDot"].setText(u"●")
            self._place("recDot", self._px + self._pw - 34, 8, 24, 24)
            try:
                self["recDot"].show()
            except Exception:
                pass
        else:
            try:
                self["recDot"].hide()
            except Exception:
                pass

    def _finish(self):
        self._panel_bg()
        self._place_recdot()

    def set_recording(self, on):
        self._recording = bool(on)

    # ── generic info renderers (used by several modes and the transients) ─────
    def _render_lines(self, top, sub=None, top_rgb=None, sub_rgb=0x9AA6B4):
        self._hide_group(self._dyn_widgets())
        Z = self._Z
        tl, sl = len(top or ""), len(sub or "")
        w = max(Z(360), min(Z(1200), Z(int(max(tl * 15, sl * 12))) + Z(120)))
        x = self._anchor(w)
        two = bool(sub)
        h = Z(92) if two else Z(60)
        self._set_panel(x, w, h)
        self["infoTop"].setText(top or "")
        self._fg("infoTop", top_rgb if top_rgb is not None else _INK_RGB)
        self._place("infoTop", x + Z(34), Z(14) if two else Z(10), w - Z(68), Z(36))
        try:
            self["infoTop"].show()
        except Exception:
            pass
        if two:
            self["infoSub"].setText(sub)
            self._fg("infoSub", sub_rgb)
            self._place("infoSub", x + Z(34), Z(52), w - Z(68), Z(28))
            try:
                self["infoSub"].show()
            except Exception:
                pass
        self._place("raccent", x + (w - Z(128)) // 2, h - Z(6), Z(128), Z(4))
        try:
            self["raccent"].show()
        except Exception:
            pass
        self._finish()

    def _render_bar(self, top, val, pct, sub=None, accent_rgb=None):
        self._hide_group(self._dyn_widgets())
        Z = self._Z
        acc = accent_rgb if accent_rgb is not None else pep.accent_rgb()
        head = ("%s   %s" % (top, val)) if val else top
        two = bool(sub)
        w = max(Z(460), min(Z(1100), Z(int(max(len(head) * 14, len(sub or "") * 12))) + Z(150)))
        x = self._anchor(w)
        h = Z(104) if two else Z(80)
        self._set_panel(x, w, h)
        self["infoTop"].setText(head)
        self._fg("infoTop", acc)
        self._place("infoTop", x + Z(34), Z(12), w - Z(68), Z(34))
        try:
            self["infoTop"].show()
        except Exception:
            pass
        barw = w - Z(68)
        self._place("barTrack", x + Z(34), Z(54), barw, Z(8))
        fill = max(0, min(barw, int(round(barw * max(0, min(100, pct)) / 100.0))))
        self._place("barFill", x + Z(34), Z(54), max(2, fill), Z(8))
        try:
            self["barFill"].instance.setBackgroundColor(gRGB(acc))
            self["barTrack"].show()
            self["barFill"].show()
        except Exception:
            pass
        if two:
            self["infoSub"].setText(sub)
            self._fg("infoSub", 0x9AA6B4)
            self._place("infoSub", x + Z(34), Z(72), w - Z(68), Z(26))
            try:
                self["infoSub"].show()
            except Exception:
                pass
        self._finish()

    # ── transient pop-ups (driven by the session-start poller) ────────────────
    def _flash(self, seconds, cb):
        import time
        self._flash_until = time.time() + seconds
        self._flash_cb = cb
        try:
            cb()
        except Exception:
            pass

    def flash_volume(self, vol, mute):
        if not pep.popup_volume():
            return
        acc = 0xFF6B6B if mute else pep.accent_rgb()
        val = "Muted" if mute else "%d" % vol
        self._flash(2.2, lambda: self._render_bar("Volume", val, 0 if mute else vol, None, acc))

    def flash_zap(self, channel, now_name):
        if not pep.popup_zap():
            return
        sub = (u"Now: %s" % now_name) if now_name else None
        self._flash(3.0, lambda: self._render_lines(channel or u"—", sub, pep.accent_rgb()))

    def flash_rec(self, started, name):
        if not pep.popup_rec():
            return
        top = u"● Recording started" if started else u"● Recording finished"
        self._flash(3.5, lambda: self._render_lines(top, name or None, 0xFF5A5A))

    def flash_message(self, text, sub=None, color=None):
        """Explicit toast (e.g. 'screenshot saved'); ignores the pop-up toggles."""
        col = color if color is not None else pep.accent_rgb()
        self._flash(3.0, lambda: self._render_lines(text, sub or None, col))

    def update_time(self):
        import time
        # an active transient pop-up (volume / zap / recording) wins
        if self._flash_until and time.time() < self._flash_until and self._flash_cb:
            try:
                self._flash_cb()
            except Exception:
                pass
            return
        self._flash_until = 0
        self._flash_cb = None
        try:
            from . import island_prayer as ip
            mode = pep.notch_mode()
            h24 = pep.clock_24h()
            t = time.localtime()
            clk = ip.fmt_hm(t.tm_hour, t.tm_min, h24)
            # during Ramadan, auto-switch the prayer/clock modes to the Ramadan
            # Iftar/Imsak countdown (box modes like weather are left alone)
            if (pep.ramadan_auto() and ip.is_ramadan(t) and mode in
                    ("clock", "datetime", "hijri", "prayer_all", "prayer_cd",
                     "prayer_board", "prayer_bar")):
                mode = "ramadan"
            if mode != "prayer_ticker":
                self._stop_ticker()
            if mode == "ramadan":
                self._render_ramadan(clk)
            elif mode == "prayer_board":
                bd = ip.board_data(t, h24)
                self._render_board(bd) if bd else self._render_single(clk)
            elif mode == "prayer_all":
                segs = ip.all_prayers_segments(t, h24)
                self._render_segments(segs) if segs else self._render_single(clk)
            elif mode == "prayer_bar":
                bd = ip.board_data(t, h24)
                self._render_pbar(bd) if bd else self._render_single(clk)
            elif mode == "prayer_ticker":
                bd = ip.board_data(t, h24)
                self._render_ticker(bd) if bd else self._render_single(clk)
            elif mode == "prayer_cd":
                cd = ip.next_prayer_countdown(t)
                self._render_single(("%s  in  %s" % (cd[0], ip.fmt_countdown(cd[1]))) if cd else clk)
            elif mode == "clock":
                self._render_single(clk)
            elif mode == "hijri":
                h = ip.hijri_string_ar(t)
                self._render_single(("%s   ·   %s" % (clk, h)) if h else clk)
            elif mode == "nownext":
                self._render_nownext(clk)
            elif mode == "signal":
                self._render_signal(clk)
            elif mode == "stats":
                self._render_stats(clk)
            elif mode == "weather":
                self._render_weather(clk)
            elif mode == "qibla":
                self._render_qibla(clk)
            else:  # datetime
                self._render_single("%s %d %s    ·    %s" % (
                    time.strftime("%a", t), t.tm_mday, time.strftime("%b", t), clk))
        except Exception:
            pass

    def _render_ramadan(self, clk):
        from . import island_prayer as ip
        rd = ip.ramadan_data(None, pep.clock_24h())
        if not rd:
            self._render_single(clk)
            return
        top = u"%s   %s" % (T(rd["title"]), rd["big"])
        sub = u"%s   ·   %s" % (rd["sub"], rd["hijri"])
        self._render_lines(top, sub, 0x7CE0A3)

    def _render_qibla(self, clk):
        try:
            b, d8, d16, dist, _city = pep.qibla_info()
        except Exception:
            self._render_single(clk)
            return
        dirtxt = T(d8) if d8 == d16 else u"%s (%s)" % (T(d8), d16)
        top = u"\U0001F54B  %s   %d°  %s" % (T("Qibla"), int(round(b)), dirtxt)
        try:
            dist_s = "{:,}".format(int(round(dist)))
        except Exception:
            dist_s = str(int(round(dist)))
        sub = u"%s km %s" % (dist_s, T("to the Kaaba"))
        self._render_lines(top, sub, 0xFFC466)

    # ── box-telemetry modes ───────────────────────────────────────────────────
    def _render_nownext(self, clk):
        try:
            from . import island_box as box
            nn = box.now_next()
        except Exception:
            nn = None
        if nn and nn.get("now_name"):
            remain = nn.get("remain_min")
            val = ("%d min left" % remain) if remain else ""
            sub = (u"Next: %s" % nn["next_name"]) if nn.get("next_name") else (nn.get("channel") or None)
            self._render_bar(nn["now_name"], val, nn.get("now_pct", 0), sub, pep.accent_rgb())
        elif nn and nn.get("channel"):
            self._render_lines(nn["channel"], u"No programme info", pep.accent_rgb())
        else:
            self._render_single(clk)

    def _render_signal(self, clk):
        try:
            from . import island_box as box
            sg = box.signal()
        except Exception:
            sg = None
        if sg:
            snr = sg["snr"]
            col = 0x7CE0A3 if snr >= 60 else (0xFFC466 if snr >= 35 else 0xFF6B6B)
            bits = ["AGC %d%%" % sg["agc"]]
            if sg.get("snr_db"):
                bits.append("%.1f dB" % sg["snr_db"])
            bits.append("Lock" if sg["lock"] else "No lock")
            self._render_bar("Signal", "%d%%" % snr, snr, "   ·   ".join(bits), col)
        else:
            self._render_lines("Signal", u"no tuner info", pep.accent_rgb())

    def _render_stats(self, clk):
        try:
            from . import island_box as box
        except Exception:
            box = None
        temp = box.cpu_temp() if box else None
        m = box.mem() if box else None
        la = box.loadavg() if box else None
        up = box.uptime() if box else None
        p1 = []
        if temp is not None:
            p1.append(u"CPU %d°C" % int(round(temp)))
        if m:
            p1.append("RAM %d%%" % m["pct"])
        p2 = []
        if la is not None:
            p2.append("Load %.2f" % la)
        if up:
            p2.append("Up %s" % up)
        if p1 or p2:
            self._render_lines(u"   ·   ".join(p1) or "Box stats",
                               u"   ·   ".join(p2) or None, pep.accent_rgb())
        else:
            self._render_single(clk)

    def _render_weather(self, clk):
        try:
            from . import island_weather as wx
            w = wx.current()
        except Exception:
            w = None
        if w:
            top = u"%s   %d°C" % (pep.location_name(), int(round(w["temp"])))
            sub = []
            if w.get("desc"):
                sub.append(w["desc"])
            if w.get("hi") is not None and w.get("lo") is not None:
                sub.append(u"H %d°  L %d°" % (int(round(w["hi"])), int(round(w["lo"]))))
            if w.get("hi2") is not None and w.get("lo2") is not None:
                sub.append(u"%s H %d° L %d°" % (T("Tomorrow"),
                           int(round(w["hi2"])), int(round(w["lo2"]))))
            self._render_lines(top, u"   ·   ".join(sub) or None, pep.accent_rgb())
        else:
            self._render_lines(u"Weather", T("loading"), pep.accent_rgb())

    def _seg_w(self, txt):
        return self._Z(max(60, len(txt or "") * 12 + 12))

    def _place(self, key, x, y, w, h):
        try:
            inst = self[key].instance
            if inst is not None:
                inst.move(ePoint(sc(int(x)), sc(int(y))))
                inst.resize(eSize(sc(int(w)), sc(int(h))))
        except Exception:
            pass

    def _hide_group(self, names):
        for n in names:
            try:
                self[n].hide()
            except Exception:
                pass

    def _render_single(self, txt):
        self._hide_group(["infoTop", "infoSub", "barTrack", "barFill"]
                         + ["pseg%d" % i for i in range(6)] + self._board_widgets())
        self["rtime"].setText(txt)
        try:
            self["rtime"].instance.show()
            self["rtime"].instance.setForegroundColor(gRGB(pep.clock_color_rgb()))
        except Exception:
            pass
        Z = self._Z
        w = max(Z(240), min(Z(1280), Z(len(txt or "") * 13) + Z(90)))
        x = self._anchor(w)
        self._set_panel(x, w, self._H)
        self._place("rtime", x, 2, w, self._H - Z(10))
        self._place("raccent", x + (w - Z(128)) // 2, self._H - Z(8), Z(128), Z(5))
        try:
            self["raccent"].show()
        except Exception:
            pass
        self._finish()

    def _render_board(self, bd):
        self._hide_group(["rtime", "infoTop", "infoSub", "barTrack", "barFill"]
                         + ["pseg%d" % i for i in range(6)] + ["raccent"])
        self._set_panel(self._BX, self._BW, self._BH)
        self["pcLbl"].setText((u"%s %s" % (T("Left until"), bd["cd_name"])) if bd["cd_name"] else T("Next prayer"))
        self["pcBig"].setText(self._cd_compact(bd["cd_text"]))
        self["pcHijri"].setText(bd["hijri"])
        self["pcGreg"].setText(bd["greg"])
        # Qibla as a small compass dial + degree, beside the countdown
        try:
            qb, qd8, _qd16, _qdist, _qcity = pep.qibla_info()
            self["pcQdeg"].setText(u"%d°\n%s" % (int(round(qb)), T(qd8)))
            from enigma import loadPNG
            ang = int(round((qb % 360) / 5.0)) * 5 % 360
            p = os.path.join(_HERE, "qibla_%03d.png" % ang)
            if os.path.exists(p):
                self["pcQdial"].instance.setPixmap(loadPNG(p))
        except Exception:
            self["pcQdeg"].setText("")
        for n in ("pcLbl", "pcBig", "pcDiv", "pcHijri", "pcGreg", "pcQdeg", "pcQdial", "pcAccent"):
            try:
                self[n].show()
            except Exception:
                pass
        kcol = {"next": 0x7CE0A3, "sun": 0xFFC466, "normal": 0x9AA6B4}
        for i, (ab, tm, kind) in enumerate(bd["rows"]):
            col = kcol.get(kind, 0x9AA6B4)
            self["pcName%d" % i].setText(ab)
            self["pcTime%d" % i].setText(tm)
            self._fg("pcName%d" % i, col)
            self._fg("pcTime%d" % i, col)
            for n in ("pcIcon%d" % i, "pcName%d" % i, "pcTime%d" % i):
                try:
                    self[n].show()
                except Exception:
                    pass
        self._finish()

    def _fg(self, key, rgb):
        try:
            inst = self[key].instance
            if inst is not None:
                inst.setForegroundColor(gRGB(rgb))
        except Exception:
            pass

    def _render_segments(self, segs):
        self._hide_group(self._board_widgets() + ["infoTop", "infoSub", "barTrack", "barFill"])
        try:
            self["rtime"].instance.hide()
        except Exception:
            pass
        Z = self._Z
        segs = segs[:6]
        gap = Z(26)
        widths = [self._seg_w(txt) for txt, _ in segs]
        total = sum(widths) + gap * (len(segs) - 1)
        panelw = max(Z(240), min(1860, total + Z(100)))
        px = self._anchor(panelw)
        x = px + (panelw - total) // 2
        self._set_panel(px, panelw, self._H)
        self._place("raccent", px + (panelw - Z(128)) // 2, self._H - Z(8), Z(128), Z(5))
        try:
            self["raccent"].show()
        except Exception:
            pass
        clk = pep.clock_color_rgb()
        acc = pep.accent_rgb()
        for i, (txt, coming) in enumerate(segs):
            self["pseg%d" % i].setText(txt)
            self._place("pseg%d" % i, x, 2, widths[i], self._H - Z(10))
            try:
                self["pseg%d" % i].instance.setForegroundColor(gRGB(acc if coming else clk))
                self["pseg%d" % i].instance.show()
            except Exception:
                pass
            x += widths[i] + gap
        for i in range(len(segs), 6):
            try:
                self["pseg%d" % i].hide()
            except Exception:
                pass
        self._finish()

    @staticmethod
    def _cd_compact(s):
        """'3 hrs, 41 min' -> '3h 41m' so the countdown fits a narrow slot."""
        if not s:
            return s
        r = s
        for a, b in ((" hrs, ", "h "), (" hr, ", "h "), (" hrs", "h"),
                     (" hr", "h"), (" mins", "m"), (" min", "m"), (" sec", "s")):
            r = r.replace(a, b)
        return r

    def _render_pbar(self, bd):
        """The whole prayer board as a full-width bar: countdown + Qibla compass
        + date on the left, the prayer strip spread across the rest, next one
        highlighted. Reuses the board widgets, repositioned across 1920."""
        bd = bd or {}
        Z = self._Z
        # hide every dynamic widget first (incl. the centred board strip), then
        # show only the ones the bar reuses -- otherwise the board's pcName/pcTime
        # strip ghosts underneath the bar
        self._hide_group(self._dyn_widgets())
        try:
            self["rtime"].instance.hide()
        except Exception:
            pass
        barH = Z(62)
        self._set_panel(0, 1920, barH)
        cy = (barH - Z(34)) // 2
        # countdown (name + compact time), far left
        cd = self._cd_compact(bd.get("cd_text", ""))
        nm = bd.get("cd_name", "")
        self["pcBig"].setText((u"⏳ %s  %s" % (nm, cd)) if nm else cd)
        self._fg("pcBig", _INK_RGB)
        self._place("pcBig", Z(28), cy, Z(250), Z(40))
        # Qibla compass + degree
        qok = False
        try:
            qb, qd8, _d16, _dist, _c = pep.qibla_info()
            self["pcQdeg"].setText(u"%d°  %s" % (int(round(qb)), T(qd8)))
            self._fg("pcQdeg", 0x7FB2FF)
            from enigma import loadPNG
            ang = int(round((qb % 360) / 5.0)) * 5 % 360
            p = os.path.join(_HERE, "qibla_%03d.png" % ang)
            if os.path.exists(p):
                self["pcQdial"].instance.setPixmap(loadPNG(p))
            self._place("pcQdial", Z(292), (barH - Z(48)) // 2, Z(48), Z(48))
            self._place("pcQdeg", Z(346), cy, Z(140), Z(40))
            qok = True
        except Exception:
            pass
        # date, folded to one line
        self["pcHijri"].setText(bd.get("hijri", ""))
        self["pcGreg"].setText(bd.get("greg", ""))
        self._place("pcHijri", Z(500), Z(8), Z(320), Z(28))
        self._place("pcGreg", Z(500), barH - Z(30), Z(320), Z(26))
        self._place("pcDiv", Z(838), (barH - Z(40)) // 2, Z(2), Z(40))
        # prayer strip across the remaining width
        rows = (bd.get("rows") or [])[:6]
        n = len(rows) or 1
        x0 = Z(866)
        x1 = 1920 - Z(26)
        region = max(Z(300), x1 - x0)
        colw = region // n
        kcol = {"next": pep.accent_rgb(), "sun": 0xFFC466,
                "normal": pep.clock_color_rgb()}
        coming_i = -1
        for i, (ab, tm, kind) in enumerate(rows):
            if kind == "next":
                coming_i = i
            txt = u"%s  %s" % (ab, tm)
            w = min(self._seg_w(txt), colw - Z(8))
            cx = x0 + i * colw + (colw - w) // 2
            self["pseg%d" % i].setText(txt)
            self._place("pseg%d" % i, cx, cy, w, Z(40))
            try:
                self["pseg%d" % i].instance.setForegroundColor(
                    gRGB(kcol.get(kind, 0x9AA6B4)))
                self["pseg%d" % i].instance.show()
            except Exception:
                pass
        for i in range(n, 6):
            try:
                self["pseg%d" % i].hide()
            except Exception:
                pass
        for n2 in ("pcBig", "pcHijri", "pcGreg", "pcDiv"):
            try:
                self[n2].show()
            except Exception:
                pass
        for n2 in ("pcQdial", "pcQdeg"):
            try:
                (self[n2].show() if qok else self[n2].hide())
            except Exception:
                pass
        try:
            if coming_i >= 0:
                self._place("raccent", x0 + coming_i * colw + (colw - Z(120)) // 2,
                            barH - Z(7), Z(120), Z(4))
                self["raccent"].show()
            else:
                self["raccent"].hide()
        except Exception:
            pass
        self._finish()

    # ── scrolling ticker (LED-banner style running text) ─────────────────────
    def _ticker_text(self, bd):
        bd = bd or {}
        parts = []
        nm = bd.get("cd_name", "")
        cd = self._cd_compact(bd.get("cd_text", ""))
        if nm and cd:
            parts.append(u"⏳ %s %s %s" % (nm, T("in"), cd))
        for ab, tm, _kind in (bd.get("rows") or []):
            parts.append(u"%s %s" % (ab, tm))
        hij = bd.get("hijri", "")
        greg = bd.get("greg", "")
        if hij:
            parts.append(hij)
        if greg:
            parts.append(greg)
        try:
            qb, qd8, _d16, dist, _c = pep.qibla_info()
            parts.append(u"\U0001F54B %s %d° %s" % (T("Qibla"), int(round(qb)), T(qd8)))
        except Exception:
            pass
        return u"      •      ".join(parts)

    def _render_ticker(self, bd):
        Z = self._Z
        self._hide_group(self._dyn_widgets())
        try:
            self["rtime"].instance.hide()
        except Exception:
            pass
        barH = Z(52)
        self._ticker_bh = barH
        self._set_panel(0, 1920, barH)
        content = self._ticker_text(bd)
        if content != self._tick_text:
            first = (self._tick_text == "")
            self._tick_text = content
            unit = content + u"      •      "
            self._tick_period = max(1, self._seg_w(unit))
            # two copies so the wrap is seamless
            self["tickr"].setText(unit + unit)
            self._tick_tw = self._tick_period * 2 + Z(200)
            if first:
                self._tick_x = 0
        self._fg("tickr", pep.clock_color_rgb())
        self._tick_y = (barH - Z(36)) // 2
        self._place("tickr", self._tick_x, self._tick_y, self._tick_tw, Z(40))
        try:
            self["tickr"].show()
        except Exception:
            pass
        if not self._ticker_on:
            self._ticker_on = True
            try:
                self._tick_timer.start(40, False)
            except Exception:
                pass
        self._finish()

    def _tick_scroll(self):
        if not self._ticker_on:
            return
        Z = self._Z
        self._tick_x -= Z(3)
        if self._tick_x <= -self._tick_period:
            self._tick_x += self._tick_period
        self._place("tickr", self._tick_x, self._tick_y, self._tick_tw, Z(40))

    def _stop_ticker(self):
        if getattr(self, "_ticker_on", False):
            try:
                self._tick_timer.stop()
            except Exception:
                pass
            self._ticker_on = False
        try:
            self["tickr"].hide()
        except Exception:
            pass


# ── Qibla compass ─────────────────────────────────────────────────────────────
class WGIslandQibla(Screen):
    """A full-screen Qibla dial: a compass graphic with a gold needle (and a
    small Kaaba marker on the rim) pointing at the great-circle bearing from the
    configured location to the Kaaba, with the exact degree, 16-point direction
    and distance. Opened from the Prayer tab (OK); EXIT/OK closes it.

    The bearing is true-North referenced. The box has no magnetometer, so the
    on-screen tip asks the viewer to face North (e.g. with a phone compass) and
    then turn to the arrow. Compass art is WG Island's own; prayer/Qibla maths
    are the standard public great-circle formulas."""

    def __init__(self, session):
        Screen.__init__(self, session)
        self.skinName = ["WGIslandQibla"]

        PW, PH = 1120, 620
        PX, PY = (1920 - PW) // 2, (1080 - PH) // 2
        DIAL = 436
        dial_x, dial_y = PX + 40, PY + 150
        col_x = dial_x + DIAL + 54
        col_w = (PX + PW - 44) - col_x

        self.skin = "".join([
            '<screen name="WGIslandQibla" position="0,0" size="%d,%d" flags="wfNoBorder" backgroundColor="#C8000000">' % (sc(1920), sc(1080)),
            '<widget name="qpanel" position="%d,%d" size="%d,%d" backgroundColor="%s" transparent="0" cornerRadius="%d" zPosition="0" />'
            % (sc(PX), sc(PY), sc(PW), sc(PH), _CARD_BG, sc(28)),
            '<widget name="qtitle" position="%d,%d" size="%d,%d" font="Bold;%d" foregroundColor="%s" transparent="1" zPosition="1" />'
            % (sc(PX + 50), sc(PY + 40), sc(600), sc(52), sc(32), _INK),
            '<widget name="qbar" position="%d,%d" size="%d,%d" pixmap="%s" scale="1" alphatest="blend" zPosition="1" />'
            % (sc(PX + 52), sc(PY + 100), sc(190), sc(6), _ACCENT_PNG),
            '<widget name="qdial" position="%d,%d" size="%d,%d" scale="1" alphatest="blend" zPosition="1" />'
            % (sc(dial_x), sc(dial_y), sc(DIAL), sc(DIAL)),
            '<widget name="qcity" position="%d,%d" size="%d,%d" font="Bold;%d" foregroundColor="%s" transparent="1" zPosition="1" />'
            % (sc(col_x), sc(PY + 156), sc(col_w), sc(50), sc(32), _INK),
            '<widget name="qcap" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#9AA6B4" transparent="1" zPosition="1" />'
            % (sc(col_x), sc(PY + 206), sc(col_w), sc(32), sc(22)),
            '<widget name="qdeg" position="%d,%d" size="%d,%d" font="Bold;%d" foregroundColor="#FFC466" transparent="1" zPosition="1" />'
            % (sc(col_x - 4), sc(PY + 244), sc(col_w), sc(140), sc(104)),
            '<widget name="qdir" position="%d,%d" size="%d,%d" font="Bold;%d" foregroundColor="%s" transparent="1" zPosition="1" />'
            % (sc(col_x), sc(PY + 388), sc(col_w), sc(48), sc(34), _INK),
            '<widget name="qdist" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#9AA6B4" transparent="1" zPosition="1" />'
            % (sc(col_x), sc(PY + 440), sc(col_w), sc(34), sc(22)),
            '<widget name="qtip" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#C7CDD6" transparent="1" zPosition="1" />'
            % (sc(col_x), sc(PY + 500), sc(col_w), sc(96), sc(21)),
            '<widget name="qhint" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#9AA6B4" transparent="1" halign="left" zPosition="1" />'
            % (sc(PX + 50), sc(PY + PH - 56), sc(PW - 100), sc(32), sc(21)),
            '</screen>',
        ])

        self["qpanel"] = Label("")
        self["qbar"] = Pixmap()
        self["qdial"] = Pixmap()
        for n in ("qtitle", "qcity", "qcap", "qdeg", "qdir", "qdist", "qtip", "qhint"):
            self[n] = Label("")

        self["actions"] = NumberActionMap(
            ["OkCancelActions", "DirectionActions"],
            {"ok": self.close, "cancel": self.close,
             "left": self.close, "right": self.close}, -1)

        self.onLayoutFinish.append(self._refresh)

    def _refresh(self):
        try:
            b, d8, d16, dist, city = pep.qibla_info()
        except Exception:
            b, d8, d16, dist, city = 0.0, "N", "N", 0.0, "Location"

        self["qtitle"].setText(T("Qibla"))
        self["qcity"].setText(city or T("Location"))
        self["qcap"].setText(T("Direction to the Kaaba"))
        self["qdeg"].setText(u"%d°" % int(round(b)))
        self["qdir"].setText(T(d8) if d8 == d16 else u"%s  (%s)" % (T(d8), d16))
        try:
            self["qdist"].setText(u"%s km %s" % ("{:,}".format(int(round(dist))), T("to the Kaaba")))
        except Exception:
            self["qdist"].setText(u"%d km %s" % (int(round(dist)), T("to the Kaaba")))
        self["qtip"].setText(u"%s\n%s" % (T("Face North, then turn to the arrow"),
                                          T("Use a phone compass to find North")))
        self["qhint"].setText(u"OK / EXIT   %s" % T("close"))

        # swap in the compass frame for the nearest 5°
        try:
            from enigma import loadPNG
            ang = int(round((b % 360) / 5.0)) * 5 % 360
            path = os.path.join(_HERE, "qibla_%03d.png" % ang)
            if os.path.exists(path):
                self["qdial"].instance.setPixmap(loadPNG(path))
        except Exception:
            pass


# ── Adhan audio: shows the folder, the detected files, and a Test button ──────
class WGIslandAdhan(Screen):
    """Lists where to drop the adhan audio and which files WG Island found, and
    plays a test over live TV using the current settings so the user can confirm
    it works on their box. Nothing here ships any adhan recording -- the user
    supplies their own; the short chime is the fallback."""

    def __init__(self, session):
        Screen.__init__(self, session)
        self.skinName = ["WGIslandAdhan"]
        self._poll = None

        PW, PH = 1180, 560
        PX, PY = (1920 - PW) // 2, (1080 - PH) // 2
        lx = PX + 50
        lw = PW - 100

        def row(name, y, size, col, bold=True):
            return ('<widget name="%s" position="%d,%d" size="%d,%d" font="%s;%d" '
                    'foregroundColor="%s" transparent="1" zPosition="1" />'
                    % (name, sc(lx), sc(PY + y), sc(lw), sc(size + 8),
                       "Bold" if bold else "Regular", sc(size), col))

        self.skin = "".join([
            '<screen name="WGIslandAdhan" position="0,0" size="%d,%d" flags="wfNoBorder" backgroundColor="#C8000000">' % (sc(1920), sc(1080)),
            '<widget name="apanel" position="%d,%d" size="%d,%d" backgroundColor="%s" transparent="0" cornerRadius="%d" zPosition="0" />'
            % (sc(PX), sc(PY), sc(PW), sc(PH), _CARD_BG, sc(28)),
            '<widget name="abar" position="%d,%d" size="%d,%d" pixmap="%s" scale="1" alphatest="blend" zPosition="1" />'
            % (sc(lx + 2), sc(PY + 92), sc(190), sc(6), _ACCENT_PNG),
            row("atitle", 34, 32, _INK),
            row("afolderlbl", 126, 22, "#9AA6B4", False),
            row("afolder", 156, 24, "#FFC466"),
            row("adef", 206, 24, _INK),
            row("afajr", 242, 24, _INK),
            row("achime", 278, 24, _INK),
            row("astatus", 326, 26, "#7CE0A3"),
            row("ahelp1", 384, 21, "#C7CDD6", False),
            row("ahelp2", 416, 21, "#C7CDD6", False),
            '<widget name="ahint" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#9AA6B4" transparent="1" zPosition="1" />'
            % (sc(lx), sc(PY + PH - 54), sc(lw), sc(32), sc(21)),
            '</screen>',
        ])

        self["apanel"] = Label("")
        self["abar"] = Pixmap()
        for n in ("atitle", "afolderlbl", "afolder", "adef", "afajr", "achime",
                  "astatus", "ahelp1", "ahelp2", "ahint"):
            self[n] = Label("")

        self["actions"] = NumberActionMap(
            ["OkCancelActions", "ColorActions"],
            {"ok": self._choose, "cancel": self._close,
             "green": self._test, "red": self._stop_test,
             "yellow": self._choose}, -1)

        self.onLayoutFinish.append(self._refresh)
        self.onClose.append(self._cleanup)

    def _refresh(self):
        folder, files = pep.adhan_files_info()
        self["atitle"].setText(T("Adhan audio"))
        self["afolderlbl"].setText(T("Folder") + ":")
        self["afolder"].setText(folder)
        miss = T("not set — chime will be used")
        self["adef"].setText(u"%s:  %s" % (T("Default adhan"), files["default"] or miss))
        self["afajr"].setText(u"%s:  %s" % (T("Fajr adhan"), files["fajr"] or miss))
        bundled = T("built-in chime")
        self["achime"].setText(u"%s:  %s" % (T("Short chime"), files.get("chime") or bundled))
        self["ahelp1"].setText(T("Drop any azan files (any name) into the folder above."))
        self["ahelp2"].setText(T("OK/YELLOW pick which to use   ·   set Adhan to “Full adhan”."))
        self["ahint"].setText(T("OK pick   ·   GREEN test   ·   RED stop   ·   EXIT close"))
        self["astatus"].setText("")
        # make sure the folder exists so the user can copy files into it
        try:
            pep.adhan_dir(create=True)
            self["afolder"].setText(pep.adhan_dir())
        except Exception:
            pass

    def _test(self):
        try:
            from . import island_adhan as adhan
        except Exception:
            return
        if adhan.running():
            return
        try:
            path = pep.adhan_file(None)
            if adhan.start(path, pep.adhan_quiet()):
                self["astatus"].setText(T("Playing…"))
                self._ensure_poll()
            else:
                self["astatus"].setText(u"—")
        except Exception:
            pass

    # ── choose which azan file each slot uses ────────────────────────────────
    def _choose(self):
        try:
            items = [(T("Default adhan"), "adhan"),
                     (T("Fajr adhan"), "fajr"),
                     (T("Short chime"), "chime")]
            self.session.openWithCallback(self._choose_slot, ChoiceBox,
                                          title=T("Set which sound?"), list=items)
        except Exception:
            pass

    def _choose_slot(self, choice):
        if not choice:
            return
        slot = choice[1]
        self._pick_slot = slot
        opts = []
        if slot == "adhan":
            opts.append((T("Auto-detect"), ""))
        elif slot == "fajr":
            opts.append((T("Same as default adhan"), "__same__"))
            opts.append((T("Auto-detect"), ""))
        else:
            opts.append((T("Built-in chime"), "__builtin__"))
            opts.append((T("Auto-detect"), ""))
        for n in pep.adhan_list():
            opts.append((n, "f:" + n))
        try:
            self.session.openWithCallback(self._set_file, ChoiceBox,
                                          title=T("Choose file"), list=opts)
        except Exception:
            pass

    def _set_file(self, choice):
        if not choice:
            return
        val = choice[1]
        if val.startswith("f:"):
            val = val[2:]
        try:
            pep.set_pick(getattr(self, "_pick_slot", "adhan"), val)
        except Exception:
            pass
        self._refresh()

    def _ensure_poll(self):
        if self._poll is not None:
            return
        try:
            self._poll = eTimer()
            self._poll.callback.append(self._watch)
            self._poll.start(500, False)
        except Exception:
            self._poll = None

    def _watch(self):
        try:
            from . import island_adhan as adhan
            if adhan.finished_now():
                need = adhan.end()
                if need:
                    adhan.rezap(self.session)
                self["astatus"].setText("")
                if self._poll is not None:
                    self._poll.stop()
                    self._poll = None
        except Exception:
            pass

    def _stop_test(self):
        try:
            from . import island_adhan as adhan
            if adhan.running():
                adhan.stop()
            need = adhan.end()
            if need:
                adhan.rezap(self.session)
        except Exception:
            pass
        try:
            self["astatus"].setText("")
            if self._poll is not None:
                self._poll.stop()
                self._poll = None
        except Exception:
            pass

    def _cleanup(self):
        # never leave the channel muted if the screen is closed mid-test
        try:
            from . import island_adhan as adhan
            if adhan.running():
                adhan.stop()
                need = adhan.end()
                if need:
                    adhan.rezap(self.session)
        except Exception:
            pass
        try:
            if self._poll is not None:
                self._poll.stop()
                self._poll = None
        except Exception:
            pass

    def _close(self):
        self.close()


# ── Software update: check the public repo and install from inside the plugin ─
class WGIslandUpdate(Screen):
    """Checks GitHub for a newer WG Island and installs it (token-free, the repo
    is public). The check runs on a worker thread so the GUI never blocks; OK
    installs when an update is available."""

    def __init__(self, session):
        Screen.__init__(self, session)
        self.skinName = ["WGIslandUpdate"]
        self._res = None
        self._poll = None
        self._can_install = False

        PW, PH = 1180, 560
        PX, PY = (1920 - PW) // 2, (1080 - PH) // 2
        lx, lw = PX + 50, PW - 100

        def row(name, y, size, col, bold=True):
            return ('<widget name="%s" position="%d,%d" size="%d,%d" font="%s;%d" '
                    'foregroundColor="%s" transparent="1" zPosition="1" />'
                    % (name, sc(lx), sc(PY + y), sc(lw), sc(size + 8),
                       "Bold" if bold else "Regular", sc(size), col))

        self.skin = "".join([
            '<screen name="WGIslandUpdate" position="0,0" size="%d,%d" flags="wfNoBorder" backgroundColor="#C8000000">' % (sc(1920), sc(1080)),
            '<widget name="upanel" position="%d,%d" size="%d,%d" backgroundColor="%s" transparent="0" cornerRadius="%d" zPosition="0" />'
            % (sc(PX), sc(PY), sc(PW), sc(PH), _CARD_BG, sc(28)),
            '<widget name="ubar" position="%d,%d" size="%d,%d" pixmap="%s" scale="1" alphatest="blend" zPosition="1" />'
            % (sc(lx + 2), sc(PY + 92), sc(190), sc(6), _ACCENT_PNG),
            row("utitle", 34, 32, _INK),
            row("uver", 128, 22, "#9AA6B4", False),
            row("ustatus", 170, 28, "#7CE0A3"),
            row("uchanges", 230, 21, "#C7CDD6", False),
            '<widget name="uhint" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#9AA6B4" transparent="1" zPosition="1" />'
            % (sc(lx), sc(PY + PH - 54), sc(lw), sc(32), sc(21)),
            '</screen>',
        ])
        self["upanel"] = Label("")
        self["ubar"] = Pixmap()
        for n in ("utitle", "uver", "ustatus", "uchanges", "uhint"):
            self[n] = Label("")
        self["actions"] = NumberActionMap(
            ["OkCancelActions"],
            {"ok": self._ok, "cancel": self.close}, -1)
        self.onLayoutFinish.append(self._begin)
        self.onClose.append(self._cleanup)

    def _begin(self):
        self["utitle"].setText(T("Software update"))
        try:
            from . import island_update as upd
            inst = upd.installed()
        except Exception:
            inst = ""
        try:
            from . import __version__ as _v
        except Exception:
            _v = ""
        self["uver"].setText(u"WG Island %s%s" % (_v, (u"  ·  %s" % inst[:7]) if inst else ""))
        self["ustatus"].setText(T("Checking for updates…"))
        self["uchanges"].setText("")
        self["uhint"].setText(T("EXIT close"))
        import threading

        def work():
            try:
                from . import island_update as upd
                self._res = upd.check(force=True)
            except Exception as e:
                self._res = {"error": str(e)[:120]}
        threading.Thread(target=work, name="wgisland-check", daemon=True).start()
        try:
            self._poll = eTimer()
            self._poll.callback.append(self._watch)
            self._poll.start(400, False)
        except Exception:
            self._poll = None

    def _watch(self):
        if self._res is None:
            return
        try:
            if self._poll is not None:
                self._poll.stop()
                self._poll = None
        except Exception:
            pass
        res = self._res or {}
        if res.get("error"):
            self["ustatus"].setText(T("Couldn't check") + ": " + res["error"])
            self["ustatus"].instance.setForegroundColor(gRGB(0xFFB84D))
            self["uhint"].setText(T("EXIT close"))
            return
        if res.get("available"):
            self._can_install = True
            self["ustatus"].setText(T("Update available"))
            self["ustatus"].instance.setForegroundColor(gRGB(0x7CE0A3))
            lines = res.get("changes") or []
            self["uchanges"].setText(u"\n".join(u"• " + l for l in lines[:6]))
            self["uhint"].setText(T("OK install   ·   EXIT close"))
        else:
            self["ustatus"].setText(T("You're up to date"))
            self["ustatus"].instance.setForegroundColor(gRGB(0x9AA6B4))
            self["uhint"].setText(T("EXIT close"))

    def _ok(self):
        if not self._can_install:
            self.close()
            return
        try:
            from . import island_update as upd
            upd.open_update(self.session)
        except Exception:
            self.close()

    def _cleanup(self):
        try:
            if self._poll is not None:
                self._poll.stop()
                self._poll = None
        except Exception:
            pass
