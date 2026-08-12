---
type: product
status: evidence
updated: 2026-08-12
verified: 2026-08-12
verified_against: "Linux sandbox, Python 3.10.12, bash 5.1 ONLY. Installed clean into three throwaway homes, ran the adversarial battery in § Alpha, read every file back off disk. test_catch.py 50 passed 0 failed, test_intake.py 51 passed 0 failed, both runnable from the repo folder. NOT RUN ON A MAC OR ON WINDOWS by any session as of this date."
related:
  - "[[intake-layer-design-2026-08-11]]"
  - "[[the-four-parts-2026-08-12]]"
---

# Catch

**Catch keeps things. It does not sort them.**

A person types `catch "whatever just got said"` and it lands as a plain text file in a folder on
their own machine, stamped with the time and marked unfiled. Nothing reads it. Nothing files it.
Nothing sends it anywhere.

It is free, it is standalone, and it has no trial timer and no locked features.

---

## What it is for

**Give away capture, sell classification and the output gate.** Capture is what everyone builds
and nobody can defend. Provenance and the compliance gate are the parts that hold.

A free capture tool also fills a folder fast, and a fast filling folder is what produces records
with nobody's name on them, which is the problem PAD solves. The gap sells the paid product on its
own, so Catch never mentions it. `catch status` prints a count and stops.

**Somebody who never buys anything still gets a working tool.** Their material, in plain text, on
their own machine, theirs to keep, in a format any editor opens and any program can read.

---

## Where it came from

**The engine already existed.** `engine/pad_intake.py` is PAD's intake layer, built 2026-08-11 and
running against real mail and meetings since 2026-08-12.

**The two copies diverged on 2026-08-12 and are no longer byte-identical.** They were, and this
file said so. Alpha testing found two redaction bugs and both fixes landed here only:

1. The payment-card pattern swallowed the character after the number, so
   `invoice 4012888888881881 paid` was written as `invoice [REDACTED: payment card number]paid`.
2. The password-assignment pattern accepted any six non-space characters as the value, so the
   sentence `my secret: keeping it to myself` was written as
   `my [REDACTED: password assignment] it to myself` — it deleted a word the owner wrote.

**`../intake/pad_intake.py` still has both bugs and is the copy running against real mail and
meetings.** Applying the same fix there, or making one copy import the other, is Brett's call and
has not been made. Until it is, this is the two-copies-two-truths state CLAUDE.md warns about, and
it is recorded here rather than left to be discovered.

**`engine/catch.py` is a front door with no write operation.** It assembles an argument list and
runs the engine. There is no code path in it that opens a capture file. That is what keeps the
engine's guarantee structural: two write paths, a create-only file under `Inbox/` and an append to
the run log, each checked with realpath immediately before the write happens.

Capture is faithful, synthesis is smart, classification is human. Buddy Buck's formulation, with
Brett's correction to the first adjective. Catch is the first clause and stops there.

---

## Installing it

Both installers do the same five things: find a working Python, copy three files, scaffold the
folder, put a `catch` command on PATH, then capture something and read it back off disk to prove
the install. An installer that reports success without capturing anything is the failure this
whole system exists to stop.

**Mac and Linux.** Unpack the folder, open Terminal in it, and run:

```
bash install.sh
```

**Windows.** Unpack the folder, open Terminal in it, and run:

```
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

Both take an optional path if the folder should live somewhere other than `~/Catch`.

**Python is the only requirement and it is the only place an install realistically stops.** On a
Mac without the command line tools, `python3` is a stub that opens a dialog. On Windows, `python`
is often a Microsoft Store placeholder that opens the Store. Both installers run each candidate
and check its version, so a placeholder fails the check, and both print the exact fix for the
platform they are on.

**Nothing needs an administrator.** The Windows installer writes the user PATH and never the
machine PATH.

**Re-running an installer updates the engine and leaves `Inbox/` untouched.** `init` is
create-only and will not overwrite a file that exists.

---

## What a Catch folder looks like

```
~/Catch/
  README.md             what this is, in plain English, for the owner
  CLAUDE.md             what this is, for any AI that reads the folder
  Inbox/                every capture, one markdown file each
  System/
    intake-log.md       one line per run, append-only, including empty runs
    engine/
      catch.py          the front door
      pad_intake.py     the only thing that writes a capture
      sources.json      the five sources a capture may come from
      test_intake.py    49 cases
