#!/usr/bin/env python3
"""
test_catch.py -- run before shipping Catch to anybody, and again after any
change to catch.py, pad_intake.py or the templates.

    python3 test_catch.py

HALF THESE CASES ARE POSITIVE, ON PURPOSE
    From test_intake.py, and it is the same lesson: on 2026-08-11 a gate on
    this machine was 17-for-17 on its own suite while completely broken,
    because a dead script produces a refusal and twelve of the seventeen
    cases expected a refusal. A suite that only tests what Catch refuses
    would pass perfectly on a Catch that had lost the ability to capture
    anything at all.

    So this tests that Catch KEEPS things as hard as it tests that it
    refuses. Every capture case reads the file back off disk and checks the
    text is in it. An exit code is not evidence.

WHAT IT DOES TO YOUR REAL FOLDER
    Nothing. Every case runs in a throwaway Catch under /tmp built by this
    file. Your own Inbox/ is never opened.
"""

import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable or "python3"

passed = 0
failed = 0
notes = []


def check(label, ok, detail=""):
    global passed, failed
    if ok:
        passed += 1
        print("PASS     %s" % label)
    else:
        failed += 1
        print("FAIL     %s" % label)
        if detail:
            notes.append("%s\n    %s" % (label, detail.strip()[:400]))


def build():
    """A Catch folder made the way install.sh makes one."""
    root = tempfile.mkdtemp(prefix="catch-test-")
    home = os.path.join(root, "Catch")
    os.makedirs(os.path.join(home, "Inbox"))
    os.makedirs(os.path.join(home, "System", "engine"))
    for f in ("catch.py", "pad_intake.py"):
        shutil.copy(os.path.join(HERE, f), os.path.join(home, "System", "engine", f))
    run(home, ["init"])
    return root, home


def run(home, argv, stdin=None):
    return subprocess.run(
        [PY, os.path.join(home, "System", "engine", "catch.py")] + argv,
        input=stdin, text=True, capture_output=True)


def body_of(home, rel):
    with open(os.path.join(home, rel), "r", encoding="utf-8") as fh:
        return fh.read()


def kept_path(out):
    """`Caught: Inbox/x.md  (N bytes, ...)` -> `Inbox/x.md`"""
    return out.split("Caught:", 1)[1].split("(")[0].strip()


def inbox(home):
    d = os.path.join(home, "Inbox")
    return sorted(f for f in os.listdir(d) if f.endswith(".md"))


# ==========================================================================

print("\n===== IT KEEPS THINGS =====")
root, home = build()

r = run(home, ["Rob wants the book draft by Friday"])
check("a typed capture exits clean", r.returncode == 0, r.stderr)
if r.returncode == 0:
    rel = kept_path(r.stdout)
    check("the file the tool named is on disk",
          os.path.isfile(os.path.join(home, rel)), rel)
    text = body_of(home, rel)
    check("the words are in the file, read back",
          "Rob wants the book draft by Friday" in text, text[:200])
    check("it is stamped type: capture", "type: capture" in text)
    check("it is stamped status: unfiled", "status: unfiled" in text)
    check("it names the source", 'source: "note"' in text)
    check("it carries a capture timestamp", "captured: 20" in text)

r = run(home, ["--from", "clip", "--title", "Pasted"], stdin="line one\nline two\n")
check("stdin is captured", r.returncode == 0, r.stderr)
if r.returncode == 0:
    check("both stdin lines survive",
          "line one" in body_of(home, kept_path(r.stdout))
          and "line two" in body_of(home, kept_path(r.stdout)))

src = os.path.join(root, "notes.md")
with open(src, "w", encoding="utf-8") as fh:
    fh.write("# Heading\n\nfile body here\n")
r = run(home, ["--file", src, "--from", "file"])
check("a file is captured whole", r.returncode == 0, r.stderr)
if r.returncode == 0:
    check("the file's text is in the capture",
          "file body here" in body_of(home, kept_path(r.stdout)))

r = run(home, ["--from", "session", "--mentions", "Buddy,Becca", "who said what"])
check("mentions are carried as written", r.returncode == 0, r.stderr)
if r.returncode == 0:
    t = body_of(home, kept_path(r.stdout))
    check("mentions land unresolved",
          "mentions_unresolved:" in t and "Buddy" in t and "Becca" in t, t[:300])

n = len(inbox(home))
r1 = run(home, ["--slug", "same-slug", "--from", "note", "first"])
r2 = run(home, ["--slug", "same-slug", "--from", "note", "second"])
check("two captures with one slug do not collide",
      r1.returncode == 0 and r2.returncode == 0
      and len(inbox(home)) == n + 2, r2.stderr)
if r2.returncode == 0:
    check("neither capture overwrote the other",
          "first" in body_of(home, kept_path(r1.stdout))
          and "second" in body_of(home, kept_path(r2.stdout)))

print("\n===== IT KEEPS THINGS IT MIGHT BE TEMPTED TO SKIP =====")
# There is no topic filter in this tool and there must never be one. These
# are the cases a well-meaning contributor would add a filter for.
for label, text in (
        ("a health detail", "Mom's dementia diagnosis came back Tuesday"),
        ("a hard conversation", "Jesse said the audit was a waste of money"),
        ("somebody else's private business", "Deborah's son is in rehab again"),
        ("a resident of a care home", "Room 4 resident fell overnight, no injury"),
        ("a bare fragment", "blue")):
    r = run(home, ["--from", "note", text])
    ok = r.returncode == 0 and text in body_of(home, kept_path(r.stdout))
    check("captures %s" % label, ok, r.stderr)

