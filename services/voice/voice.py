#!/usr/bin/env python3
"""Jarvis: talk to Bamware out loud. Runs on omarchy (bamware-voice.service), 127.0.0.1:8789, stdlib only.
Primer: https://claude.ai/artifact/WMgu1SRUb2J4eFZvcTrGv7

The shape ("fast talker, slow thinker"):
  - ElevenLabs Agents does the audio: hearing, turn-taking, interruption, the speaking voice, and a fast
    model that answers within about a second. Its API key never leaves this server.
  - The talk page (GET /) runs on Bilal's phone. It opens the line with a short-lived token from /session
    and runs the agent's two tools itself, by calling back here. The phone already reaches this server over
    the tailnet, so nothing is opened to the internet.
  - Tool 1 `apartment`: one of the buttons.py actions (lights, music, TV). Under a second, no model.
  - Tool 2 `ask_bamware`: real work. Starts the read-only agent in the repo checkout in the background and
    returns at once, so the talker can say "on it". The page collects the answer from /jobs and hands it
    to the talker to read out. If the page is gone by then, the answer goes to Discord.

  GET  /              the talk page          GET /sdk.js   the pinned ElevenLabs browser kit
  GET  /session       token to open the line (refused when the monthly minute cap is reached)
  POST /session/end   {id, seconds}          the page reports how long the line was open
  POST /tool/apartment {action}              POST /tool/ask {question}
  GET  /jobs          finished background answers not yet read out
  GET  /health        "ok"                   GET /usage    minutes used this month

Money guard (company Rule #1): the line is billed per connected minute. This server keeps its own count
in sessions.jsonl and refuses to open the line past VOICE_MONTHLY_MINUTES (default 15, the free allowance).
A session that never reports its end is counted at the agent's full maximum length. The CFO halt also
stops the background agent.

Reachable only through `tailscale serve --https=8789 http://127.0.0.1:8789` (Bilal's devices).
"""
import json, os, re, subprocess, sys, threading, time, urllib.error, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")
STATE = os.environ.get("VOICE_STATE", f"{HOME}/.local/state/bamware/voice")
REPO = os.environ.get("BAMWARE_REPO", f"{HOME}/code/worktrees/bamware-ai-main")
BUTTONS = os.environ.get("VOICE_BUTTONS", "http://127.0.0.1:8787")
HALT = os.environ.get("BAMWARE_CFO_HALT", f"{HOME}/.local/state/bamware/cfo/halt.json")
ENV_FILE = os.environ.get("VOICE_ENV", f"{HOME}/.config/bamware/elevenlabs.env")
DISCORD_ENV = os.environ.get("VOICE_DISCORD_ENV", f"{HOME}/.config/bamware/discord.env")
API = "https://api.elevenlabs.io"
SDK = os.path.join(STATE, "sdk.js")

MONTHLY_MINUTES = float(os.environ.get("VOICE_MONTHLY_MINUTES", "15"))
MAX_SESSION_SECONDS = int(os.environ.get("VOICE_MAX_SESSION_SECONDS", "300"))   # must match the agent's max_duration_seconds
AGENT_TIMEOUT = int(os.environ.get("VOICE_AGENT_TIMEOUT", "120"))
UNCLAIMED_SECONDS = int(os.environ.get("VOICE_UNCLAIMED_SECONDS", "60"))        # then the answer goes to Discord
MODEL = os.environ.get("VOICE_AGENT_MODEL", "")   # empty = the CLI's default

# The background agent may read the repo and nothing else. Same deny list as ask.py.
DENY = ("Bash,Write,Edit,NotebookEdit,WebFetch,WebSearch,Agent,mcp__claude_ai_Gmail,mcp__claude_ai_Google_Drive,"
        "mcp__claude_ai_Composio,mcp__claude_ai_Vercel,mcp__claude_ai_Postman,mcp__claude_ai_Claude_Docs,"
        "mcp__claude_ai_Sentry,mcp__claude_ai_Mermaid_Chart,mcp__claude_ai_Notion")
ALLOW = "Read,Grep,Glob"
GLOSSARY = ("Names you will hear, spelled right: Bamware (his company), BrewDesk (the cafe app), omarchy (the server in the "
            "apartment), Govee (the lights), Tailscale, Neon, Vercel, TestFlight, Discord router, the CFO halt.")


