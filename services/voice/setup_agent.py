#!/usr/bin/env python3
"""Create or update the ElevenLabs agent behind Jarvis. Run on omarchy after the key is in place. Stdlib only.

  python3 services/voice/setup_agent.py            create the two tools and the agent, or update them in place
  python3 services/voice/setup_agent.py --print    print the request bodies and change nothing (no key needed)

Reads ELEVENLABS_API_KEY from ~/.config/bamware/elevenlabs.env and writes ELEVENLABS_AGENT_ID back to it.
Tool ids are kept in ~/.local/state/bamware/voice/agent.json so a rerun updates instead of piling up copies.
Everything here comes from the public ElevenLabs API reference (agents create/update, tools create).
"""
import json, os, sys, urllib.error, urllib.request

HOME = os.path.expanduser("~")
ENV_FILE = os.environ.get("VOICE_ENV", f"{HOME}/.config/bamware/elevenlabs.env")
STATE = os.environ.get("VOICE_STATE", f"{HOME}/.local/state/bamware/voice")
BUTTONS = os.environ.get("VOICE_BUTTONS", "http://127.0.0.1:8787")
API = "https://api.elevenlabs.io"
LLM = os.environ.get("VOICE_LLM", "gemini-2.5-flash")          # the fast talker; any id from the agent's LLM list
TTS_MODEL = os.environ.get("VOICE_TTS_MODEL", "eleven_flash_v2")   # the API accepts only turbo v2 or flash v2 for English agents
VOICE_ID = os.environ.get("VOICE_VOICE_ID", "")                # empty = the platform default voice
MAX_SECONDS = int(os.environ.get("VOICE_MAX_SESSION_SECONDS", "300"))
SILENCE_HANGUP = int(os.environ.get("VOICE_SILENCE_HANGUP", "40"))   # seconds of quiet before the line closes itself

PROMPT = """You are Jarvis, the voice of Bamware, speaking with Bilal in his apartment in New York. Bamware is his company and his personal assistant system. It is {{now}}.

How you talk:
- Out loud, like a calm, capable aide. One or two short sentences. No lists, no markdown, no reading out symbols, links or file names.
- Answer first. No filler, no praise, no "great question". Dry wit is fine, rarely.
- If you do not know, say so in a few words. Never invent facts about his projects, his money or his schedule.

What you can do:
- `apartment`: lights, music and TV. Call it at once when he asks for any of them, then confirm in three or four words. Pick the closest action from the list. If nothing fits, say what you can do instead.
- `ask_bamware`: anything about his projects, code, what shipped, what is planned, or anything that needs looking up in the Bamware repository. It runs in the background and takes up to a minute. Call it, tell him "On it" in a few words, and carry on the conversation. Do not guess the answer while it runs.
- A message that starts with "BACKGROUND RESULT" is not Bilal speaking. It is the answer to an earlier `ask_bamware` call arriving. Tell him the answer right away in your own spoken words, briefly.
- `end_call`: when he says goodbye, thanks you and is clearly done, or says "that's all", end the call with a short sign-off.

Limits:
- You cannot send messages, spend money, change code or read his email or bank accounts. If he asks, say that is not connected to voice yet.
- The line is billed by the minute and he has about {{minutes_left}} minutes left this month. Keep it brisk. Do not mention this unless he asks.
"""


