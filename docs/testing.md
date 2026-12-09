# Verification record

The Vite production build succeeded. Two automated tests passed against temporary SQLite databases covering note operations, browser isolation and cookie persistence. The optional speech test was skipped because no spoken WAV fixture was supplied. Set TEST_WAV to a mono 16 kHz PCM16 speech file to run it.

## History timing

A local FastAPI TestClient saved 10 synthetic notes and made 100 sequential GET /api/notes requests with the same cookie. All returned 10 rows. Median latency was 3.87 ms and the 95th percentile was 5.74 ms using nearest ranks. This measures in-process SQLite reads only. Network, Neon latency, concurrent traffic and model inference were outside this test.

## Manual release checklist

| Scenario | Expected result |
|---|---|
| Record “कल मेरी meeting है, so I need to prepare.” | Both languages appear. Check for omissions and repeated words. |
| Stop and refresh in the same profile | Saved note appears once and duration persists. |
| Edit, search and export a test note | Updated content survives refresh and TXT preserves Unicode. |
| Open a private window | Existing personal notes remain hidden. |
| Delete a disposable note | It stays absent after reload. |
| Translate “मैं बेंगलुरु में रहता हूँ।” | English preview conveys living in Bengaluru and the source stays intact. |
| Deny microphone access | Verify the UI recovers and a typed note can still be saved. |
| Test hosted URL | Check HTTPS, microphone, live text and persistence after restart. |

For speech timing, record the same clip three times. Log first partial text and stop-to-final delay separately, marking the first cold run. Record failures and the model/device alongside the timings.
