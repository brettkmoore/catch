#!/usr/bin/env python3
"""
test_intake.py — run this before installing intake on any machine, and again
after any change to pad_intake.py or sources.json.

    cd Assets/intellectual-property/pad-system/intake && python3 test_intake.py

WHY THIS FILE EXISTS AND WHY HALF THE CASES ARE POSITIVE
    On 2026-08-11 a recipient gate on this machine was 17-for-17 on its test
    suite while being completely broken: a jq expression errored silently, so
    field detection never ran and every send was blocked, including legitimate
    ones. Twelve of the seventeen cases passed anyway, because they were all
    cases that expected a block, and a block is what a dead script produces.
    Only the five allow cases exposed it.

    "Any check on this machine that only tests the failure path proves
    nothing." So this suite tests that intake WRITES as much as it tests that
    intake REFUSES. A pad_intake.py that had lost the ability to write at all
    would pass a refusal-only suite perfectly.

WHAT IT DOES TO THE VAULT
    Nothing. Every case runs against a throwaway vault under /tmp built by
    this file. The real Inbox/ and the real intake-log.md are never opened.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT_NAME = "pad_intake.py"


def real_sources_text():
    """The sources.json this engine would actually run against.

    In an installed Catch it sits next to this file, written once by
    `catch init`. In the SHIPPED repo it does not exist yet, and this suite
    used to die on shutil.copy with a FileNotFoundError traceback rather than
    a test result -- which is what a tester who cloned the repo and ran the
    tests first saw. Found 2026-08-12.

    Falling back to catch.py's own template keeps one source of truth for the
    manifest instead of committing a second copy that can drift from it.
    """
    path = os.path.join(HERE, "sources.json")
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()
    sys.path.insert(0, HERE)
    try:
        import catch as _catch
    except ImportError:
        raise SystemExit(
            "no sources.json next to %s and no catch.py to generate one "
            "from. Run this suite from an installed Catch, or from the "
            "engine/ folder of the repo." % SCRIPT_NAME)
    return _catch.SOURCES_JSON

passed = 0
failed = 0
notes = []


def build_fake_vault():
    """A vault-shaped tree with the script at the depth it expects."""
    root = tempfile.mkdtemp(prefix="pad-intake-test-")
    vault = os.path.join(root, "VAULT")
    intake = os.path.join(vault, "Assets", "intellectual-property",
                          "pad-system", "intake")
    os.makedirs(intake)
    for d in ("Inbox", "People", "Assets", "Deals", "Decisions", "Archive"):
        os.makedirs(os.path.join(vault, d), exist_ok=True)
    with open(os.path.join(vault, "CLAUDE.md"), "w") as fh:
        fh.write("# fake vault for tests\n")
    shutil.copy(os.path.join(HERE, SCRIPT_NAME), intake)
    with open(os.path.join(intake, "sources.json"), "w") as fh:
        json.dump({"sources": {
            "mail": {"what": "test mail", "account": "test@example.com",
                     "min_expected": 100, "cadence_hours": 24},
            "nofloor": {"what": "no floor set", "account": "x",
                        "min_expected": None, "cadence_hours": 24},
        }}, fh)
    return root, vault, os.path.join(intake, SCRIPT_NAME)


def run(script, args, stdin=None):
    p = subprocess.run([sys.executable, script] + args,
                       input=stdin, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def check(desc, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print("PASS     %s" % desc)
    else:
        failed += 1
        print("**FAIL** %s" % desc)
        if detail:
            print("         %s" % detail)
            notes.append("%s: %s" % (desc, detail))


def main():
    root, vault, script = build_fake_vault()
    inbox = os.path.join(vault, "Inbox")
    log = os.path.join(vault, "Assets", "intellectual-property", "pad-system",
                       "intake-log.md")

    try:
        print("===== MUST WRITE  (the half a broken script would fail) =====")

        rc, out, err = run(script, ["write", "--source", "mail",
                                    "--slug", "hello", "--title", "Hello there",
                                    "--body-file", "-"],
                           stdin="This is a capture body.\n")
        wrote = out.strip()
        check("writes a capture and prints its path", rc == 0 and wrote,
              "rc=%s out=%r err=%r" % (rc, out, err))

        written_files = os.listdir(inbox)
        check("the file actually exists on disk", len(written_files) == 1,
              "inbox holds %r" % written_files)

        if written_files:
            body = open(os.path.join(inbox, written_files[0])).read()
            check("carries type: capture", "\ntype: capture\n" in body)
            check("carries status: unfiled", "\nstatus: unfiled\n" in body)
            check("carries the source", 'source: "mail"' in body)
            check("carries the body text", "This is a capture body." in body)
            check("filename is dated and sourced",
                  written_files[0].count("-") >= 4 and "mail" in written_files[0],
                  written_files[0])

        rc, out, _ = run(script, ["write", "--source", "mail", "--slug", "hello",
                                  "--title", "Hello there", "--body-file", "-"],
                         stdin="A second one, same slug.\n")
        check("a second capture with the same slug does not overwrite the first",
              rc == 0 and len(os.listdir(inbox)) == 2,
              "inbox holds %r" % os.listdir(inbox))

        rc, out, _ = run(script, ["write", "--source", "mail", "--slug", "named",
                                  "--mentions", "Becca Pitts", "Buddy Buck",
                                  "--body-file", "-"],
                         stdin="Names appear here.\n")
        f = [x for x in os.listdir(inbox) if "named" in x]
        blob = open(os.path.join(inbox, f[0])).read() if f else ""
        check("mentions are carried as unresolved raw strings",
              "mentions_unresolved:" in blob and "Becca Pitts" in blob)
        check("mentions are NOT written as a resolved person field",
              "people:" not in blob and "[[" not in blob,
              "a resolved link would mean intake read People/, which it must never do")

        print()
        print("===== MUST REFUSE =====")

        rc, out, err = run(script, ["write", "--source", "not-configured",
                                    "--slug", "x", "--body-file", "-"],
                           stdin="body\n")
        check("refuses a source not named in sources.json", rc == 4,
              "rc=%s err=%r" % (rc, err))

        rc, out, err = run(script, ["write", "--source", "mail", "--slug", "x",
                                    "--body-file", "-"], stdin="   \n\n")
        check("refuses an empty body", rc == 5, "rc=%s" % rc)

        rc, out, err = run(script, ["write", "--source", "mail",
                                    "--slug", "../../People/Becca-Pitts",
                                    "--body-file", "-"], stdin="escape attempt\n")
        escaped = os.path.exists(os.path.join(vault, "People", "Becca-Pitts.md"))
        check("a traversal in --slug cannot write into People/",
              not escaped and rc == 0,
              "slug is slugified before it is ever joined to a path; "
              "rc=%s escaped=%s" % (rc, escaped))

        rc, out, err = run(script, ["write", "--source", "mail",
                                    "--slug", "/etc/passwd", "--body-file", "-"],
                           stdin="absolute path attempt\n")
        check("an absolute path in --slug lands in Inbox/ or nowhere",
              all(os.path.realpath(os.path.join(inbox, x)).startswith(
                  os.path.realpath(inbox) + os.sep)
                  for x in os.listdir(inbox)))

        for d in ("People", "Deals", "Decisions"):
            check("nothing was written into %s/" % d,
                  os.listdir(os.path.join(vault, d)) == [],
                  "holds %r" % os.listdir(os.path.join(vault, d)))
        # Assets/ legitimately holds the script's own folder, so the assertion
        # there is that no MARKDOWN record appeared anywhere under it.
        stray = []
        for dirpath, _, files in os.walk(os.path.join(vault, "Assets")):
            for f in files:
                if f.endswith(".md"):
                    stray.append(os.path.join(dirpath, f))
        check("no record appeared anywhere under Assets/", stray == [],
              "found %r" % stray)

        print()
        print("===== REDACTION, BEFORE DISK =====")

        secrets = (
            "here is the key AKIAIOSFODNN7EXAMPLE and also\n"
            "password: hunter2hunter2\n"
            "ghp_abcdefghijklmnopqrstuvwxyz0123456789\n"
            "card 4111 1111 1111 1111\n"
            "ssn 123-45-6789\n"
        )
        rc, out, err = run(script, ["write", "--source", "mail",
                                    "--slug", "secrets", "--body-file", "-"],
                           stdin=secrets)
        sf = [x for x in os.listdir(inbox) if "secrets" in x]
        blob = open(os.path.join(inbox, sf[0])).read() if sf else ""
        check("AWS key never reaches disk", "AKIAIOSFODNN7EXAMPLE" not in blob)
        check("GitHub token never reaches disk", "ghp_abcdefghij" not in blob)
        check("password never reaches disk", "hunter2hunter2" not in blob)
        check("card number never reaches disk", "4111 1111 1111 1111" not in blob)
        check("SSN never reaches disk", "123-45-6789" not in blob)
        check("what was redacted is recorded in the file", "redacted:" in blob)
        check("what was redacted is said on stderr", "redacted" in err.lower(),
              "err=%r" % err)

        rc, out, err = run(script, ["write", "--source", "mail",
                                    "--slug", "phone", "--body-file", "-"],
                           stdin="call him on 253-576-8878 about the listing\n")
        pf = [x for x in os.listdir(inbox) if "phone" in x]
        blob = open(os.path.join(inbox, pf[0])).read() if pf else ""
        check("a phone number is NOT redacted as a card number",
              "253-576-8878" in blob,
              "the Luhn check is what stops every long digit string being eaten")

        print()
        print("===== THE LOG, WHICH IS THE HEARTBEAT =====")

        rc, out, err = run(script, ["log", "--source", "mail", "--found", "6",
                                    "--wrote", "6", "--in-source", "4295",
                                    "--watermark", "abc123"])
        check("a normal run logs ok", rc == 0 and " ok " in out, out)
        check("the log file was created", os.path.exists(log))

        rc, out, err = run(script, ["log", "--source", "mail", "--found", "0",
                                    "--wrote", "0", "--in-source", "4295",
                                    "--watermark", "abc123"])
        check("a run that ingested nothing still writes a line",
              rc == 0 and "found 0" in out, out)
        check("and it carries the in-source total beside the zero",
              "in_source 4295" in out,
              "'0 new' alone was the six-week failure; '0 new, 4295 in source' is fine")

        rc, out, err = run(script, ["log", "--source", "mail", "--found", "18",
                                    "--wrote", "18", "--in-source", "18",
                                    "--watermark", "z"])
        check("below the floor is a FAILURE, not a quiet run",
              rc == 6 and "floor" in out, "rc=%s out=%r" % (rc, out))

        rc, out, err = run(script, ["log", "--source", "mail", "--found", "5",
                                    "--wrote", "5", "--watermark", "z"])
        check("a floored source that reports no in-source total is a failure",
              rc == 6 and "failed" in out,
              "a run that cannot check its floor has not passed it; out=%r" % out)

        rc, out, err = run(script, ["log", "--source", "nofloor", "--found", "1",
                                    "--wrote", "1", "--watermark", "q"])
        check("a source with no floor set still logs ok", rc == 0, out)

        rc, out, err = run(script, ["log", "--source", "mail",
                                    "--status", "unreachable",
                                    "--note", "connector returned 401"])
        check("an unreachable source logs unreachable and exits non-zero",
              rc == 6 and "unreachable" in out, out)

        rc, out, err = run(script, ["watermark", "--source", "mail"])
        check("watermark comes back from the last good line",
              out.strip() == "z", "got %r" % out.strip())

        rc, out, err = run(script, ["watermark", "--source", "nofloor"])
        check("watermark for a source is not confused with another's",
              out.strip() == "q", "got %r" % out.strip())

        print()
        print("===== THE HEARTBEAT REPORT =====")

        rc, out, err = run(script, ["report"])
        check("report exits non-zero while a source is failing or stale",
              rc == 7, "rc=%s" % rc)
        check("report names each configured source", "mail" in out and "nofloor" in out)

        # A vault where nothing has ever run. The state that looks clean and
        # is not.
        root2, vault2, script2 = build_fake_vault()
        rc, out, err = run(script2, ["report"])
        check("a vault where intake has never run reports that loudly",
              rc == 7 and "NO RUN HAS EVER BEEN LOGGED" in out.upper(),
              "rc=%s out=%r" % (rc, out))
        shutil.rmtree(root2, ignore_errors=True)

        print()
        print("===== THE VAULT GUARD =====")

        root3 = tempfile.mkdtemp(prefix="pad-notavault-")
        notvault = os.path.join(root3, "VAULT")
        d = os.path.join(notvault, "Assets", "intellectual-property",
                         "pad-system", "intake")
        os.makedirs(d)
        shutil.copy(os.path.join(HERE, SCRIPT_NAME), d)
        with open(os.path.join(d, "sources.json"), "w",
                  encoding="utf-8") as fh:
            fh.write(real_sources_text())
        rc, out, err = run(os.path.join(d, SCRIPT_NAME),
                           ["write", "--source", "mail", "--slug", "x",
                            "--body-file", "-"], stdin="body\n")
        check("refuses to run anywhere that is not a PAD vault",
              rc == 1 and "not a PAD vault" in err, "rc=%s err=%r" % (rc, err))
        shutil.rmtree(root3, ignore_errors=True)

        print()
        print("===== THE REAL sources.json PARSES =====")
        real = json.loads(real_sources_text())
        check("the shipped sources.json parses", "sources" in real)
        for name, s in real["sources"].items():
            check("source '%s' names its account" % name, "account" in s)
            check("source '%s' states reachability explicitly" % name,
                  "reachable" in s,
                  "null is a legitimate answer; a missing field is not")

    finally:
        shutil.rmtree(root, ignore_errors=True)

    print()
    print("================ %d passed, %d failed ================"
          % (passed, failed))
    for n in notes:
        print("  " + n)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