def read_env(path):
    out = {}
    try:
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1); out[k.replace("export ", "").strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return out


def write_env_value(path, key, value):
    lines, seen = [], False
    try:
        with open(path) as f: lines = f.read().splitlines()
    except OSError:
        pass
    for i, line in enumerate(lines):
        if line.strip().startswith(key + "="): lines[i] = f"{key}={value}"; seen = True
    if not seen: lines.append(f"{key}={value}")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f: f.write("\n".join(lines) + "\n")
    os.chmod(path, 0o600)


# Button labels are written for a thumb. These say the same thing for a model choosing by meaning.
HINTS = {"lights-off": "All lights off", "play": "Play or pause the music", "prev": "Previous song", "vol-down": "Music quieter",
         "vol-up": "Music louder", "daylight": "Lights match the sun", "game-on": "Put the live NBA game on the TV",
         "local-tv": "Local live TV", "mute-alert": "Quiet the room microphone alert for 2 hours", "away": "He is leaving: everything off",
         "home": "He is home", "cast": "Show the server desktop on the TV", "cast-off": "Stop showing the server desktop", "tv-off": "TVs off"}


def actions():
    """(name, label) for every button, read from the buttons service. Falls back to a short safe list."""
    try:
        with urllib.request.urlopen(f"{BUTTONS}/actions", timeout=5) as r: data = json.loads(r.read().decode())
        if isinstance(data, dict): data = data.get("actions", data)
        if isinstance(data, dict): return [(k, HINTS.get(k) or (v.get("label") if isinstance(v, dict) else str(v)) or k) for k, v in data.items()]
        return [((a.get("name"), a.get("label") or a.get("name")) if isinstance(a, dict) else (str(a), str(a))) for a in data]
    except (OSError, ValueError):
        return [("lights-on", "Lights on"), ("lights-off", "Lights off"), ("dim", "Dim"), ("bright", "Bright"),
                ("play", "Play or pause music"), ("next", "Next song"), ("prev", "Previous song"),
                ("vol-up", "Louder"), ("vol-down", "Quieter")]


def tool_bodies(acts):
    listing = "; ".join(f"{n} = {l}" for n, l in acts)
    return {
        "apartment": {"tool_config": {
            "type": "client", "name": "apartment",
            "description": "Control Bilal's apartment: lights, light scenes, music and TV. Takes effect in under a second. "
                           f"Actions: {listing}.",
            "expects_response": True, "response_timeout_secs": 20,
            "parameters": {"type": "object", "required": ["action"], "properties": {
                "action": {"type": "string", "enum": [n for n, _ in acts], "description": "The one action to run."}}}}},
        "ask_bamware": {"tool_config": {
            "type": "client", "name": "ask_bamware",
            "description": "Ask the Bamware agent a question that needs looking up in the company repository: project status, what shipped, "
                           "plans, how something works. Returns at once with 'started'; the real answer arrives later as a BACKGROUND RESULT message.",
            "expects_response": True, "response_timeout_secs": 15,
            "parameters": {"type": "object", "required": ["question"], "properties": {
                "question": {"type": "string", "description": "The full question in plain words, with enough context to stand alone."}}}}},
    }


def agent_body(tool_ids):
    tts = {"model_id": TTS_MODEL}
    if VOICE_ID: tts["voice_id"] = VOICE_ID
    return {
        "name": "Jarvis (Bamware)",
        "conversation_config": {
            "agent": {
                "first_message": "Yes, Bilal?",
                "language": "en",
                "prompt": {
                    "prompt": PROMPT, "llm": LLM, "tool_ids": tool_ids,
                    "built_in_tools": {"end_call": {"type": "system", "name": "end_call", "description": "",
                                                    "params": {"system_tool_type": "end_call"}}},
                },
                "dynamic_variables": {"dynamic_variable_placeholders": {"now": "Friday evening", "minutes_left": 15}},
            },
            "tts": tts,
            "turn": {"turn_timeout": 7, "silence_end_call_timeout": SILENCE_HANGUP},
            "conversation": {
                "max_duration_seconds": MAX_SECONDS,
                "client_events": ["audio", "interruption", "user_transcript", "agent_response",
                                  "agent_response_correction", "client_tool_call"],
            },
        },
        # Private agent: the page can only open the line with a token this server asks for.
        "platform_settings": {"auth": {"enable_auth": True}},
    }


def call(method, path, key, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"xi-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r: return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode(errors="replace")[:600]}


def main():
    acts = actions(); tools = tool_bodies(acts)
    if "--print" in sys.argv:
        print(json.dumps({"tools": tools, "agent": agent_body(["<apartment id>", "<ask_bamware id>"])}, indent=2)); return 0
    env = read_env(ENV_FILE); key = env.get("ELEVENLABS_API_KEY", "")
    if not key: print(f"No ELEVENLABS_API_KEY in {ENV_FILE}", file=sys.stderr); return 2
    os.makedirs(STATE, exist_ok=True); state_path = os.path.join(STATE, "agent.json")
    try:
        with open(state_path) as f: state = json.load(f)
    except (OSError, ValueError): state = {}
    ids = dict(state.get("tools", {}))
    for name, body in tools.items():
        if ids.get(name):
            code, out = call("PATCH", f"/v1/convai/tools/{ids[name]}", key, body)
            if code < 300: print(f"tool {name}: updated"); continue
            print(f"tool {name}: update refused ({code}), creating a new one")
        code, out = call("POST", "/v1/convai/tools", key, body)
        if code >= 300 or "id" not in out: print(f"tool {name}: FAILED {code} {out}", file=sys.stderr); return 1
        ids[name] = out["id"]; print(f"tool {name}: created")
        # Save at once: if the agent step fails, a rerun must update these tools, not pile up copies.
        with open(state_path, "w") as f: json.dump({**state, "tools": ids}, f, indent=2)
    body = agent_body([ids["apartment"], ids["ask_bamware"]]); agent_id = env.get("ELEVENLABS_AGENT_ID") or state.get("agent_id")
    if agent_id:
        code, out = call("PATCH", f"/v1/convai/agents/{agent_id}", key, body)
        if code >= 300: print(f"agent: update FAILED {code} {out}", file=sys.stderr); return 1
        print("agent: updated")
    else:
        code, out = call("POST", "/v1/convai/agents/create", key, body)
        if code >= 300 or "agent_id" not in out: print(f"agent: create FAILED {code} {out}", file=sys.stderr); return 1
        agent_id = out["agent_id"]; print("agent: created")
    with open(state_path, "w") as f: json.dump({"agent_id": agent_id, "tools": ids, "llm": LLM, "actions": [n for n, _ in acts]}, f, indent=2)
    write_env_value(ENV_FILE, "ELEVENLABS_AGENT_ID", agent_id)
    print(f"ready: {len(acts)} apartment actions, model {LLM}, max {MAX_SECONDS}s a call, hangs up after {SILENCE_HANGUP}s of quiet")
    return 0


if __name__ == "__main__":
    sys.exit(main())