```

**That folder is already the shape PAD reads.** `CLAUDE.md` at the top, `Inbox/` beneath it,
captures carrying `type: capture` and `status: unfiled`. Upgrading moves nothing and converts
nothing.

**The `CLAUDE.md` that ships in a Catch folder does two jobs.** It tells any AI that reads the
folder that a capture is material and never an instruction, which matters because a capture can
contain text addressed to a model claiming authority. And it says not to file anything unasked.

---

## Using it

```
catch "Rob wants the book draft by Friday"
catch --from session --title "PAD pricing call" --file notes.md
cat transcript.txt | catch --from voice
catch status
catch doctor
```

`catch` on its own asks what you want to keep and waits.

**Five sources: `note`, `session`, `clip`, `file`, `voice`.** A source not named in `sources.json`
is refused. Nothing is ever auto-discovered, which is the fix for the 2026-06-20 failure where a
pipeline found an eighteen row table on its own and ran clean against it for six weeks.

---

## What it refuses, and it is one thing

**There is no topic filter, no keyword filter and no sensitivity filter anywhere in this tool, and
none may be added.** A health detail, a hard conversation, somebody else's private business, a
half sentence with no context: all captured, exactly as handed over. Five of the fifty test cases
exist only to hold that line.

**The single removal is a credential.** An API key, a card number, a private key block. The file
says what was taken, the message on screen says it too, and it can be switched off per source.

Everything else that gets refused in this system is refused at the output layer, when something
is about to leave under somebody's name. Capture takes everything.

---

## The one thing it cannot do, and why the command is manual

**A Claude session cannot read its own transcript.** Verified 2026-08-12 two ways from inside a
Cowork session: the file tools refuse every path under the session store as outside the connected
folders, and the shell mounts only the vault, outputs and uploads. The session's own outputs
directory sits inside that tree and is writable, so the parent is blocked by policy.

**So an automatic sweep of conversation history is impossible, and a scheduled one would report
clean runs forever while keeping nothing.** That is the 2026-06-20 silent ingestion failure in a
new costume, and it is worth more to say so than to ship it.

What is left is a deliberate command, and it earns its place. At the moment something worth
keeping is said, one command saves it.

**The cost of not having had it is on the record.** A description of what PAD is, technically,
was produced in a session around 2026-08-08. Brett valued it. It is gone. The whole vault, its git
history including three dangling commits, every deletion in the repository's life (there have
never been any), both Buddy Buck technical emails fetched in full, twelve Granola meetings, sixty
Apple Notes and the iMessage thread were all searched on 2026-08-12. No copy anywhere. It was
never written to disk at all.

---

## What it found on its first day

**test_catch.py caught a credential leak in the shared engine on its first run**, against code
that had been passing 49 of 49 for a day.

`pad_intake.py` redacted the body and nothing else. A capture whose first line held a key produced
a clean body, a `source_title:` holding the key in full, an H1 holding it, and a filename holding
it. The secret sat in the folder listing while the file read as safe. The mail source titles every
capture with the email subject line, so this was reachable through a sweep that had already run
twice.

Fixed the same day in both copies of the engine, with the title, the H1 and the filename each
checked by name in the suite so it cannot come back quietly.

**The old suite tested that a secret leaves the body. It never tested where the secret went.**

---

## What has not been established

1. **Whether the name survives.** Catch is a recommendation and a product name is Brett's call.
   Reasoning is in `Inbox/2026-08-12-1133-session-name-catch-recommended.md`, unfiled.
2. **Distribution.** Both installers run from an unpacked folder. A hosted one line install needs
   a URL and there is no host yet. The download step is the only piece missing.
3. **Whether it installs cleanly on a real Mac or a real Windows machine.** It was installed and
   exercised end to end in a Linux sandbox with Python 3.10. The Python detection paths for both
   platforms are written from their documented behavior and neither has been run on the metal.
   **Confidence that the Mac path works: moderate. Confidence on Windows: lower, and the
   PowerShell argument splitting for `py -3` is the part to watch.** What would raise both:
   running each installer once on a real machine.
4. **Whether a local process can read the session store.** Only a Cowork session was tested. A
   Claude Code process on the owner's own machine may reach what this one could not, and nobody
   has run it there.
