# Skills index

Every skill in this repo. Fetch any of them over plain HTTPS:

```
https://raw.githubusercontent.com/mrbam88/bamware-ai/main/skills/<name>/SKILL.md
```

## Job search (closed 2026-12-11, dormant)

Bilal has a full-time job. These skills are kept as a record and stay unused
until he reopens the search himself.

| Skill | Use it for |
|---|---|
| `bilal-profile` | **Start here for anything about Bilal.** Identity, links, what he wants, and a router to the rest. |
| `bilal-resume` | Resume content, work history, upload rules. Also `resume.txt` for paste-only sites. |
| `bilal-answers` | Every reusable form answer: authorization, salary, logistics, EEO, consents. Read before filling any form. |
| `bilal-cover-letter` | The send-ready letter and his binding voice rules. |
| `bilal-references` | Reference policy. Contact details are deliberately not in git. |
| `job-guardrails` | Which companies may be auto-applied to, which are hard-blocked. |
| `apply-to-job` | The application procedure, thin orchestration over the above. |
| `ats-playbooks` | Per-ATS quirks: Greenhouse, Lever, Ashby, Workday, SmartRecruiters, LinkedIn. |
| `form-verify` | Proving a web form is actually filled before submitting. |
| `take-home-assessment` | Timed take-home / case-study builds with Claude Code as pair: pre-clock setup, build order, design defaults graders reward, documentation standard, evals, README order, submission, presentation round. |

Interview prep is **docs, not skills** — study material, indexed at
[`docs/interview-prep/README.md`](../docs/interview-prep/README.md). Read that
index before writing any new prep doc; the bank is closed by default.

## Marketing

| Skill | Use it for |
|---|---|
| `bamware-marketing` | Shared marketing research, strategy and content workflow router. |

Start with [bamware-marketing](bamware-marketing/SKILL.md) for the project brief,
evidence standards and routing. Installed community workflows: customer-research,
competitor-profiling, content-strategy and social. Their real files and references
are under `.agents/skills/<name>/` (use those paths for raw GitHub access).
Source commit, license and hashes: `docs/marketing-skills-sources.json`.

## Engineering — organized by team role

Bilal is admin/master. Agents fill roles; the loop is:
groom → DEV builds → QA verifies → Bilal merges. See `board-ops` for the
status flow. Roles will grow (Architect, Product) as the team builds up.

### Product / grooming

| Skill | Use it for |
|---|---|
| `agent-ready-tickets` | Writing specs an agent can execute. The spec IS the prompt. |
| `definition-of-ready` | The grooming gate a ticket passes BEFORE it becomes Agent-ready. Catch problems in daylight. |
| `board-ops` | Board statuses, fields, the Dev-QA loop, gh commands. Tickets, never "cards". |
| `bamware-assistant` | The Discord bot in #bamware-bot: Bilal's Bamware personal assistant. Status, idea intake, "have an agent do X" → a groomed ticket, briefing follow-ups. Intake only; the repo and board are the record. |
| `bamware-smart-home` | Bilal's apartment: Govee lights (inventory, ids, scenes, colorblind-safe palette, `scripts/govee.sh` cloud, `scripts/govee_lan.py` LAN-direct from omarchy) the stereo (Spotify desktop on omarchy over MPRIS, reference volume), both TVs (`scripts/samsung_tv.py`, `scripts/roku_tv.py`) the Apple TV (`scripts/appletv.py`), and the daily vibes routine (`scripts/vibes.sh` + timers). Key on the MacBook and omarchy. |
| `bamware-scrum-master` | Shared durable delivery supervision: ownership, pickup, source reconciliation, review routing and completion evidence; no authority expansion. |
| `idea-capture` | Bilal spitballs an app or business idea → one `idea` ticket, quick or spike depth, no code or spend. Also listing, killing and promoting ideas. |
| `bamware-money` | Bamware as Bilal's personal accountant and financial adviser: where each number comes from (two bank feeds, statements, checking, email), what the role may never do (move money, apply, cancel), and how he wants money advice. Holds no figures; routes to the private Notion page and the private finance repo. |

### DEV

| Skill | Use it for |
|---|---|
| `agent-fanout` | Running parallel agents across repos (supervised, daytime). |
| `native-ios-workspace` | The Xcode workspace for the shared Swift packages. |
| `simulator-driving` | Driving the iOS simulator. |

### QA

| Skill | Use it for |
|---|---|
| `qa-engineer` | Verify PRs against gates + acceptance criteria with evidence; pass the ticket or file bug tickets back to DEV. |

### Release (Bilal-gated)

| Skill | Use it for |
|---|---|
| `baat-release` | Releasing the Baat mobile app. |
| `native-app-to-testflight` | Taking a new native SwiftUI app from concept through a processed, physically installed first TestFlight build. |
| `store-submission` | App Store submission. |

### Ops

| Skill | Use it for |
|---|---|
| `session-handoff` | Preserving durable context at the end of a session. |

## Meta

| Skill | Use it for |
|---|---|
| `bamware-context` | The vendor-account bootstrap pointer. Contains no facts. Exported to assistants that support account-level skills. |

## Third-party (vendored)

Installed with the vercel-labs `skills` CLI from the repo root (`npx skills add
<owner/repo> -s <name>`, remove with `npx skills remove <name>`). Real copies
live in `.agents/skills/`; `skills/<name>` (read by opencode) and
`.claude/skills/<name>` (read by Claude Code) are symlinks into it. Manifest:
`skills-lock.json` (source repo + hash per skill). They are not listed in the
tables above and `scripts/check-context.py` skips symlinked entries — upstream
prose is not ours to gate. Raw-HTTPS fetches of these paths do not resolve
symlinks, so vendor-hosted runtimes (Cowork) do not see them; only CLI runtimes do.

## Rules

- Each fact has exactly one home. Skills reference each other; they never copy values.
- This repo is the source of truth. A vendor-synced copy is a cache and may be stale.
- When you learn something durable, commit it here. Context that lives only in a chat is lost.
