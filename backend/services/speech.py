"""Lazy model loading, repetition detection and incremental decoding."""

import os
from functools import lru_cache
import numpy as np


@lru_cache(maxsize=1)
def model():
    import sys
    from pathlib import Path

    if os.name == "nt":
        for lib in ("cublas", "cudnn"):
            folder = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia" / lib / "bin"
            if folder.is_dir():
                os.environ["PATH"] = str(folder) + os.pathsep + os.environ["PATH"]
    import ctranslate2
    from faster_whisper import WhisperModel

    device = os.getenv("VOX_DEVICE") or (
        "cuda" if ctranslate2.get_cuda_device_count() else "cpu"
    )
    name = os.getenv("MODEL", "large-v3-turbo" if device == "cuda" else "small")
    engine = WhisperModel(
        name,
        device=device,
        compute_type="int8_float16" if device == "cuda" else "int8",
        cpu_threads=4,
    )
    print(
        "VoxScript loaded",
        name,
        engine.model.device,
        engine.model.compute_type,
        flush=True,
    )
    return engine


def looping(text):
    words = [w.casefold().strip(".,!?।") for w in text.split()]
    for size in range(1, 5):
        count = 6 if size == 1 else 4
        for i in range(len(words) - size * count + 1):
            if words[i : i + size] * count == words[i : i + size * count]:
                return True
    return "�" in text


def decode(raw, language, final=False):
    audio = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768
    if len(audio) < 2400 or np.max(np.abs(audio)) < 0.007:
        return ""
    mixed = language == "mix"
    # A mixed-script prefix cues spelling without inserting the user's test sentence.
    prompt = (
        "कल की meeting का time क्या है? Please check the calendar." if mixed else None
    )
    for retry in (False, True):
        segments, info = model().transcribe(
            audio,
            language=None if mixed else language,
            task="transcribe",
            initial_prompt=None if retry else prompt,
            temperature=0.0,
            beam_size=3 if final and not retry else 1,
            repetition_penalty=1.12 if retry else 1.05,
            no_repeat_ngram_size=6 if retry else 0,
            vad_filter=True,
            vad_parameters=dict(threshold=0.4, speech_pad_ms=300),
            condition_on_previous_text=False,
        )
        result = " ".join(s.text.strip() for s in segments).strip()
        if not looping(result):
            if final:
                print(
                    "VoxScript decoded",
                    model().model.device,
                    "mode",
                    language,
                    "detected",
                    info.language,
                    "retry",
                    retry,
                    flush=True,
                )
            return result
        if not final:
            return ""
    return None
