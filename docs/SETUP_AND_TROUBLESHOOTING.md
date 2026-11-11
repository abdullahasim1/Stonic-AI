# Setup & Troubleshooting — Stonic-AI

Everything here is taken from the repo's own `README.md`, `.env.example`,
`package.json`, `requirements.txt` and the code — no invented steps. Where the
README and code are the source, the section says so.

## Prerequisites (README "Quickstart")

- Python **3.10–3.12**
- Node.js **22** (WhatsApp/social bridges and Electron)
- **Docker** — required for the code pipeline sandbox and for self-evolution
  (both fail closed without it); also used for the optional container run
- `adb` (only for phone control features)

## Local run (README "Quickstart")

```bash
git clone https://github.com/abdullahasim1/Stonic-AI.git
cd Stonic-AI

# 1. Configure
cp .env.example .env

# 2. Set the API key (required for any network use; see README "Security model")
python -c "import secrets; print(secrets.token_urlsafe(32))"
# paste the output as JARVIS_API_KEY in .env

# 3. Add at least one LLM key (e.g. GEMINI_API_KEY)

# 4. Install
pip install -r requirements.txt
npm install   # WhatsApp/social bridges + Electron
              # (PUPPETEER_SKIP_DOWNLOAD=true to skip the Chromium download)

# 5. Run the voice/CLI agent
python main.py

# 6. Or run the API server (separate terminal)
uvicorn server:app --host 127.0.0.1 --port 8000
```

Dashboard: `http://127.0.0.1:8000/dashboard`

Docker alternative (README "Docker run"):

```bash
cp .env.example .env   # set JARVIS_API_KEY — compose FAILS FAST if it is missing
docker compose up --build
```

Electron desktop app (README "Electron desktop app"):

```bash
npm install
npm start          # dev
npm run dist:linux # or dist:win / dist:mac / dist:all
```

## Environment variables that matter

All names below are exactly as they appear in `.env.example` / code.
Copy `.env.example` to `.env` — never commit a real `.env`.

| Variable | Default | Purpose |
|---|---|---|
| `JARVIS_API_KEY` | — (required) | API auth key; required for any network use, and Docker compose fails fast without it |
| `GEMINI_API_KEY` / `GROQ_API_KEY` / `OPENAI_API_KEY` | — | LLM providers for `llm_gateway`; at least one is needed (README step 3) |
| `AUTONOMY_ENABLED` | `1` | Master kill switch for the decision engine. `0` = purely reactive, never acts on its own |
| `AUTONOMY_MAX_ACTIONS_PER_HOUR` | `20` | Anti-spam budget for autonomous actions ("do nothing" decisions never count) |
| `MINDSTREAM_ENABLED` | `1` | Inner monologue on/off |
| `MINDSTREAM_INTERVAL_MINUTES` | `15` | MindStream cadence (idle moments only) |
| `SELF_EVOLUTION_ENABLED` | `1` | Self-evolution kill switch. When on, a cycle may run at most once per 24h |
| `GITHUB_TOKEN` | — | GitHub access (`.env.example`, Developer Tools). Self-evolution needs a configured GitHub integration to open its `self-evolved` PRs |
| `WAKE_WORD_ENABLED` | `0` | Always-on wake-word ear. The microphone is NEVER opened unless this is explicitly `1` (privacy rule in `.env.example`) |
| `WAKE_WORD_PHRASE` | `hey stonic` | Wake phrase (lowercase transcript match) |
| `VOSK_MODEL_PATH` | `models/vosk-model-small-en-us-0.15` | Local Vosk model used for wake detection; Whisper (`WHISPER_MODEL`, default `small`) transcribes the command after a wake |
| `STONIC_UPDATE_TOKEN` | — | **Packaged app only.** Fine-grained GitHub PAT scoped to this repo only, permission "Contents: Read-only". The repo is private, so the packaged app needs it to check/download updates from GitHub Releases. Falls back to `GH_TOKEN`. Never commit a real token — set it in the environment of the machine running the packaged app |
| `STONIC_AUTO_UPDATE` | on | `STONIC_AUTO_UPDATE=0` disables the source git auto-pull (and the packaged updater) |

Autonomy-related host requirements (from the code): the self-evolution
sandbox needs **Docker on the host**, and opening PRs needs the GitHub
integration configured (token above). Without Docker, self-evolution refuses
— that is deliberate, not a bug.

## Running the tests

```bash
python -m pytest tests/ -v --tb=short
```

