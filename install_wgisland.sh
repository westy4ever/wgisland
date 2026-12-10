#!/bin/sh
# WG Island installer / updater for Enigma2 (OpenATV). The repo is PUBLIC, so
# this works for everyone with no GitHub token.
#
#   wgisland-update              update to the latest version from GitHub
#   wgisland-update --check      only say which version is installed / latest
#   sh install_wgisland.sh /tmp/wgisland.tar.gz   from a file copied to the box
#
#   Add --no-restart to skip the Enigma2 restart at the end.
#
# What it does:
#   1. downloads the latest version (or takes the file you give it)
#   2. checks it: the plugin's files are there and every Python file compiles
#      on this box -- if not, NOTHING is changed
#   3. installs over the old copy (settings in /etc/enigma2 are kept),
#      writes installed_commit.txt and wgisland-update
#   4. restarts Enigma2

REPO="westy4ever/wgisland"
BRANCH="main"
TARGET="${WGISLAND_TARGET:-/usr/lib/enigma2/python/Plugins/Extensions/WGIsland}"
BIN="${WGISLAND_BIN:-/usr/bin/wgisland-update}"
WORK="${WGISLAND_WORK:-/tmp/wgisland_install}"

SOURCE=""
RESTART=1
CHECK=0
for arg in "$@"; do
    case "$arg" in
        --no-restart) RESTART=0 ;;
        --check) CHECK=1 ;;
        *) SOURCE="$arg" ;;
    esac
done

say()  { echo "[WGIsland] $*"; }
fail() { echo "[WGIsland] ERROR: $*"; rm -rf "$WORK"; exit 1; }

T=""
for F in /etc/wgplayer_github_token /etc/novaplay_github_token; do
    [ -z "$T" ] && [ -s "$F" ] && T=$(tr -d ' \r\n' < "$F")
done

get() {   # get URL OUTFILE [accept] -- retries so a flaky link rides through
    A="${3:-application/vnd.github+json}"
    i=1
    while [ "$i" -le 3 ]; do
        if command -v curl >/dev/null 2>&1; then
            if [ -n "$T" ]; then
                curl -fsSL --max-time 300 -H "Authorization: Bearer $T" -H "Accept: $A" -H "User-Agent: WGIsland" -o "$2" "$1" && return 0
            else
                curl -fsSL --max-time 300 -H "Accept: $A" -H "User-Agent: WGIsland" -o "$2" "$1" && return 0
            fi
        else
            if [ -n "$T" ]; then
                wget -q -T 300 --header="Authorization: Bearer $T" --header="Accept: $A" -O "$2" "$1" && return 0
            else
                wget -q -T 300 --header="Accept: $A" -O "$2" "$1" && return 0
            fi
        fi
        i=$((i + 1)); [ "$i" -le 3 ] && sleep 3
    done
    return 1
}

PY=python3; command -v python3 >/dev/null 2>&1 || PY=python
INSTALLED=$(cat "$TARGET/installed_commit.txt" 2>/dev/null | tr -d ' \r\n')

rm -rf "$WORK"; mkdir -p "$WORK/src" || fail "cannot create $WORK"

# -- 1. the files --------------------------------------------------------
SHA=""
if [ -z "$SOURCE" ]; then
    get "https://api.github.com/repos/$REPO/commits/$BRANCH" "$WORK/head.json" 2>/dev/null
    SHA=$($PY -c 'import json,sys; print(json.load(open(sys.argv[1])).get("sha",""))' "$WORK/head.json" 2>/dev/null)
    [ -n "$SHA" ] || fail "GitHub did not answer -- check the internet"
    if [ "$CHECK" = 1 ]; then
        say "installed: ${INSTALLED:-unknown}"
        say "latest:    $SHA"
        case "$SHA" in "$INSTALLED"*) [ -n "$INSTALLED" ] && say "up to date" ;; esac
        rm -rf "$WORK"; exit 0
    fi
    say "Downloading WG Island ${SHA%${SHA#???????}} ..."
    get "https://api.github.com/repos/$REPO/tarball/$SHA" "$WORK/wgisland.tar.gz" 2>/dev/null \
        || fail "the download failed (check the internet)"
    SOURCE="$WORK/wgisland.tar.gz"
else
    say "Using $SOURCE"
fi

[ -s "$SOURCE" ] || fail "$SOURCE is empty or missing"
case "$SOURCE" in
    *.zip) unzip -q "$SOURCE" -d "$WORK/src" || fail "cannot unpack $SOURCE" ;;
    *) tar xzf "$SOURCE" -C "$WORK/src" || fail "cannot unpack $SOURCE" ;;
esac
TOP=""
for x in "$WORK/src"/*; do [ -d "$x" ] && TOP="$x" && break; done
[ -n "$TOP" ] || fail "the download is not one folder"
if [ -z "$SHA" ]; then
    SHA=$(basename "$TOP" | sed -n 's/.*-\([0-9a-f]\{7,40\}\)$/\1/p')
fi

# -- 2. check it before anything is touched ------------------------------
say "Checking the Python files ..."
for need in plugin.py island_ui.py island_pep.py __init__.py; do
    [ -f "$TOP/$need" ] || fail "the download has no $need -- nothing was changed"
done
BAD=$($PY - "$TOP" "$WORK/check.pyc" <<'PYEOF'
import os, sys, py_compile
top, cfile = sys.argv[1], sys.argv[2]
bad = []
for root, _d, fs in os.walk(top):
    for f in fs:
        if f.endswith(".py"):
            p = os.path.join(root, f)
            try:
                py_compile.compile(p, cfile=cfile, doraise=True)
            except py_compile.PyCompileError:
                bad.append(os.path.relpath(p, top))
print(" ".join(bad[:5]))
PYEOF
) || fail "Python could not check the files"
[ -z "$BAD" ] || fail "these files don't compile on this box: $BAD -- nothing was changed"

# -- 3. install ----------------------------------------------------------
say "Installing to $TARGET ..."
mkdir -p "$TARGET" || fail "cannot create $TARGET"
# drop stale bytecode so no old code lingers
find "$TARGET" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null
find "$TARGET" -name '*.pyc' -delete 2>/dev/null
cp -a "$TOP/." "$TARGET/" || fail "copying the files failed"
[ -n "$SHA" ] && echo "$SHA" > "$TARGET/installed_commit.txt"
if [ -f "$TOP/wgisland-update" ]; then
    cp "$TOP/wgisland-update" "$BIN" 2>/dev/null && chmod 755 "$BIN" 2>/dev/null
fi
# persistent adhan folder + in-plugin shortcut
mkdir -p /etc/enigma2/wgisland/adhan 2>/dev/null
ln -sfn /etc/enigma2/wgisland/adhan "$TARGET/adhan" 2>/dev/null
rm -rf "$WORK"
say "Done: WG Island ${SHA:-?} installed. Next time just type:  wgisland-update"

# -- 4. restart ----------------------------------------------------------
if [ "$RESTART" = 1 ]; then
    say "Restarting Enigma2 to load the new version ..."
    sync
    if command -v systemctl >/dev/null 2>&1 && systemctl is-active enigma2 >/dev/null 2>&1; then
        systemctl restart enigma2
    else
        killall -9 enigma2 2>/dev/null
    fi
fi
exit 0
