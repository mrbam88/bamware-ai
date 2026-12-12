# Jarvis voice line

Talk to Bamware out loud. Primer and decisions (2026-12-11):
https://claude.ai/artifact/WMgu1SRUb2J4eFZvcTrGv7

**Shape: fast talker, slow thinker.** ElevenLabs Agents does the audio and runs
a fast model that answers in about a second. That model has two tools, and the
talk page on Bilal's phone runs both by calling this server over the tailnet:

| Tool | What it does | Speed |
|---|---|---|
| `apartment` | one action from the `scripts/buttons.py` whitelist (lights, music, TV) | under a second |
| `ask_bamware` | starts the read-only agent in the repo checkout, returns at once | answer in up to 2 minutes |

The page polls `/jobs` and hands each finished answer to the talker, which
reads it out. If the page is closed by then, the answer is posted to Discord.

Nothing is exposed to the internet: the server listens on 127.0.0.1:8789 behind
`tailscale serve` (tailnet only), and the ElevenLabs key stays on the server.
The page only ever receives a short-lived token for one call.

## Money guard

The line is billed per connected minute. `voice.py` keeps its own count in
`~/.local/state/bamware/voice/sessions.jsonl` and refuses to open the line past
`VOICE_MONTHLY_MINUTES` (default 15, the free allowance). A call that never
reports its end counts at full length. The agent hangs up after 40 seconds of
quiet and at 5 minutes. Raising the cap is Bilal's decision (company Rule #1).

## Files

- `voice.py` server (stdlib only) · `talk.html` the page · `setup_agent.py`
  creates or updates the ElevenLabs agent and its tools
- `install.sh` pinned browser kit, systemd unit, tailnet HTTPS · `test_voice.py`

## Install on omarchy

```
cd ~/code/worktrees/bamware-ai-main && services/voice/install.sh
# once: ELEVENLABS_API_KEY=... in ~/.config/bamware/elevenlabs.env (mode 600)
python3 services/voice/setup_agent.py
systemctl --user restart bamware-voice
```

Page: `https://omarchy.<tailnet>.ts.net:8789/` (add to the phone home screen).

## Check it

```
python3 -m unittest discover -s services/voice      # from the repo root
curl -s localhost:8789/usage                         # minutes this month, days used of the last 14
tail ~/.local/state/bamware/voice/voice.log
python3 services/voice/setup_agent.py --print        # the exact agent request, changes nothing
```

## Keep-or-shelve rule (Bilal, 2026-12-11)

Used on 10 of the first 14 days: buy the small plan and keep building. If not,
shelve voice again. `/usage` reports the count. The earlier push-to-talk trial
(`scripts/ask.py`, 2026-10-31) logged 2 requests in 14 days.

## Sources

Built only from the public ElevenLabs documentation: agents create and update,
tools create, client tools, conversation token and signed URL, and the
`@elevenlabs/client` browser kit (pinned to 1.42.0 by checksum).
