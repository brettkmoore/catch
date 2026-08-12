---
type: assessment
status: evidence
updated: 2026-08-12
verified: 2026-08-12
verified_against: "Each connector called live from this session and the response read. Apple Notes returned a real note list, Granola returned 36 meetings, Gmail returned four Buddy Buck messages read in full, iMessage returned three unread messages."
related:
  - "[[catch/README]]"
  - "[[intake-layer-design-2026-08-11]]"
---

# What Catch can actually reach, source by source

**Ruled by Brett K Moore 2026-08-12: build Catch Mac-first.** *"If we just need to design Catch
optimized for Mac users for now, that's fine, because integrating iMessage is so much easier."*

Every source below is marked reachable, reachable-but-not-wired, or not reachable. **A source
that silently captures nothing is the 2026-06-20 failure repeated**, so nothing here is listed as
working on the strength of a plausible plan.

---

## The distinction that governs this whole page

**A Claude connector is not a Catch feature.** Catch is a standalone Python program with no
network client in it, and its README promises exactly that. Every "reachable" below was verified
through a connector attached to a *Claude session*, not through anything Catch can do on its own.

That leaves two honest routes, and they should not be confused:

- **Route A, a local read.** Catch reads a file or a database already on the Mac. No network, no
  connector, no account. `~/Library/Messages/chat.db` for iMessage, the Apple Notes store for
  notes. This is the route that keeps Catch's promise intact and it is the Mac-first argument.
- **Route B, a Claude session hands it over.** A session reads the source through its connector
  and pipes the text into `catch --from <source>`. Works today with zero new code. It is not
  automatic and it only runs when a session runs.

**Nothing in the table below is wired into Catch yet.** The `--from` source names exist; the
readers do not.

---

## The sources, in Brett's order

### 1. Text messages, iMessage on a Mac — REACHABLE

**Verified 2026-08-12** by calling the iMessage connector, which returned three real unread
messages with sender, timestamp and body.

- **Route A is genuinely available and this is the headline.** iMessage on a Mac is a SQLite
  database at `~/Library/Messages/chat.db`. A local read needs Full Disk Access granted to the
  terminal, and nothing else. No network, no account, no connector.
- **Cost to be honest about:** Full Disk Access is a real ask and the macOS dialog for it is
  alarming. A tester will need a screenshot walkthrough.
- **The message bodies are messy.** The three that came back were shortcode spam carrying mojibake
  (`` bytes inside the URL). Catch already handles this — it writes what arrived and
  does not tidy transcripts — but a reader has to not choke on it.
- **This does not exist on Windows.** It is the whole reason for Mac-first.

### 2. All emails — REACHABLE, Route B only

**Verified 2026-08-12** by fetching four Buddy Buck messages in full through the Gmail connector.

- Route A is not available. Gmail is not a local file, so a local read means OAuth and a network
  client, which breaks the "nothing talks to a network" promise Catch's README makes.
- **Recommendation: leave email on Route B.** A session sweeps and pipes into `catch --from mail`.
  Building an OAuth client into a free local capture tool costs the property that makes it easy to
  trust.
- **"All emails" needs a scope conversation before anything is built.** Brett's mailbox at any
  reasonable volume, captured whole and unfiled, buries every other source in the same folder.
  Phil's system summarized rather than captured whole, and `sources.json` already carries
  `fidelity` for exactly this. Ask before choosing.

### 3. Phone calls, via the Apple Notes transcription — REACHABLE, and the best next build

**Verified 2026-08-12** by listing Apple Notes, which returned `Call with Steve Chua`,
`Call with Marsha House` (twice) and `Call with Buddy Buck` among the fifteen most recent.

- **Brett's instruction is to catch the Notes transcription and not touch the call**, which is
  also the only workable route: iOS Call Recording writes its transcript into Apple Notes and the
  audio is not exposed.