(`pytest.ini` at the repo root sets `testpaths = tests`.) CI
(`.github/workflows/ci.yml`, Python 3.10–3.12) runs `ruff check`,
`compileall` over `agents services tools server.py main.py`, then the pytest
suite. Known issue, documented in the README: the CI pytest step ends with
`|| true`, so CI shows green even when tests fail — check the step log, not
just the badge.

## Troubleshooting

### Microphone (desktop app) — from README "Microphone troubleshooting"

The Electron app auto-grants mic/camera permission to the local dashboard; if
the mic still fails, the voice banner shows the real error
(`Mic error [Name]: message`):

- **`Mic error [NotFoundError]`** — no input device visible to the app.
  On Linux check the OS-level input:
  ```bash
  arecord -l    # list capture devices
  pavucontrol   # → Input Devices → pick the mic, unmute, set as fallback
  ```
  Then restart the app (audio devices are enumerated at startup).
- **`Mic error [NotReadableError]`** — the mic is held by another app
  (browser tab, Zoom/Meet, …). Close it and retry.
- **`Mic error [NotAllowedError]`** — permission was blocked. Restart the
  app; the main process grants `media`/`microphone` to
  `http://127.0.0.1:*` on launch.
- **`Heard nothing`** — the mic captured only silence. Speak closer / raise
  the input volume in `pavucontrol`.
- While listening, the banner shows a live level meter — if the bars never
  move, the OS isn't delivering audio to the app.

### Wake word never fires

- It is **off by default**: set `WAKE_WORD_ENABLED=1` (`.env.example`,
  "Senses" section). Until then the microphone is never opened.
- The wake phrase is matched lowercase against the transcript
  (`WAKE_WORD_PHRASE`, default `hey stonic`).
- Wake detection uses the local Vosk model at `VOSK_MODEL_PATH`
  (default `models/vosk-model-small-en-us-0.15`) — if the model folder is
  missing, download/place it there. Whisper only runs *after* a wake, to
  transcribe the actual command.

### Self-evolution opens no PRs / code pipeline refuses to run

- Both execute candidate code **only in Docker** (`--network none`). No
  Docker on the host → fail closed: no sandbox run, no PR, ever. Start
  Docker and retry.
- Check `SELF_EVOLUTION_ENABLED` is `1`, the loop is not paused (state in
  `data/self_evolution_state.json`), and 24h have passed since the last
  cycle — cycles are capped at one per 24h.
- The PR step needs the GitHub integration configured (`GITHUB_TOKEN`);
  without it the cycle ends with a "github token not configured" audit entry.
- Every step is audit-logged in `data/self_evolution.jsonl` — the failing
  stage (`guard` / `static` / `sandbox` / `propose`) is recorded there.

### Autonomy does nothing

- Check `AUTONOMY_ENABLED` (must be `1`) and the persisted pause state in
  `data/autonomy_state.json` — a human pause survives restarts.
- "Nothing" is the normal, healthy verdict for most triggers. What the
  engine actually decided, and why, is in `data/autonomy_audit.jsonl`.
- If the LLM is unreachable, the engine deliberately chooses restraint
  ("nothing") instead of guessing — check the LLM keys in `.env`.
- Actions are capped by `AUTONOMY_MAX_ACTIONS_PER_HOUR` (default 20);
  a throttled decision is logged with the reason in the same audit file.

### Docker compose exits immediately

Per the README: compose **fails fast if `JARVIS_API_KEY` is missing** in
`.env`. Generate one (Quickstart step 2) and re-run.

### Packaged app does not auto-update

- Auto-update from GitHub Releases works for the **AppImage** build on
  Linux (and NSIS on Windows). deb/rpm installs need a manual reinstall
  (README "Packaged app auto-update").
- The repo is private: the packaged app needs `STONIC_UPDATE_TOKEN`
  (fine-grained PAT, this repo only, Contents: Read-only) in its
  environment — without a token it logs that no token is set and skips the
  check; it never blocks startup on update errors.
- A release only exists once a `v*` tag has been pushed with the release
  workflow in place; the updater checks GitHub Releases of
  `abdullahasim1/Stonic-AI` (the `build.publish` config in `package.json`).
- Source checkouts ignore all of this — they update via the git auto-pull
  (`scripts/auto_update.py`, disable with `STONIC_AUTO_UPDATE=0`); its log
  is `logs/auto_update.log`.

### API returns 401/403 from another machine

Default-deny: non-localhost calls need the `X-API-Key` header with the
`JARVIS_API_KEY` value (`?api_key=` in the URL is **not** accepted — it
leaks into logs). Localhost calls are trusted without a key, which is how
the local desktop app talks to the API. See README "Security model".