# ---------- config ----------
def read_env(path):
    """KEY=value lines from a private env file. Missing file = empty dict."""
    out = {}
    try:
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line: continue
                k, v = line.split("=", 1)
                out[k.replace("export ", "").strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return out


def config():
    env = read_env(ENV_FILE)
    return env.get("ELEVENLABS_API_KEY", ""), env.get("ELEVENLABS_AGENT_ID", "")


def halted():
    try:
        with open(HALT) as f: h = json.load(f)
        return (h.get("reason") or "CFO halt") if h.get("halted") else None
    except (OSError, ValueError):
        return None


# ---------- the minute meter ----------
def sessions_path(): return os.path.join(STATE, "sessions.jsonl")


def read_sessions(path=None):
    """Latest record per session id. Each line is a JSON object; a later line for the same id wins."""
    rows = {}
    try:
        with open(path or sessions_path()) as f:
            for line in f:
                try: r = json.loads(line)
                except ValueError: continue
                if "id" in r: rows[r["id"]] = {**rows.get(r["id"], {}), **r}
    except OSError:
        pass
    return list(rows.values())


def billable_seconds(row, now):
    """Seconds one session counts for. Reported length when the page told us; otherwise the time since it
    opened, capped at the longest a session can run. Unknown is counted as used, never as free."""
    if row.get("seconds") is not None:
        return max(0.0, min(float(row["seconds"]), MAX_SESSION_SECONDS + 30))
    return max(0.0, min(now - float(row.get("start", now)), MAX_SESSION_SECONDS))


def minutes_used(rows, now):
    """Connected minutes in the calendar month that contains `now` (server local time)."""
    month = time.strftime("%Y-%m", time.localtime(now))
    total = sum(billable_seconds(r, now) for r in rows
                if time.strftime("%Y-%m", time.localtime(float(r.get("start", 0)))) == month)
    return total / 60.0


def days_used(rows, since):
    """Distinct days with at least one session since `since`: the number the keep-or-shelve rule reads."""
    return len({time.strftime("%F", time.localtime(float(r["start"]))) for r in rows if float(r.get("start", 0)) >= since})


def append_session(row):
    os.makedirs(STATE, exist_ok=True)
    with LOCK, open(sessions_path(), "a") as f:
        f.write(json.dumps(row) + "\n")


# ---------- ElevenLabs ----------
def eleven(path, key, timeout=15):
    req = urllib.request.Request(API + path, headers={"xi-api-key": key})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def open_line(mode="webrtc"):
    """(http status, body) for GET /session."""
    key, agent = config()
    if not key or not agent:
        return 503, {"error": "Voice is not set up yet: no ElevenLabs key or agent on the server."}
    now = time.time(); used = minutes_used(read_sessions(), now)
    if used >= MONTHLY_MINUTES:
        return 402, {"error": f"This month's {MONTHLY_MINUTES:g} minutes are used up ({used:.1f} used). The line stays closed until Bilal raises the cap.",
                     "minutes_used": round(used, 1), "minutes_cap": MONTHLY_MINUTES}
    q = urllib.parse.urlencode({"agent_id": agent})
    try:
        if mode == "websocket":
            auth = {"signedUrl": eleven(f"/v1/convai/conversation/get-signed-url?{q}", key)["signed_url"]}
        else:
            auth = {"conversationToken": eleven(f"/v1/convai/conversation/token?{q}", key)["token"]}
    except urllib.error.HTTPError as e:
        return 502, {"error": f"ElevenLabs refused the request ({e.code}): {e.read().decode(errors='replace')[:200]}"}
    except (urllib.error.URLError, OSError, KeyError, ValueError) as e:
        return 502, {"error": f"Could not reach ElevenLabs: {type(e).__name__}"}
    sid = f"s{int(now * 1000)}"
    append_session({"id": sid, "start": now, "mode": mode})
    left = MONTHLY_MINUTES - used
    return 200, {**auth, "id": sid, "mode": mode, "minutes_used": round(used, 1), "minutes_cap": MONTHLY_MINUTES,
                 "max_seconds": int(min(MAX_SESSION_SECONDS, left * 60)),
                 "dynamicVariables": {"now": time.strftime("%A %B %-d, %-I:%M %p"), "minutes_left": round(left, 1)}}


# ---------- tool 1: the apartment ----------
def allowed_actions():
    """The buttons.py whitelist, read live so a new button works by voice without a change here."""
    with urllib.request.urlopen(f"{BUTTONS}/actions", timeout=5) as r:
        data = json.loads(r.read().decode())
    if isinstance(data, dict): data = data.get("actions", data)
    return [a["name"] if isinstance(a, dict) else str(a) for a in data] if isinstance(data, list) else list(data)


def run_apartment(action):
    action = str(action or "").strip().lower()
    if not re.fullmatch(r"[a-z0-9-]{1,40}", action): return False, "That is not an action I know."
    try:
        if action not in allowed_actions(): return False, f"There is no button called {action}."
        with urllib.request.urlopen(urllib.request.Request(f"{BUTTONS}/do/{action}", method="POST"), timeout=60) as r:
            first = (r.read().decode().strip().splitlines() or ["done"])[0]
            return r.status == 200, first[:200]
    except urllib.error.HTTPError as e:
        return False, f"The button failed ({e.code})."
    except (urllib.error.URLError, OSError, ValueError) as e:
        return False, f"The buttons service did not answer: {type(e).__name__}"


# ---------- tool 2: the slow thinker ----------
LOCK = threading.Lock()
JOBS = {}        # id -> {id, question, status: running|done|failed, answer, started, finished, delivered}
_next_job = [0]


def agent_prompt(question):
    return (f"You are answering Bilal by voice. Your reply will be read aloud, so: plain speech, at most 60 words, "
            f"no markdown, no lists, no code, no URLs, no hashes. Lead with the answer. If you cannot find it in the repo, say so in one sentence. "
            f"You may only read files in this repo (STATE.md first). {GLOSSARY}\n\nHe asked: {question}")


def run_agent(question):
    cmd = ["claude", "-p", "--output-format", "text", "--allowedTools", ALLOW, "--disallowedTools", DENY]
    if MODEL: cmd += ["--model", MODEL]
    env = {**os.environ, "PATH": f"{HOME}/.local/bin:{HOME}/.local/share/mise/shims:" + os.environ.get("PATH", "/usr/bin:/bin")}
    try:
        p = subprocess.run(cmd, input=agent_prompt(question), capture_output=True, text=True, cwd=REPO, env=env, timeout=AGENT_TIMEOUT)
    except subprocess.TimeoutExpired:
        return False, "That took too long, so I stopped. Ask me again on Discord for the long version."
    out = (p.stdout or "").strip()
    if p.returncode != 0 or not out:
        return False, "The agent did not come back with an answer."
    return True, re.sub(r"\s+", " ", out)


def start_job(question, runner=None, notify=None):
    """Start the background answer and return its record at once. `runner` and `notify` are swapped in tests."""
    question = re.sub(r"\s+", " ", str(question or "")).strip()[:500]
    if not question: return None, "I did not catch the question."
    h = halted()
    if h: return None, f"Spending is halted, so no agent runs. Reason: {h}"
    with LOCK:
        _next_job[0] += 1
        job = {"id": _next_job[0], "question": question, "status": "running", "answer": "", "started": time.time(),
               "finished": None, "delivered": False}
        JOBS[job["id"]] = job
    threading.Thread(target=_work, args=(job, runner or run_agent, notify or post_discord), daemon=True).start()
    return job, None


def _work(job, runner, notify):
    try: ok, answer = runner(job["question"])
    except Exception as e: ok, answer = False, f"Something broke on the server: {type(e).__name__}"
    with LOCK:
        job.update(status="done" if ok else "failed", answer=answer, finished=time.time())
    log(f"job {job['id']} {job['status']} {int(job['finished'] - job['started'])}s {job['question'][:80]!r}")
    # Give the open page a moment to collect it. If nobody does, the answer must still reach him.
    deadline = time.time() + UNCLAIMED_SECONDS
    while time.time() < deadline:
        if job["delivered"]: return
        time.sleep(0.2)
    with LOCK:
        if job["delivered"]: return
        job["delivered"] = True
    notify(f"🎙️ You asked by voice: {job['question']}\n{job['answer']}")


def collect_jobs():
    """Finished answers nobody has read out yet. Marks them delivered: each answer is spoken once."""
    with LOCK:
        ready = [j for j in JOBS.values() if j["status"] != "running" and not j["delivered"]]
        for j in ready: j["delivered"] = True
        running = sum(1 for j in JOBS.values() if j["status"] == "running")
    return {"ready": [{"id": j["id"], "question": j["question"], "answer": j["answer"], "ok": j["status"] == "done"} for j in ready],
            "running": running}


def post_discord(text):
    env = read_env(DISCORD_ENV)
    token, channel = env.get("DISCORD_BOT_TOKEN"), env.get("DISCORD_HOME_CHANNEL")
    if not token or not channel:
        log("discord: no token or channel, answer not posted"); return False
    req = urllib.request.Request(f"https://discord.com/api/v10/channels/{channel}/messages",
                                 data=json.dumps({"content": text[:1900], "flags": 4}).encode(),
                                 headers={"Authorization": f"Bot {token}", "Content-Type": "application/json",
                                          "User-Agent": "DiscordBot (https://github.com/mrbam88/bamware-ai, 1.0)"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r: return r.status < 300
    except (urllib.error.URLError, OSError) as e:
        log(f"discord: post failed {type(e).__name__}"); return False


def log(line):
    """Never raises: a full disk or a missing folder must not stop an answer from being delivered."""
    state = STATE
    try:
        os.makedirs(state, exist_ok=True)
        with open(os.path.join(state, "voice.log"), "a") as f:
            f.write(f"{time.strftime('%F %T')} {line}\n")
    except OSError:
        pass


# ---------- HTTP ----------
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, body, ctype="application/json; charset=utf-8", cache="no-store"):
        b = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body)).encode()
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", cache); self.end_headers()
        self.wfile.write(b)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if not n or n > 20000: return {}
        try: data = json.loads(self.rfile.read(n).decode("utf-8", "replace"))
        except ValueError: return {}
        return data if isinstance(data, dict) else {}

    def do_GET(self):
        path, _, query = self.path.partition("?"); path = path.rstrip("/") or "/"
        if path == "/health": return self.send(200, "ok", "text/plain; charset=utf-8")
        if path == "/":
            with open(os.path.join(HERE, "talk.html"), "rb") as f: return self.send(200, f.read(), "text/html; charset=utf-8")
        if path == "/sdk.js":
            try:
                with open(SDK, "rb") as f: return self.send(200, f.read(), "text/javascript; charset=utf-8", "max-age=86400")
            except OSError: return self.send(503, "// the browser kit is not installed; run services/voice/install.sh", "text/javascript")
        if path == "/session":
            mode = "websocket" if "mode=websocket" in query else "webrtc"
            code, body = open_line(mode); log(f"session {code} {mode} {body.get('id', body.get('error', ''))[:80]}")
            return self.send(code, body)
        if path == "/jobs": return self.send(200, collect_jobs())
        if path == "/usage":
            rows = read_sessions(); now = time.time()
            return self.send(200, {"minutes_used": round(minutes_used(rows, now), 1), "minutes_cap": MONTHLY_MINUTES,
                                   "days_used_last_14": days_used(rows, now - 14 * 86400), "sessions": len(rows)})
        self.send(404, {"error": "not found"})

    def do_POST(self):
        path = self.path.split("?")[0].rstrip("/"); data = self.body()
        if path == "/session/end":
            sid = str(data.get("id", ""))[:40]
            try: seconds = max(0.0, float(data.get("seconds", 0)))
            except (TypeError, ValueError): seconds = None
            if sid and seconds is not None:
                append_session({"id": sid, "seconds": round(seconds, 1), "end": time.time()}); log(f"end {sid} {seconds:.0f}s")
            return self.send(200, {"ok": True})
        if path == "/tool/apartment":
            t0 = time.time(); ok, msg = run_apartment(data.get("action"))
            log(f"apartment {'ok' if ok else 'FAIL'} {int((time.time() - t0) * 1000)}ms {str(data.get('action'))[:40]!r}")
            return self.send(200, {"ok": ok, "result": msg})
        if path == "/tool/ask":
            job, err = start_job(data.get("question"))
            if err: return self.send(200, {"ok": False, "result": err})
            log(f"job {job['id']} started {job['question'][:80]!r}")
            return self.send(200, {"ok": True, "job": job["id"],
                                   "result": "Started. Tell him you are on it. The answer will arrive in this conversation shortly."})
        self.send(404, {"error": "not found"})


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8789
    os.makedirs(STATE, exist_ok=True)
    key, agent = config()
    print(f"voice on 127.0.0.1:{port}, cap {MONTHLY_MINUTES:g} min/month, key {'set' if key else 'MISSING'}, agent {'set' if agent else 'MISSING'}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