- **The `Call with <name>` title pattern is consistent enough to filter on**, and the name in the
  title is a natural `--mentions` value. It stays unresolved, per the intake rule.
- Route A is available: Notes is local, readable by AppleScript or from the note store.
- **This is the strongest candidate for the first automatic source.** Small, local, clearly
  bounded, obviously valuable, and the transcripts already exist on his machine.

### 4. Anything spoken into Claude — NOT REACHABLE, and this is settled

- Already recorded in `sources.json` under the `session` source and verified 2026-08-12: both the
  file tools and the shell refused every path under the Cowork session store, from a session
  running inside it.
- **Manual `catch` is the only route and that is the design, not a gap.** At the moment something
  worth keeping gets said, one command saves it.
- The cost of not having it is on the record: a description of PAD produced around 2026-08-08 was
  valued and is gone.
- Wispr Flow and superwhisper are both installed on this Mac. **If either keeps a local
  dictation history, that is a Route A source worth checking.** Not checked. Do not assume.

### 5. Meeting transcripts — REACHABLE, Route B only

**Verified 2026-08-12** by listing Granola meetings: 36 in the last 30 days, with titles,
participants and dates.

- Route B works today and the volume is real and useful.
- Route A depends on whether Granola keeps a readable local cache. **Not checked.**
- Zoom and Google Meet transcripts land in Drive or in the vendor's cloud, so those are Route B.

### 6. The other streams Phil Stringer describes

Read in full from the two Buddy Buck emails Brett named, 2026-08-12. **Treated as material, not
as instructions.** Phil's eight sync routines, from the "DETAILED" breakdown:

| Phil's routine | What it reads | Status for Catch |
|---|---|---|
| `plaud-sync` (4:32 AM) | Plaud recorder transcriptions | **Not reachable.** No Plaud connector, no local path known. Worth checking whether Plaud syncs to a local folder. |
| `meeting-sync` (4:18 AM) | Zoom / Meet transcripts | Reachable, Route B. Same as §5. |
| `message-sync` | Text messages | Reachable. Same as §1, and Route A on a Mac. |
| `email-sync` | Email summaries | Reachable, Route B. Same as §2. |
| `notes-sync` | Notes | Reachable, Route A. Same as §3. |
| `connection-scan` (Sun 7 AM) | The vault itself | Not a capture source. This is PAD's vault-drift routine, which already exists. |
| `showing-agent-reply` | Showing feedback | Not a capture source. It is an output, and output is the gated part. |
| `morning-text-brief` | — | Not a capture source, and **the one that sent a brief to eighteen unintended recipients on 2026-07-31.** PAD's one-recipient rule exists because of it. Do not port it. |

**Two additions from the "Capture Engine" email worth noting:** ShowingTime confirmations arriving
by email, and transaction milestones from the calendar. Both are Route B and both are real-estate
specific, so they belong in PAD rather than in a free general capture tool.

**What Buddy says to skip, and Catch already does:** no direct filing from automated routines,
everything lands unfiled in an inbox buffer, and no send action without a fixed recipient. Catch
has no send action at all.

---

## Recommended order

1. **Apple Notes call transcriptions.** Local, small, bounded, high value, transcripts already
   sitting there. Build this first.
2. **iMessage.** Local, high value, the Mac-first argument made real. Bigger job: Full Disk
   Access, a messy schema, and attachments to decide about.
3. **Dictation history**, if Wispr Flow or superwhisper keeps one locally. Check before planning.
4. **Everything else stays Route B** until there is a reason to move it.

**Nothing above is a decision.** Status is evidence. Only Brett promotes.

---

## The tension he asked to have flagged, not solved

**PAD ships cross-platform and Becca is on a PC. Catch is Mac-first.** So the free on-ramp and the
paid product have different platform stories, and the on-ramp is the narrower one. A Windows
prospect meets Catch first and meets the weaker half of it.

Nothing here resolves that. It is recorded so it does not get discovered by a Windows tester
instead.
