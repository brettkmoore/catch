#!/usr/bin/env bash
# install.sh -- put Catch on a Mac or a Linux machine.
#
# Run it from the folder it came in:
#
#     bash install.sh
#     bash install.sh ~/somewhere-else       # a different home for the folder
#
# It creates a Catch folder, copies the engine into it, puts a `catch` command
# on your PATH, and then proves the install by capturing something and reading
# it back off disk. It touches nothing else on the machine.
#
# It will not overwrite a capture, ever. Re-running it on an existing Catch
# folder updates the engine and leaves Inbox/ exactly as it was.

set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CATCH_HOME="${1:-${CATCH_HOME:-$HOME/Catch}}"
BIN_DIR="$HOME/.local/bin"

say()  { printf '%s\n' "$*"; }
fail() { printf 'install: %s\n' "$*" >&2; exit 1; }

say ""
say "Catch -- free capture, on your own machine"
say ""

# ---------------------------------------------------------------------------
# 1. Python. This is the only thing Catch needs and it is the only place an
#    install realistically stops, so it gets a real error and a real fix.
# ---------------------------------------------------------------------------

PY=""
for cand in python3 /opt/homebrew/bin/python3 /usr/local/bin/python3 \
            /usr/bin/python3 python; do
    if command -v "$cand" >/dev/null 2>&1 && "$cand" -c 'import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)' >/dev/null 2>&1; then
        PY="$(command -v "$cand")"
        break
    fi
done

if [ -z "$PY" ]; then
    say "Catch needs Python 3.8 or newer and this machine does not have one"
    say "that runs."
    say ""
    if [ "$(uname -s)" = "Darwin" ]; then
        say "On a Mac, run this, click through the dialog it opens, wait for it"
        say "to finish, then run this installer again:"
        say ""
        say "    xcode-select --install"
        say ""
        say "If that says the tools are already installed, get Python from"
        say "python.org/downloads instead."
    else
        say "Install it with your package manager, for example:"
        say ""
        say "    sudo apt install python3"
    fi
    exit 1
fi

say "Python      $("$PY" --version 2>&1)  at $PY"

# ---------------------------------------------------------------------------
# 2. Files. The engine goes under System/. Inbox/ is never touched.
# ---------------------------------------------------------------------------

for f in engine/pad_intake.py engine/catch.py engine/test_intake.py \
         engine/test_catch.py; do
    [ -f "$SRC/$f" ] || fail "missing $f next to this installer. Unpack the whole folder and run it from there."
done

mkdir -p "$CATCH_HOME/Inbox" "$CATCH_HOME/System/engine"
cp "$SRC/engine/pad_intake.py"  "$CATCH_HOME/System/engine/"
cp "$SRC/engine/catch.py"       "$CATCH_HOME/System/engine/"
cp "$SRC/engine/test_intake.py" "$CATCH_HOME/System/engine/"
# test_catch.py was checked for above but never copied, so an installed Catch
# could not run the 50-case suite that covers it. Found 2026-08-12.
cp "$SRC/engine/test_catch.py"  "$CATCH_HOME/System/engine/"

say "Folder      $CATCH_HOME"

# ---------------------------------------------------------------------------
# 3. Scaffolding. Create-only: init never overwrites a file that exists.
# ---------------------------------------------------------------------------

"$PY" "$CATCH_HOME/System/engine/catch.py" init >/dev/null

# ---------------------------------------------------------------------------
# 4. The launcher. An absolute path baked in, so it works from any directory
#    and does not care what python is first on PATH later.
# ---------------------------------------------------------------------------

mkdir -p "$BIN_DIR"
cat > "$BIN_DIR/catch" <<LAUNCHER
#!/usr/bin/env bash
exec "$PY" "$CATCH_HOME/System/engine/catch.py" "\$@"
LAUNCHER
chmod +x "$BIN_DIR/catch"

say "Command     $BIN_DIR/catch"

# ---------------------------------------------------------------------------
# 5. PATH. Appended once, to the rc file the current shell actually reads.
# ---------------------------------------------------------------------------

ON_PATH=0
case ":$PATH:" in *":$BIN_DIR:"*) ON_PATH=1 ;; esac

if [ "$ON_PATH" -eq 0 ]; then
    case "${SHELL:-}" in
        */zsh)  RC="$HOME/.zshrc" ;;
        */bash) RC="$HOME/.bash_profile"; [ -f "$HOME/.bashrc" ] && RC="$HOME/.bashrc" ;;
        *)      RC="" ;;
    esac
    LINE='export PATH="$HOME/.local/bin:$PATH"   # added by Catch'
    if [ -n "$RC" ]; then
        if [ ! -f "$RC" ] || ! grep -q 'added by Catch' "$RC" 2>/dev/null; then
            printf '\n%s\n' "$LINE" >> "$RC"
            say "PATH        added to $RC"
        else
            say "PATH        already set in $RC"
        fi
    else
        say "PATH        could not tell which shell you use. Add this line to"
        say "            your shell startup file yourself:"
        say "            $LINE"
    fi
fi

# ---------------------------------------------------------------------------
# 6. Prove it. An installer that reports success without capturing anything is
#    the exact failure this whole system was built to stop.
# ---------------------------------------------------------------------------

say ""
"$PY" "$CATCH_HOME/System/engine/catch.py" doctor || fail "the install did not pass its own check. Nothing above is safe to rely on."

say ""
if [ "$ON_PATH" -eq 0 ]; then
    say "Open a new terminal window, then try:"
else
    say "Try:"
fi
say ""
say "    catch \"the first thing worth keeping\""
say "    catch status"
say ""
