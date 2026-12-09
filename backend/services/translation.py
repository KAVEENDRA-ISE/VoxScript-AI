"""AI4Bharat IndicTrans2 distilled Indic-to-English, running on the server CPU."""

import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from threading import Lock

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter()
_lock = Lock()
_repo = "manasdutta04/indictrans2-indic-en-dist-200M-ct2"
_files = [
    "config.json",
    "model.bin",
    "model.SRC",
    "model.TGT",
    "source_vocabulary.json",
    "target_vocabulary.json",
]
indic = re.compile(r"[\u0900-\u097f\u0c80-\u0cff]")


class Translation(BaseModel):
    text: str = Field(min_length=1, max_length=100000)


@lru_cache(maxsize=1)
def load_model():
    import ctranslate2
    import sentencepiece as sp
    from huggingface_hub import snapshot_download

    folder = os.getenv("VOX_TRANSLATOR") or snapshot_download(
        _repo,
        revision="42a77c8d182f005185f2b56e57cce2a252a2a928",
        allow_patterns=_files,
    )
    src, tgt = [
        sp.SentencePieceProcessor(model_file=str(Path(folder) / ("model." + ext)))
        for ext in ("SRC", "TGT")
    ]
    model = ctranslate2.Translator(
        str(folder), device="cpu", compute_type="int8", intra_threads=4
    )
    return src, tgt, model


def translate_part(part):
    if not indic.search(part):
        return part
    src, tgt, model = load_model()
    # IndicTrans2 expects a shared Devanagari representation for Kannada.
    text = unicodedata.normalize("NFC", part.strip())
    is_kn = lambda c: 0xC80 <= ord(c) <= 0xCFF
    code = "kan_Knda" if any(is_kn(c) for c in text) else "hin_Deva"
    normalized = "".join(chr(ord(c) - 0x380) if is_kn(c) else c for c in text)
    tokens = src.encode(normalized, out_type=str)
    if len(tokens) > 200:
        mid = len(text) // 2
        pos = text.rfind(" ", mid // 2, mid + 1)
        pivot = pos + 1 if pos > 0 else mid
        return (
            translate_part(text[:pivot].rstrip())
            + " "
            + translate_part(text[pivot:].lstrip())
        )
    result = model.translate_batch(
        [[code, "eng_Latn", *tokens]], beam_size=4, max_decoding_length=512
    )[0].hypotheses[0]
    out = tgt.decode(result).strip()
    out = re.sub(r"\s+([.,!?;:])", r"\1", out)
    out = re.sub(r"\s+(['’](?:m|re|s|ve|ll|d)\b|n't\b)", r"\1", out)
    if not out or len(result) >= 512 or indic.search(out) or "⁇" in out:
        raise HTTPException(
            422,
            "Incomplete translation. Check the original words or try shorter sentences.",
        )
    return part[: len(part) - len(part.lstrip())] + out + part[len(part.rstrip()) :]


@router.post("/api/translate")
def translate(body: Translation):
    if not indic.search(body.text):
        raise HTTPException(
            422,
            "No Hindi or Kannada script found. English is already readable. Romanized speech needs native script for this translator.",
        )
    if not _lock.acquire(blocking=False):
        raise HTTPException(429, "Another translation is running. Try again shortly.")
    try:
        parts = re.split(r"(\n+|(?<=[.!?।])[^\S\n]+)", body.text)
        return {"english": "".join(translate_part(p) for p in parts)}
    except HTTPException:
        raise
    except Exception as exc:
        print("Translation failed", type(exc).__name__, flush=True)
        raise HTTPException(
            503,
            "Translation failed. Check the model download, internet connection and translation dependencies.",
        ) from exc
    finally:
        _lock.release()
