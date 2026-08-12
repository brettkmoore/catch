#!/usr/bin/env python3
"""
pad_intake.py — the only thing in PAD that writes a capture.

WHAT THIS IS
    The write half of intake. A Claude session reads a named source through its
    own connector, then hands each item to this script. The session never uses
    Write or Edit for a capture. This script does it.

WHY IT IS A SCRIPT AND NOT A PARAGRAPH IN A SKILL
    intake-layer-design-2026-08-11.md, section 1: "An intake skill's only write
    operation is: create a new file under Inbox/. Stated in the skill as a
    capability rather than a prohibition, because a prohibition invites the
    exception that seems reasonable in the moment. The skill does not have the
    operation to abuse."

    A prose rule is a convention. This is the operation. There is no code path
    in this file that writes outside the two paths named below, and every write
    is checked against a realpath prefix immediately before it happens.

THE TWO WRITE PATHS, AND THERE ARE EXACTLY TWO
    1. Inbox/<name>.md          create-only, never overwrite, never edit
    2. .../pad-system/intake-log.md   append-only, one line per run

    Two, not one. The design says one verb one path; the run log is the second
    and it is named here rather than left implied, because an unnamed second
    write path is how the first rule stops being structural. It is enumerated
    by exact path, it is append-only, and it is not in a records folder.

    The watermark lives IN the log rather than in a third file, so there is no
    state file to go stale silently and the log is load-bearing rather than
    decorative.

WHAT IT NEVER DOES
    Never reads People/, Assets/, Deals/ or Decisions/. Not once, anywhere in
    this file. It cannot resolve a name, notice a deal, or decide a person
    already exists. It transcribes and it stamps.

IT ALSO NEVER DECLINES TO CAPTURE SOMETHING BECAUSE OF WHAT IT IS ABOUT
    Brett K Moore, 2026-08-12: "There should not be any restrictions on what can
    get recorded into it. I do not want any restrictions on what information can
    get recorded into PAD."

    And earlier the same day: "PAD is supposed to record anything... It's the
    output of content that gets checked against the PAD -- that's what needs the
    filter."

    THERE ARE NO RECORDING RESTRICTIONS. Capture takes everything.

    The Inbox/ rule in this file is about WHO CLASSIFIES, not about what may be
    known. A machine turned a four-minute voice memo into a file marked as a
    decision and three more files treated it as settled. So a person decides
    what a captured thing means. Nothing is withheld from them.

    There is no topic filter, no keyword filter and no sensitivity filter here,
    and none may be added. The one removal is a credential, it is a switch
    rather than a rule (see cmd_write), and it is defended there.

WHERE THIS SITS IN THE FOUR PARTS
    1. CAPTURE   this file. Takes everything in and holds it unclassified.
    2. RECORDS   People/, Assets/, Deals/, Decisions/. The ledger a human files
                 into. Written by sort-my-inbox, with a person answering.
    3. THE SCAN  system-check/pad_check.py. Audits the ledger against itself.
                 Writes nothing. Refuses nothing.
    4. OUTPUT    the write-for-my-* pack skills, and gates/pad-send-gate.sh.
                 THE ONLY PLACE ANYTHING IS EVER REFUSED.

    This file is part one. It refuses nothing about content, ever. If you are
    reading this because you want capture to skip something, the thing you want
    is part four.

    Never auto-discovers a source. sources.json names them. A source not named
    there is refused, which is the direct fix for the 2026-06-20 failure where
    an auto-discovered 18-row table stood in for a 4,295-row one for six weeks.

RUN
    python3 pad_intake.py sources
    python3 pad_intake.py watermark --source mail
    python3 pad_intake.py write --source mail --slug becca-reschedule \
        --title "Becca on moving Thursday" --captured-at 2026-08-12T05:23:00-07:00 \
        --item-id 19ff367528538c29 --body-file /tmp/body.md
    python3 pad_intake.py log --source mail --found 41 --wrote 6 \
        --watermark 19ff367528538c29 --status ok
    python3 pad_intake.py report
"""

import argparse
import datetime as _dt
import json
import os
import re
import sys

# --------------------------------------------------------------------------
# Roots. Resolved from this file's own location, never from cwd, never from an
# argument. A path that arrives from outside cannot move where this writes.
# --------------------------------------------------------------------------

