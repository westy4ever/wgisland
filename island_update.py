# -*- coding: utf-8 -*-
"""WG Island -- update from inside the plugin.

The repo is PUBLIC, so the GitHub API works for everyone with no token. The
installer (install_wgisland.sh) writes the installed commit to
installed_commit.txt and drops /usr/bin/wgisland-update. This module asks GitHub
for the newest commit on main and what changed, and installs by running the
updater with --no-restart in the OpenATV Console (Enigma2 is restarted from the
plugin afterwards -- the installer's own restart would stop the Console).

    check(force=False) -> {"available","installed","latest","changes","error"}
    last()             -> the cached result, no network
    notify_on_launch(session, make_pop)
    open_update(session, on_done=None)
"""
import json
import os
import subprocess
import time

REPO = "westy4ever/wgisland"
BRANCH = "main"
TOKEN_FILES = ("/etc/wgplayer_github_token", "/etc/novaplay_github_token")
UPDATER = "/usr/bin/wgisland-update"
_CACHE = "/tmp/wgisland_update_check.json"
EVERY = 10 * 60


def _here():
    return os.path.dirname(os.path.abspath(__file__))


def installed():
    try:
        with open(os.path.join(_here(), "installed_commit.txt")) as f:
            return f.read().strip()
    except Exception:
        return ""


def _token():
    for p in TOKEN_FILES:
        try:
            with open(p) as f:
                t = f.read().strip()
                if t:
                    return t
        except Exception:
            pass
    return ""


def _api(path):
    url = "https://api.github.com/repos/%s/%s" % (REPO, path)
    hdr = ["Accept: application/vnd.github+json", "User-Agent: WGIsland"]
    tok = _token()
    if tok:                                   # only raises the rate limit
        hdr.append("Authorization: Bearer " + tok)
    cmd = ["curl", "-fsSL", "--max-time", "15"]
    for h in hdr:
        cmd += ["-H", h]
    try:
        out = subprocess.check_output(cmd + [url], stderr=subprocess.STDOUT)
    except OSError:
        cmd = ["wget", "-q", "-T", "15", "-O", "-"]
        for h in hdr:
            cmd += ["--header=" + h]
        out = subprocess.check_output(cmd + [url], stderr=subprocess.STDOUT)
    return json.loads(out.decode("utf-8", "replace"))


def _first_line(msg):
    return (msg or "").strip().split("\n")[0][:110]


def last():
    try:
        with open(_CACHE) as f:
            return json.load(f)
    except Exception:
        return {}


def check(force=False):
    res = last()
    if not force and res and time.time() - res.get("ts", 0) < EVERY \
            and res.get("installed") == installed():
        return res
    inst = installed()
    res = {"ts": int(time.time()), "installed": inst, "latest": "",
           "available": False, "changes": [], "error": ""}
    try:
        recent = _api("commits?sha=%s&per_page=3" % BRANCH) or []
        head = recent[0] if recent else {}
        res["recent"] = [_first_line(c.get("commit", {}).get("message")) for c in recent]
        sha = head.get("sha", "")
        res["latest"] = sha[:7]
        if inst and sha.startswith(inst):
            pass
        elif inst:
            cmp_ = _api("compare/%s...%s" % (inst, sha))
            commits = cmp_.get("commits") or []
            res["changes"] = [_first_line(c.get("commit", {}).get("message"))
                              for c in commits][::-1][:15]
            res["available"] = bool(commits)
        else:
            res["changes"] = [_first_line(head.get("commit", {}).get("message"))]
            res["available"] = True
    except subprocess.CalledProcessError as e:
        out = (e.output or b"").decode("utf-8", "replace")
        res["error"] = "GitHub rate limit or network error" if "40" in out \
            or e.returncode == 22 else out[:120]
    except Exception as e:
        res["error"] = str(e)[:120]
    if not res["error"]:
        try:
            with open(_CACHE, "w") as f:
                json.dump(res, f)
        except Exception:
            pass
    return res


_SEEN = "/etc/enigma2/wgisland_update_seen"


def _seen():
    try:
        with open(_SEEN) as f:
            return f.read().strip()
    except Exception:
        return ""


def mark_seen(latest):
    try:
        with open(_SEEN, "w") as f:
            f.write((latest or "").strip())
    except Exception:
        pass


def notify_on_launch(session, make_pop):
    """Quiet background check. If an update is available and we have not already
    popped for this exact build, call make_pop(res) once."""
    import threading

    def _work():
        try:
            res = check(force=False)
        except Exception:
            return
        latest = res.get("latest") or ""
        if res.get("available") and latest and latest != _seen():
            try:
                make_pop(res)
            finally:
                mark_seen(latest)

    threading.Thread(target=_work, name="wgisland-update-notify", daemon=True).start()


def installed_when():
    try:
        return time.strftime("%d %b %Y", time.localtime(os.path.getmtime(
            os.path.join(_here(), "installed_commit.txt"))))
    except Exception:
        return ""


def _updater_cmd():
    if os.path.exists(UPDATER):
        return UPDATER
    local = os.path.join(_here(), "wgisland-update")
    if os.path.exists(local):
        try:
            import shutil
            shutil.copy(local, UPDATER)
            os.chmod(UPDATER, 0o755)
            return UPDATER
        except Exception:
            return "sh " + local
    return ""


def can_update():
    return bool(_updater_cmd())


def open_update(session, on_done=None):
    """Run the updater (--no-restart) in the OpenATV Console, then offer to
    restart Enigma2 to load the new version."""
    from Screens.Console import Console
    from Screens.MessageBox import MessageBox

    cmd = _updater_cmd()
    if not cmd:
        session.open(MessageBox, "The updater is not available on this box.",
                     MessageBox.TYPE_ERROR)
        if on_done:
            on_done("failed")
        return

    def _done(*args):
        try:
            os.remove(_CACHE)
        except Exception:
            pass

        def _restart(yes):
            if yes:
                from Screens.Standby import TryQuitMainloop
                session.open(TryQuitMainloop, 3)
            if on_done:
                on_done("done")

        session.openWithCallback(
            _restart, MessageBox,
            "WG Island update finished.\n\nIf it installed, restart Enigma2 "
            "now to load the new version?",
            MessageBox.TYPE_YESNO, default=True)

    session.openWithCallback(_done, Console, title="WG Island — updating",
                             cmdlist=[cmd + " --no-restart"], closeOnSuccess=False)
