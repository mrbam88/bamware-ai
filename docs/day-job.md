# Day job: Pelago (since 2026-12-01)

Bilal works full-time as an **AI Product Engineer at Pelago**. First day:
Tuesday 2026-12-01. Bilal, 2026-12-03: "this my new life now." Bamware
continues around this job.

This file is the one home for day-job facts. Link here; do not copy values.

## Boundary: this repo is public

- Only public-web facts and Bilal's own basics go in this file.
- Nothing learned inside Pelago is written to this repo: no internal numbers,
  code, screenshots, coworker details, customer names or member (patient)
  data. Pelago is a healthcare company; privacy law (HIPAA) applies to it.
- docs/security.md still applies: no PII, no compensation, no credentials.

## The basics

| Fact | Value |
|---|---|
| Employer | Pelago (legal name Digital Therapeutics, Inc.; called Quit Genius until 2023) |
| Role | AI Product Engineer |
| Start date | 2026-12-01 |
| Where | New York. Hybrid: 3 days a week in the Manhattan office, per the public job post |
| Team shape | Engineering is split between London and New York |
| Website | https://www.pelagohealth.com |

## What Pelago does (public facts, checked 2026-12-03)

- A virtual clinic for behavioral health: substance use (tobacco, alcohol,
  opioids, cannabis, stimulants), mental health, and habits like gambling.
- Employers and health plans pay. Members pay nothing.
- Pelago says 100% of its fees depend on results.
- Founded in London in 2017 by three doctors. Y Combinator, winter 2018.
  About $151M raised; the last round was $58M in March 2024.
- 2026-09-22: launched its Behavioral Health Platform. Sona, a voice-first
  AI, is the first stop for every member, supervised by licensed clinicians.
- Atlas is its own clinical records system with AI built in.

## Tech Pelago has written about in public

- TypeScript and Node on serverless AWS (Lambda, DynamoDB, SNS, AppSync,
  Bedrock). Infrastructure as code with CDK.
- A React Native app appears in its public Claude Code write-up. Which app
  that is has not been confirmed.
- Tools: Linear (tickets), Amplitude (analytics), Maestro (mobile UI tests).
- Claude Code workflow: /spec, team review, /create_plan, /beads (a task
  map), /implement_plan, then a Maestro UI check.
- Archie: its open-source agent platform. Pelago says every employee gets a
  personal agent in Slack. It uses Composio for logins to outside tools.
- Engineering blog: https://pelagohealth.ai
- Public code: https://github.com/quitgenius

Same shape as Bamware: a React Native app, a TypeScript backend, and agents
in the build loop.

## Where the deeper context lives

- Claude Project "Pelago" (claude.ai), two docs: `pelago-foundation.md` (the
  job, first 30 days) and `pelago-deep-research.md` (full public-web research
  with sources, 2026-12-03). Other vendors' agents cannot read these.
- Private repo mrbam88/interviews: `prep/pelago-screen-prep.md`,
  `prep/pelago-onsite-prep.md`, `prep/pelago-sona-teardown.md` (interview
  prep kits).

## Open decisions (Bilal)

1. Is the job search closed? The job-search skills still read as active.
   Until he says, ask before starting any application.
2. Where should private Pelago notes live so non-Claude agents can read
   them: the private interviews repo or Notion?
3. May Bamware's own agents and accounts be used for Pelago work? Until he
   says, no: they do not touch Pelago systems, repos or accounts.

## Sources

- Job post: https://job-boards.greenhouse.io/pelago/jobs/5164093007
- Platform launch: https://www.pelagohealth.com/company/press-release/pelago-launches-behavioral-health-platform-uniting-substance-use-mental-health-and-behavioral-addiction-care/
- Funding: https://techcrunch.com/2024/03/28/yc-backed-pelago-a-virtual-clinic-for-addiction-treatment-raises-58m-series-c
- Y Combinator profile: https://www.ycombinator.com/companies/pelago
- Stack: https://aws.amazon.com/blogs/architecture/building-a-serverless-ai-assistant-at-pelago-concept-to-care-in-two-weeks/
- Claude Code workflow: https://github.com/quitgenius/ai-engineering/blob/main/blog-post-claude-code-sdlc.md
- Archie: https://github.com/quitgenius/archie and https://composio.dev/customers/pelago-health