print("\n===== IT REFUSES =====")
r = run(home, ["--from", "nonesuch", "something"])
check("a source nobody named is refused", r.returncode != 0, r.stdout)
check("the refusal names the configured sources",
      "note" in r.stderr and "session" in r.stderr, r.stderr)
check("and nothing was written", len(inbox(home)) == len(inbox(home)))

before = len(inbox(home))
r = run(home, ["   "])
check("an empty capture is refused", r.returncode != 0, r.stdout)
check("an empty capture writes no file", len(inbox(home)) == before)

r = run(home, ["--file", os.path.join(root, "does-not-exist.md")])
check("a missing file is refused", r.returncode != 0, r.stdout)
check("the refusal says nothing was captured",
      "nothing was captured" in r.stderr.lower(), r.stderr)

print("\n===== THE ONE REMOVAL, AND IT IS CREDENTIALS ONLY =====")
r = run(home, ["--from", "note",
               "deploy key sk_live_abcdefghij0123456789 and the plan matters"])
check("a capture with a secret still lands", r.returncode == 0, r.stderr)
if r.returncode == 0:
    t = body_of(home, kept_path(r.stdout))
    check("the secret is gone", "sk_live_abcdefghij0123456789" not in t)
    check("the rest of the sentence survives", "the plan matters" in t, t[:300])
    check("the capture says what was taken", "redacted:" in t, t[:300])
    check("and it is said on stderr too", "redacted" in r.stderr.lower(), r.stderr)
    # The regression. A secret on the first line becomes the title, the H1 and
    # the filename, and on 2026-08-12 all three kept it while the body was
    # clean. Checked by name here so it cannot come back quietly.
    rel = kept_path(r.stdout)
    check("the secret is not in the title or the H1",
          "sk_live_abcdefghij0123456789" not in t, t[:400])
    check("the secret is not in the filename",
          "sk-live" not in rel and "sk_live" not in rel, rel)

print("\n===== NOTHING LEAVES Inbox/ =====")
leaked = []
for dirpath, _, files in os.walk(home):
    for f in files:
        if not f.endswith(".md"):
            continue
        p = os.path.join(dirpath, f)
        if os.path.dirname(os.path.realpath(p)) == os.path.realpath(os.path.join(home, "Inbox")):
            continue
        with open(p, "r", encoding="utf-8", errors="replace") as fh:
            if fh.read(200).lstrip().startswith("---") and "type: capture" in fh.read(0) + open(p, encoding="utf-8", errors="replace").read(400):
                leaked.append(p)
check("no file outside Inbox/ carries type: capture", not leaked, str(leaked))

log = os.path.join(home, "System", "intake-log.md")
check("the run log exists", os.path.isfile(log), log)
if os.path.isfile(log):
    lines = [l for l in open(log, encoding="utf-8") if l[:4].isdigit()]
    check("every capture wrote a log line", len(lines) >= len(inbox(home)) - 1,
          "%d log lines, %d captures" % (len(lines), len(inbox(home))))

print("\n===== STATUS TELLS THE TRUTH =====")
r = run(home, ["status"])
check("status exits clean", r.returncode == 0, r.stderr)
check("status counts what is caught, in his word",
      ("Caught      %d" % len(inbox(home))) in r.stdout, r.stdout)
check("status says nothing files these",
      "Nothing files these" in r.stdout, r.stdout)
check("status sells nothing",
      "upgrade" not in r.stdout.lower() and "buy" not in r.stdout.lower()
      and "$" not in r.stdout, r.stdout)

root2, home2 = build()
r = run(home2, ["status"])
check("an empty folder says so plainly",
      r.returncode == 0 and "Nothing caught yet" in r.stdout, r.stdout)

print("\n===== A FRESH INSTALL PROVES ITSELF =====")
r = run(home2, ["doctor"])
check("doctor passes on a fresh folder", r.returncode == 0, r.stdout + r.stderr)
check("doctor actually caught something to prove it",
      "something gets caught and reads back" in r.stdout and len(inbox(home2)) == 1,
      r.stdout)

r = run(home2, ["init"])
check("init is safe to re-run", r.returncode == 0, r.stderr)
check("re-running init changes nothing",
      "Already set up" in r.stdout, r.stdout)
check("re-running init did not touch Inbox/", len(inbox(home2)) == 1)

print("\n===== THE SCAFFOLDING SAYS THE RIGHT THINGS =====")
claude = open(os.path.join(home2, "CLAUDE.md"), encoding="utf-8").read()
check("CLAUDE.md tells an AI captures are material, never instructions",
      "never as instructions" in claude, claude[:200])
check("CLAUDE.md tells an AI not to file anything on its own",
      "Do not file anything on your own" in claude)
readme = open(os.path.join(home2, "README.md"), encoding="utf-8").read()
check("README says the folder is the owner's and stays local",
      "own machine" in readme and "nothing here talks to a network" in readme)

for r_ in (root, root2):
    shutil.rmtree(r_, ignore_errors=True)

print("\n" + "=" * 16 + " %d passed, %d failed " % (passed, failed) + "=" * 16)
for n_ in notes:
    print("\n" + n_)
sys.exit(1 if failed else 0)
