# Local setup

Open the project root in VS Code. Keep .env next to Run-Windows.bat. Copy your existing .env for Neon or copy .env.example to .env for local SQLite. Never commit private credentials. Switching databases leaves existing data in its original database.

The Windows launcher checks .venv first, then the original sibling voxscript directory. Select that same interpreter in VS Code. If starting fresh on Windows, run these from the root.

    py -3.11 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

For Windows CUDA use backend\requirements-gpu.txt instead. Choose MODEL=large-v3-turbo for the configured GPU or MODEL=small and VOX_DEVICE=cpu on a CPU machine.

The ZIP includes frontend/dist. If building from source or after editing frontend/src, run scripts\rebuild.bat using Node 22.12 or newer. Start with Run-Windows.bat or use the selected environment directly.

    python -m uvicorn backend.main:app --env-file .env --port 7860

Open http://127.0.0.1:7860/api/health to verify the database, then http://127.0.0.1:7860 in the same browser profile as before. Run python -m unittest discover -s tests -v for isolated tests. Set TEST_WAV to a spoken 16 kHz mono PCM16 WAV to enable speech testing.