_HERE = os.path.realpath(os.path.dirname(os.path.abspath(__file__)))


def _find_vault(start):
    """Walk UP until CLAUDE.md is found. Never a fixed number of levels.

    An earlier version counted four directories up, which is right in the
    author's own vault (Assets/intellectual-property/pad-system/intake/) and
    wrong in every client vault, where the install scaffolds Assets/pad-system/
    and the same file sits three levels down. A hard-coded depth would have
    resolved VAULT to Assets/ on a client machine and refused to run, or worse,
    resolved it somewhere that happened to hold a CLAUDE.md.
    """
    d = start
    while True:
        if os.path.isfile(os.path.join(d, "CLAUDE.md")) \
                and os.path.isdir(os.path.join(d, "Inbox")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            # No vault above us. Return the four-up guess so check_vault()
            # reports a clear "this is not a PAD vault" rather than silently
            # picking the filesystem root.
            return os.path.realpath(os.path.join(start, "..", "..", "..", ".."))
        d = parent


VAULT = _find_vault(_HERE)
INBOX = os.path.realpath(os.path.join(VAULT, "Inbox"))
LOG = os.path.realpath(os.path.join(_HERE, "..", "intake-log.md"))
SOURCES = os.path.join(_HERE, "sources.json")

RECORD_DIRS = ("People", "Assets", "Deals", "Decisions", "Archive")


def die(msg, code=1):
    sys.stderr.write("pad_intake: %s\n" % msg)
    sys.exit(code)


def check_vault():
    """Refuse to run anywhere that is not a PAD vault."""
    if not os.path.isfile(os.path.join(VAULT, "CLAUDE.md")):
        die("no CLAUDE.md at %s. This is not a PAD vault and nothing will be "
            "written." % VAULT)
    if not os.path.isdir(INBOX):
        die("no Inbox/ at %s. Intake writes nowhere else, so there is nowhere "
            "to write." % INBOX)


def assert_inside_inbox(path):
    """The structural check. Called immediately before every capture write."""
    rp = os.path.realpath(path)
    if not (rp == INBOX or rp.startswith(INBOX + os.sep)):
        die("REFUSED: %s is outside Inbox/. Intake writes to Inbox/ and to the "
            "run log, and to nothing else, ever." % rp, code=3)
    # Belt and braces: name the four record folders explicitly, so a symlink
    # or a mount that made Inbox/ resolve into one of them is caught by name
    # as well as by prefix.
    rel = os.path.relpath(rp, VAULT)
    first = rel.split(os.sep)[0]
    if first in RECORD_DIRS:
        die("REFUSED: %s resolves into %s/. Intake never writes a record."
            % (rp, first), code=3)


def assert_is_log(path):
    rp = os.path.realpath(path)
    if rp != LOG:
        die("REFUSED: run log path is %s, expected %s." % (rp, LOG), code=3)


# --------------------------------------------------------------------------
# Sources. Named, never discovered.
# --------------------------------------------------------------------------

def load_sources():
    if not os.path.isfile(SOURCES):
        die("no sources.json at %s. Intake never auto-discovers a source, so "
            "with no manifest there is nothing it may read." % SOURCES)
    with open(SOURCES, "r", encoding="utf-8") as fh:
        try:
            data = json.load(fh)
        except ValueError as exc:
            die("sources.json will not parse: %s" % exc)
    srcs = data.get("sources")
    if not isinstance(srcs, dict) or not srcs:
        die("sources.json carries no sources.")
    return srcs


def require_source(name):
    srcs = load_sources()
    if name not in srcs:
        die("source '%s' is not named in sources.json. Configured: %s. "
            "Intake refuses a source nobody named."
            % (name, ", ".join(sorted(srcs))), code=4)
    return srcs[name]


# --------------------------------------------------------------------------
# Redaction. CLAUDE.md hard limit: no secret is ever filed, and what was
# redacted is said out loud. This runs before anything touches disk.
# --------------------------------------------------------------------------

_SECRET_PATTERNS = [
    ("AWS access key id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
    ("Stripe key", re.compile(r"\b[sr]k_(?:live|test)_[A-Za-z0-9]{16,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("private key block", re.compile(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----")),
    ("bearer token", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-]{20,}")),
    ("US social security number", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    # Anchored on a digit at BOTH ends. The earlier form was
    # r"\b(?:\d[ -]?){13,19}\b", which put the optional separator inside the
    # repeated group, so the final repetition could swallow the space AFTER
    # the number: "invoice 4012888888881881 paid" came back as
    # "invoice [REDACTED: payment card number]paid", two words glued together.
    # Found 2026-08-12 by reading a redacted capture back off disk. Catch
    # promises faithful capture, so a redaction that damages the text around
    # it is a fidelity bug and not a cosmetic one.
    ("payment card number", re.compile(r"\b\d(?:[ -]?\d){12,18}\b")),
    # The value has to look like a credential rather than like a word.
    # The earlier form accepted any \S{6,}, which turned the ordinary English
    # sentence "my secret: keeping it to myself" into
    # "my [REDACTED: password assignment] it to myself" -- it deleted a word
    # the person wrote. For a tool whose whole promise is that it keeps what
    # you hand it, quietly eating prose is worse than the miss it prevents.
    #
    # KNOWN AND ACCEPTED MISS: a passphrase that is purely alphabetic and
    # under 20 characters ("secret: correcthorse") is not caught. Real
    # credentials essentially always carry a digit. This is a deliberate
    # trade, stated here rather than discovered later.
    ("password assignment", re.compile(
        r"(?i)\b(?:password|passwd|pwd|api[_-]?key|secret|token)"
        r"\s*[:=]\s*(?:(?=\S*\d)\S{6,}|\S{20,})")),
]


def _luhn(digits):
    total, alt = 0, False
    for ch in reversed(digits):
        d = ord(ch) - 48
        if alt:
            d *= 2
            if d > 9:
                d -= 9
        total += d
        alt = not alt
    return total % 10 == 0


def redact(text):
    """Return (clean_text, [what was redacted]). Never raises on odd input."""
    found = []
    out = text
    for label, pat in _SECRET_PATTERNS:
        def _sub(m, label=label):
            hit = m.group(0)
            if label == "payment card number":
                digits = re.sub(r"\D", "", hit)
                if not (13 <= len(digits) <= 19 and _luhn(digits)):
                    return hit
                # A run of one repeated digit passes Luhn when the sum lands
                # on a multiple of ten -- seventeen zeros did, and got filed
                # as a card number on 2026-08-12. No card looks like that,
                # and a reference number or a padded field often does.
                if len(set(digits)) < 2:
                    return hit
            found.append(label)
            return "[REDACTED: %s]" % label
        out = pat.sub(_sub, out)
    # Stable, de-duplicated, counted.
    counts = {}
    for f in found:
        counts[f] = counts.get(f, 0) + 1
    summary = ["%s x%d" % (k, v) if v > 1 else k
               for k, v in sorted(counts.items())]
    return out, summary


# --------------------------------------------------------------------------
# Filenames
# --------------------------------------------------------------------------

def slugify(s, limit=48):
    s = (s or "").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    s = re.sub(r"-{2,}", "-", s)
    return s[:limit].strip("-") or "untitled"


def yaml_escape(s):
    s = (s or "").replace("\\", "\\\\").replace('"', '\\"')
    s = s.replace("\n", " ").replace("\r", " ")
    return s


# --------------------------------------------------------------------------
# write
# --------------------------------------------------------------------------

def cmd_write(args):
    check_vault()
    src = require_source(args.source)

    if args.body_file:
        if args.body_file == "-":
            body = sys.stdin.read()
        else:
            with open(args.body_file, "r", encoding="utf-8", errors="replace") as fh:
                body = fh.read()
    else:
        body = sys.stdin.read()

    if not body.strip():
        die("nothing to capture: the body is empty. A capture file with no "
            "content is noise in the one folder a person has to read.", code=5)

    # THE ONLY THING INTAKE EVER REMOVES, AND IT IS NOT A CONTENT FILTER.
    #
    # Brett K Moore, 2026-08-12: "There should not be any restrictions on what
    # can get recorded into it. I do not want any restrictions on what
    # information can get recorded into PAD." That is absolute and it governs.
    # There is no subject filter, no keyword filter and no sensitivity filter
    # anywhere in this file, and none may be added. A record about a pet, a
    # health detail, a family matter or a hard conversation is a record.
    #
    # This one removal is CLAUDE.md's own hard limit, which is about
    # CREDENTIALS rather than about subject matter: "No secrets, ever. No
    # passwords, keys, tokens, account numbers or government identifiers. If
    # one appears in material being filed, redact it, file the rest, and say
    # what you redacted." It files the rest and says what it took.
    #
    # Those two instructions are both the owner's and they are not obviously
    # in agreement, so this is a SWITCH rather than a decision made quietly in
    # code. Set "redact_credentials": false on a source to turn it off and
    # capture the material exactly as it arrived.
    # The title and the slug go through redaction too, and this is not
    # belt-and-braces. Added 2026-08-12 after test_catch.py caught it: a
    # capture whose FIRST LINE held a Stripe key had the key redacted out of
    # the body and then written back into `source_title`, into the H1, and
    # into the FILENAME, because the caller derives a title from the first
    # line. The body was clean and the secret was in the folder listing.
    #
    # A mail subject or a meeting title can carry one the same way. Redaction
    # belongs on everything this file puts on disk, rather than on the field
    # that happened to be thought about first.
    title = args.title
    slug_in = args.slug
    if src.get("redact_credentials", True):
        body, redacted = redact(body)
        if title:
            title, _t = redact(title)
            redacted += _t
        if slug_in:
            slug_in, _s = redact(slug_in)
            redacted += _s
        seen = set()
        redacted = [r for r in redacted if not (r in seen or seen.add(r))]
    else:
        redacted = []

    captured = args.captured_at or _dt.datetime.now().astimezone().isoformat(
        timespec="seconds")
    # Stamp order in the filename is the capture instant, so the folder sorts
    # by when it arrived rather than by when anyone got round to it.
    try:
        stamp_dt = _dt.datetime.fromisoformat(captured)
    except ValueError:
        die("--captured-at %r is not an ISO 8601 timestamp." % captured, code=5)
    stamp = stamp_dt.strftime("%Y-%m-%d-%H%M")

    slug = slugify(slug_in or title)
    base = "%s-%s-%s" % (stamp, slugify(args.source, 24), slug)

    path = os.path.join(INBOX, base + ".md")
    n = 1
    while os.path.exists(path):
        n += 1
        path = os.path.join(INBOX, "%s-%d.md" % (base, n))

    assert_inside_inbox(path)

    fm = [
        "---",
        "type: capture",
        'source: "%s"' % yaml_escape(args.source),
        "captured: %s" % captured,
        "status: unfiled",
        # What was actually put on disk, so a later reader never mistakes a
        # snippet for the whole thing.
        'fidelity: "%s"' % yaml_escape(src.get("fidelity", "full")),
        'source_account: "%s"' % yaml_escape(src.get("account", "[unknown]")),
    ]
    if args.item_id:
        fm.append('source_id: "%s"' % yaml_escape(args.item_id))
    if title:
        fm.append('source_title: "%s"' % yaml_escape(title))
    if args.mentions:
        # Raw strings lifted from the source. NOT resolved against People/.
        # This is the narrow reading of conflict 1 in the Russ amendment: a tag
        # may be carried as it was written, never matched to a person file.
        # Intake does not read People/ and so cannot know whether these are
        # anyone at all.
        fm.append("mentions_unresolved:")
        for m in args.mentions:
            fm.append('  - "%s"' % yaml_escape(m))
    if redacted:
        fm.append("redacted:")
        for r in redacted:
            fm.append('  - "%s"' % yaml_escape(r))
    fm.append("---")

    header = "\n".join(fm) + "\n\n"
    if title:
        header += "# %s\n\n" % title.strip()

    # 'x' mode. Create only. This process has no code that opens a capture
    # file for writing any other way.
    with open(path, "x", encoding="utf-8") as fh:
        fh.write(header + body.rstrip() + "\n")

    rel = os.path.relpath(path, VAULT)
    print(rel)
    if redacted:
        sys.stderr.write("redacted before writing: %s\n" % ", ".join(redacted))
    return 0


# --------------------------------------------------------------------------
# log — the heartbeat
# --------------------------------------------------------------------------

LOG_HEADER = """---
type: log
updated: %s
---

# Intake log

**Append-only. One line per source per run, including runs that wrote nothing
and runs that failed.** Written by `intake/pad_intake.py`. Nothing else appends
here and nothing ever edits a line already written.

**A run that ingested nothing writes a line. A run that could not reach its
source writes a line saying unreachable.** `0 new` on its own was the
2026-06-20 failure: twelve clean exits over six weeks against the wrong table.
`found` is what the source held, `wrote` is what landed in `Inbox/`, and the
pair is what makes a wrong source visible.

**The absence of a line is the other failure and no line can report it.**
Thirty-one days passed with no run at all and nothing said so. So the reader
carries that half: `catch-me-up`, `sort-my-inbox` and `check-my-system` each
read the last line here before they read anything else, and say the intake is
stale before they say anything about the work.

```
ISO-8601   source   status   found N   wrote N   in_source N   watermark W   note
```

**`found` is items inside the sweep window. `in_source` is what the source
holds in total, unfiltered. The floor in `sources.json` is checked against
`in_source`.** A floor on new items would never have caught 2026-06-20:
`0 new` was true and correct every night for six weeks while the pipeline read
an 18-row table and the real one held 4,295. A floor on the size of the thing
being read catches that on the first run.

"""


def _ensure_log():
    assert_is_log(LOG)
    if not os.path.exists(LOG):
        with open(LOG, "x", encoding="utf-8") as fh:
            fh.write(LOG_HEADER % _dt.date.today().isoformat())


def cmd_log(args):
    check_vault()
    require_source(args.source)
    _ensure_log()

    ts = args.at or _dt.datetime.now().astimezone().isoformat(timespec="seconds")
    src = require_source(args.source)
    floor = src.get("min_expected")

    status = args.status
    note = args.note or ""

    # The floor is on in_source, not on found. This is the exact shape of the
    # 2026-06-20 failure: `found 0` was true and normal every single night,
    # while the source the pipeline was pointed at held 18 rows and the real
    # one held 4,295. A floor on new items would never have fired. A floor on
    # the size of the thing being read fires on the first run.
    if status == "ok" and floor is not None:
        if args.in_source is None:
            status = "failed"
            note = (note + " " if note else "") + (
                "sources.json sets a floor of %d and this run reported no "
                "in-source total, so the floor could not be applied. A run "
                "that cannot check its floor has not passed it." % floor)
        elif args.in_source < floor:
            status = "floor"
            note = (note + " " if note else "") + (
                "in source %d, below the floor of %d set in sources.json. "
                "Reported as a failure, not as a quiet run."
                % (args.in_source, floor))

    line = ("%-25s  %-16s  %-11s  found %-7s wrote %-7s in_source %-9s "
            "watermark %-24s %s\n") % (
        ts,
        args.source,
        status,
        "-" if args.found is None else args.found,
        "-" if args.wrote is None else args.wrote,
        "-" if args.in_source is None else args.in_source,
        args.watermark or "-",
        note.strip(),
    )
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(line.rstrip() + "\n")
    print(line.rstrip())
    if status in ("failed", "unreachable", "floor"):
        return 6
    return 0


_LINE = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2}T\S+)\s+"
    r"(?P<source>\S+)\s+"
    r"(?P<status>\S+)\s+"
    r"found\s+(?P<found>\S+)\s+"
    r"wrote\s+(?P<wrote>\S+)\s+"
    r"in_source\s+(?P<in_source>\S+)\s+"
    r"watermark\s+(?P<wm>\S+)"
    r"(?:\s+(?P<note>.*))?$"
)


