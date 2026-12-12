#!/usr/bin/env bash
# Install or refresh the Jarvis voice line on omarchy. Safe to rerun. Spends nothing.
#   services/voice/install.sh          from ~/code/worktrees/bamware-ai-main
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
state=$HOME/.local/state/bamware/voice
sdk_version=1.42.0
sdk_sha=58debba4303f307030fd329d4a8887c8d6bbb9b03edfb147a92be2402a7ff80a
mkdir -p "$state" "$HOME/.config/systemd/user"

# The ElevenLabs browser kit, pinned by version and checksum, served from this machine so the
# talk page never depends on a third-party CDN at call time.
if ! echo "$sdk_sha  $state/sdk.js" | sha256sum -c --status 2>/dev/null; then
  curl -fsSL -m 120 -o "$state/sdk.js.tmp" "https://unpkg.com/@elevenlabs/client@$sdk_version/dist/lib.iife.js"
  echo "$sdk_sha  $state/sdk.js.tmp" | sha256sum -c --status || { echo "voice: browser kit checksum mismatch, not installing it" >&2; rm -f "$state/sdk.js.tmp"; exit 1; }
  mv "$state/sdk.js.tmp" "$state/sdk.js"
  echo "voice: browser kit $sdk_version installed"
fi

cp "$here/bamware-voice.service" "$HOME/.config/systemd/user/"
systemctl --user daemon-reload
systemctl --user enable bamware-voice.service >/dev/null 2>&1 || true
systemctl --user restart bamware-voice.service
# Private HTTPS on the tailnet only (the microphone needs HTTPS). Never `tailscale funnel`.
tailscale serve --bg --https=8789 http://127.0.0.1:8789 >/dev/null
sleep 1
curl -fsS -m 5 http://127.0.0.1:8789/health >/dev/null && echo "voice: running, page at https://$(tailscale status --self --json | python3 -c 'import json,sys; print(json.load(sys.stdin)["Self"]["DNSName"].rstrip("."))'):8789/"
[[ -f $HOME/.config/bamware/elevenlabs.env ]] || echo "voice: no key yet. Put ELEVENLABS_API_KEY=... in ~/.config/bamware/elevenlabs.env (mode 600), then run setup_agent.py"
