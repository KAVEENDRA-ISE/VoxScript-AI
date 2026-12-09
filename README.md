# VoxScript AI

Record speech, edit the live transcript and search saved notes in one browser workspace. Mixed Hindi and English can appear in the same sentence. An optional English preview translates Hindi and Kannada text while keeping the original editable.

## Assignment demo and hosting decision

I chose a free [Cloudflare Quick Tunnel](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) to share VoxScript within the submission deadline. This let me keep the tested local setup while avoiding the time and cost of provisioning a separate GPU server. The laptop runs FastAPI and the React dashboard, an NVIDIA RTX 3050 runs Whisper large-v3-turbo, and the CPU handles translation. Neon PostgreSQL stores the saved transcripts in the cloud.

**The demo link is temporary.** Cloudflare forwards public HTTPS requests to the laptop. The demo is available only while the laptop is awake, connected to the internet and running both VoxScript and the tunnel. Restarting the tunnel can change the URL. Permanent cloud hosting remains future work.

### For reviewers

Open the HTTPS link shared with the submission while the demo is active. If it has expired, follow the [local setup](#run-locally) below. SQLite works without Neon credentials.

1. Allow microphone access, select **Hindi + English** and record “कल मेरी meeting है, so I need to prepare.”
2. Stop recording and check that the transcript includes both languages. Select **Translate to English** and compare the preview with the original.
3. Open **History**, refresh the page and reopen the saved note in the same browser. A new tunnel hostname can start a separate history session.

Anyone with the link can use the demo. Use non-sensitive test speech. Audio travels through the tunnel to the host for processing, and saved text persists in Neon after the tunnel closes.

## Run locally

Use Python 3.11 and Node.js 22.12+ for a source checkout. In PowerShell at the repository root, run the following once. Skip the copy step if you already have a private .env file.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\scripts\rebuild.bat
```

For a CPU-only machine, set `MODEL=small` and `VOX_DEVICE=cpu` in `.env` before starting. For NVIDIA on Windows, see [GPU setup](docs/setup.md).

```powershell
.\Run-Windows.bat
```

Open [VoxScript](http://127.0.0.1:7860) and allow microphone access. The first recording downloads model weights. Allow extra time before stopping the first test.

## Share a temporary demo from Windows

Start VoxScript locally and verify that recording works. Keep the server running. Install the Cloudflare client once in a separate PowerShell window.

```powershell
winget install --id Cloudflare.cloudflared
```

Open a fresh PowerShell window and run the following command.

```powershell
cloudflared tunnel --url http://127.0.0.1:7860
```

Open the generated `https://…trycloudflare.com` address on another device and test recording before sharing the link. Keep both processes running during review. Press **Ctrl+C** in the tunnel window to end public access.

## How it works

1. The React dashboard captures microphone audio and sends mono PCM frames to FastAPI over WebSocket. The waveform and timer provide recording feedback.
2. Faster Whisper decodes successive audio windows. Interim words may change as more context arrives. Check names and language switches before sharing text.
3. Stopping saves the transcript. Use New transcript for a separate note. History supports search, editing, copying, TXT export and deletion.
4. Translate to English runs a separate IndicTrans2 model on the server. Native Hindi or Kannada script is required. Romanized Hindi may pass through unchanged. See [translation setup](docs/translation.md).

## Storage and privacy

The schema lives in backend/database.py. SQLAlchemy creates the transcripts table at startup. Each row has a string primary key id, indexed owner hash, title, content, integer seconds and ISO timestamp created. The app stores text and metadata without retaining raw recordings.

Set DATABASE_URL to a private Neon PostgreSQL connection URL with TLS. Without this variable the app uses local SQLite. Switching databases does not migrate records. History follows an HttpOnly browser cookie. Clearing cookies, changing hosts or switching profiles can hide earlier notes. Export important notes first. Browser isolation does not provide account recovery.

## API

| Method | Route | Purpose |
|---|---|---|
| GET | /api/health | Check database connectivity |
| GET | /api/history-status | Inspect browser scope and visible count |
| GET, POST | /api/notes | List or create notes |
| PUT, DELETE | /api/notes/{uid} | Edit or delete an owned note |
| POST | /api/translate | Translate a JSON text field |
| WebSocket | /live?lang=mix | Stream speech and receive partial and final text |

## Verification

Run `python -m unittest discover -s tests -v` with the project environment activated. See [test evidence and release checks](docs/testing.md). FastAPI also serves [interactive API documentation](http://127.0.0.1:7860/docs).

## Docker

```sh
docker build -t voxscript .
docker run --rm -p 7860:7860 -e DATABASE_URL voxscript
```

Export DATABASE_URL in the host shell first for PostgreSQL. The image builds the Vite frontend and serves it with FastAPI on port 7860. Choose a host with HTTPS, WebSocket upgrades, outbound model downloads, PostgreSQL connectivity and enough memory for model inference. Configure secrets in the host dashboard. Keep Windows model paths out of the container. Verify /api/health and a recording on the public URL. Local container storage may disappear on restart.

## Model credits

Speech uses [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and [Whisper](https://github.com/openai/whisper). Translation uses [IndicTrans2](https://github.com/AI4Bharat/IndicTrans2) with [CTranslate2 weights](https://huggingface.co/manasdutta04/indictrans2-indic-en-dist-200M-ct2). Model weights download separately and retain their respective terms.