def read_log():
    if not os.path.exists(LOG):
        return []
    rows = []
    with open(LOG, "r", encoding="utf-8") as fh:
        for raw in fh:
            m = _LINE.match(raw.strip())
            if m:
                rows.append(m.groupdict())
    return rows


def cmd_watermark(args):
    check_vault()
    require_source(args.source)
    for row in reversed(read_log()):
        if row["source"] == args.source and row["status"] in ("ok", "floor"):
            print(row["wm"])
            return 0
    print("NONE")
    return 0


def _parse_ts(s):
    try:
        return _dt.datetime.fromisoformat(s)
    except ValueError:
        return None


def cmd_report(args):
    check_vault()
    srcs = load_sources()
    rows = read_log()
    now = _dt.datetime.now().astimezone()

    print("Intake heartbeat, read %s" % now.isoformat(timespec="seconds"))
    print("Log: %s" % os.path.relpath(LOG, VAULT))
    print("")

    if not rows:
        print("NO RUN HAS EVER BEEN LOGGED.")
        print("")
        print("This is not a clean state. It is the state where nothing has")
        print("run, and it looks the same from the outside as a system that is")
        print("working. Run intake once by hand before trusting anything that")
        print("reads this file.")
        return 7

    stale = 0
    for name in sorted(srcs):
        cad = srcs[name].get("cadence_hours", 24)
        mine = [r for r in rows if r["source"] == name]
        if not mine:
            print("  %-16s NEVER RUN" % name)
            stale += 1
            continue
        last = mine[-1]
        ts = _parse_ts(last["ts"])
        age = "unknown"
        overdue = False
        if ts:
            hours = (now - ts).total_seconds() / 3600.0
            age = "%.1fh ago" % hours
            overdue = hours > cad
        flag = "  STALE, cadence is %sh" % cad if overdue else ""
        if overdue:
            stale += 1
        if last["status"] not in ("ok",):
            flag += "  LAST RUN: %s" % last["status"]
            if last["status"] != "ok":
                stale += 1
        print("  %-16s %-11s found %-6s wrote %-6s in source %-8s %s%s"
              % (name, last["status"], last["found"], last["wrote"],
                 last["in_source"], age, flag))

    print("")
    if stale:
        print("%d source(s) are stale, failed, or have never run. Say this "
              "before saying anything about the work." % stale)
        return 7
    print("All configured sources ran inside their cadence.")
    return 0


