# Catch

**Catch keeps things. It does not sort them.**

You type `catch "whatever just got said"` and it lands as a plain text file in a folder on
your own machine, stamped with the time and marked unfiled. Nothing reads it. Nothing files
it. Nothing sends it anywhere.

Free, standalone, no trial timer, no locked features, no account.

---

## Read this before you install

**This is alpha. Version 0.1.0. Nobody has run it on a Mac yet.**

Every test behind this release ran in a Linux container on Python 3.10. The test suites pass,
101 cases across two files, and the installer has been run clean into three throwaway home
directories. None of that is a Mac. You are the first real hardware.

**Catch is Mac-first on purpose.** The sources worth catching automatically — text messages,
call transcriptions, notes — are reachable on a Mac and hard everywhere else.

| Platform | Status |
|---|---|
| macOS | **Untested on real hardware.** Built for it, reasoned about carefully, not yet run on one. |
| Linux | Tested in a container. Ubuntu 22, Python 3.10, bash 5.1. |
| Windows | **Untested, and less finished than the Mac side.** `install.ps1` exists. No session has ever run it. See below. |

### If you are on Windows

**Install it only if you are willing to be a bug reporter.** `install.ps1` has never been
executed by anyone. Not on a VM, not on real hardware, not once. It may work. Nobody knows.

The gap is not only the installer. The reason Catch is Mac-first is that the sources it will
eventually read automatically — iMessage, Apple Notes call transcriptions — do not exist on
Windows, and the equivalents are materially harder to reach. A Windows Catch would capture
what you type into it and little else, for longer than the Mac one will.

Typing `catch "some text"` should behave the same on both. Everything past that is Mac first.

---

## Install

**macOS or Linux.** Python 3.8 or newer is the only requirement.

```bash
git clone https://github.com/brettkmoore/catch.git
cd catch
bash install.sh
```

Then open a new terminal window and:

```bash
catch "the first thing worth keeping"
catch status
```

The installer proves itself. It captures something, reads it back off disk, and fails loudly
if it cannot. An installer that reports success without capturing anything is the exact
failure this tool was built to stop.

**Windows**, at your own risk:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

### If the install stops

Almost the only thing that stops it is Python. On a Mac without the command line developer
tools, `/usr/bin/python3` is a stub that pops a system dialog instead of running. If that
happens:

```bash
xcode-select --install
```

Click through, let it finish, run the installer again. If it says the tools are already
installed, get Python from python.org/downloads instead.

---

## Using it

```bash
catch "Rob wants the book draft by Friday"      # type it
pbpaste | catch --from clip                     # pipe it
catch --from file --file notes.txt              # a whole file
catch --from session --title "PAD pricing call" # something an AI said
catch status                                    # how much you have caught
catch doctor                                    # prove the install still works
catch where                                     # where the folder is
```

Everything lands in `~/Catch/Inbox/`, one plain markdown file each. Open them in any editor.

---

## What it will not do

**It will not file anything.** No auto-sort, no folders by topic, no tagging while you are not
looking. Deciding what a thing means is the part that needs you, and a machine that guesses
produces a tidy folder full of wrong.

**It will not send anything anywhere.** No sync, no account, no upload, no network calls of any
kind. Read the source; there is no HTTP client in it.

**It will not skip something because of what it is about.** There is no topic filter, no
keyword filter and no sensitivity filter, and none may be added.

**The one thing it removes is a credential** — an API key, a card number, a private key block,
an SSN — and it tells you in the file what it took. Turn it off per source with
`"redact_credentials": false` in `System/engine/sources.json`.

Redaction is not magic. A purely alphabetic passphrase under twenty characters
(`secret: correcthorse`) will not be caught. Real credentials essentially always carry a digit,
and the alternative was a filter that ate ordinary English. That trade is deliberate.

---

## What is actually proven

Read this as a list of what someone checked, not a list of promises.

**Verified by reading files back off disk, in a Linux container:**

- A credential on the first line is removed from the body, the title, the H1 **and the
  filename**. All four were checked by name.
- Nothing lands outside `Inbox/`. Path traversal through `--slug`, `--title` and a direct
  engine call was attempted and refused.
- A 28 MB file captures whole in about three seconds, last line intact.
- Binary and invalid UTF-8 do not crash it.
- An empty capture is refused rather than written.
- A source not named in `sources.json` is refused.
- Re-running the installer over an existing folder leaves `Inbox/` alone.
- Filenames survive slashes, colons, pipes, control characters, emoji, right-to-left text and
  a five-thousand-character title.

**Not proven, and stated as unproven:**

- Anything at all on macOS.
- Anything at all on Windows.
- Behavior on Python 3.8 or 3.9. Only 3.10 has been run.
- Memory on very large files. Peak was about four times the file size, so a multi-gigabyte
  capture will likely hurt. Nobody has tried one.
- Behavior when `~/Catch/Inbox` is a symlink to another disk. Writes follow the symlink, by
  design, but the vault-boundary check is then only as good as where you pointed it.

---

## If something breaks

Open an issue. Paste the whole terminal output, say which OS and which Python
(`python3 --version`). A failure on first contact is more useful right now than a clean
install, so please do report the boring ones.

---

## Running the tests yourself

```bash
cd catch/engine
python3 test_catch.py     # 50 cases
python3 test_intake.py    # 51 cases
```

Both build throwaway folders under `/tmp`. Neither touches your real `Inbox/`.

Half the cases are positive on purpose. A suite that only tests what a tool refuses passes
perfectly on a tool that has lost the ability to do anything at all.

---

## The filing half

Catch fills a folder and stops. If you want the other half — what you caught sorted into
records about people, things you own, and work that closes, with a person deciding what each
thing means — that is PAD, and it reads this folder as it stands. Nothing here needs
converting.

Catch works completely on its own and always will. There is no upsell in the tool.