def cmd_sources(args):
    check_vault()
    srcs = load_sources()
    print("Sources named in %s. Intake reads these and nothing else."
          % os.path.relpath(SOURCES, VAULT))
    print("")
    for name in sorted(srcs):
        s = srcs[name]
        print("  %-16s %s" % (name, s.get("what", "[unknown]")))
        print("  %-16s account: %s" % ("", s.get("account", "[unknown]")))
        print("  %-16s floor: %s   cadence: %sh"
              % ("", s.get("min_expected", "none set"),
                 s.get("cadence_hours", 24)))
        if s.get("reachable") is False:
            print("  %-16s NOT REACHABLE: %s"
                  % ("", s.get("unreachable_because", "[unknown]")))
        print("")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="pad_intake.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    w = sub.add_parser("write", help="write one capture into Inbox/")
    w.add_argument("--source", required=True)
    w.add_argument("--slug")
    w.add_argument("--title")
    w.add_argument("--item-id", help="the source's own id for this item")
    w.add_argument("--captured-at", help="ISO 8601; defaults to now")
    w.add_argument("--mentions", nargs="*",
                   help="raw name strings lifted from the source. NOT resolved "
                        "against People/ and never treated as a person")
    w.add_argument("--body-file", help="file holding the body, or - for stdin")
    w.set_defaults(fn=cmd_write)

    lg = sub.add_parser("log", help="append one line to the intake log")
    lg.add_argument("--source", required=True)
    lg.add_argument("--found", type=int,
                    help="items the source returned inside the sweep window")
    lg.add_argument("--wrote", type=int,
                    help="capture files actually created in Inbox/")
    lg.add_argument("--in-source", type=int,
                    help="total the source holds, unfiltered. The floor is "
                         "checked against THIS, not against --found")
    lg.add_argument("--watermark")
    lg.add_argument("--status", default="ok",
                    choices=["ok", "failed", "unreachable", "floor"])
    lg.add_argument("--note")
    lg.add_argument("--at")
    lg.set_defaults(fn=cmd_log)

    wm = sub.add_parser("watermark", help="last successful watermark for a source")
    wm.add_argument("--source", required=True)
    wm.set_defaults(fn=cmd_watermark)

    rp = sub.add_parser("report", help="heartbeat: when each source last ran")
    rp.set_defaults(fn=cmd_report)

    sc = sub.add_parser("sources", help="what intake is configured to read")
    sc.set_defaults(fn=cmd_sources)

    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
