"""FinePrint API + website.

Run:  uvicorn app.main:app --host 0.0.0.0 --port 8000
Website: http://<this-computer>:8000/      API: /api/...
"""
import hashlib
import json
import os
import time
from typing import List, Optional
from collections import OrderedDict

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import dla, engine, llm, qa
from . import clauses as cl
from .redact import redact_pages

app = FastAPI(title="FinePrint", version="2.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

HERE = os.path.dirname(__file__)
SAMPLES = os.path.join(HERE, "..", "..", "samples", "json")
SAMPLE_PDFS = os.path.join(HERE, "..", "..", "samples", "pdf")
WEB = os.path.abspath(os.path.join(HERE, "..", "..", "web", "dist"))
MAX_CHARS = 200_000


class Page(BaseModel):
    page: int = 1
    text: str = ""
    ocr_conf: Optional[float] = None   # 0-100 when the page text came from OCR


class AnalyzeIn(BaseModel):
    pages: List[Page] = Field(..., min_length=1, max_length=60)
    mode: str = "auto"
    ai: Optional[bool] = None


class AskIn(BaseModel):
    pages: List[Page] = Field(..., min_length=1, max_length=60)
    question: str = Field(..., min_length=2, max_length=500)
    lang: str = "en"


def _check(pages):
    if sum(len(p.text) for p in pages) > MAX_CHARS:
        raise HTTPException(413, "Document too long")
    if sum(len(p.text.strip()) for p in pages) < 40:
        raise HTTPException(422, "Could not read enough text from this document")


# Results are kept in memory only (never on disk), keyed by a hash of the text, so a
# document checked once during the demo comes back instantly.
_cache: "OrderedDict[str, dict]" = OrderedDict()


def _key(pages, *extra):
    h = hashlib.sha256()
    for p in pages:
        h.update(p.text.encode()); h.update(str(p.ocr_conf).encode())
    for e in extra:
        h.update(str(e).encode())
    return h.hexdigest()


def _cached(key, fn):
    if key in _cache:
        _cache.move_to_end(key)
        return _cache[key]
    val = fn()
    _cache[key] = val
    if len(_cache) > 64:
        _cache.popitem(last=False)
    return val


# ----------------------------------------------------------------------------- API v2
@app.get("/api/health")
def health():
    return {"ok": True, "ai": llm.provider() or "offline", "dla": dla.info()}


@app.post("/api/analyze")
def api_analyze(body: AnalyzeIn):
    _check(body.pages)
    mode = body.mode if body.mode in ("auto", "loan", "insurance") else "auto"
    use_ai = bool(body.ai) and llm.provider() is not None
    t0 = time.perf_counter()
    res = _cached(_key(body.pages, mode, use_ai),
                  lambda: engine.analyze([p.model_dump() for p in body.pages], mode, use_ai=use_ai))
    return {**res, "ms": round((time.perf_counter() - t0) * 1000)}


@app.post("/api/ask")
def api_ask(body: AskIn):
    _check(body.pages)
    pages, _ = redact_pages([p.model_dump() for p in body.pages])
    lang = body.lang if body.lang in ("en", "hi", "gu") else "en"
    return qa.answer(pages, body.question, lang, cl.segment(pages))


@app.get("/api/samples")
def samples():
    out = []
    if os.path.isdir(SAMPLES):
        for f in sorted(os.listdir(SAMPLES)):
            if f.endswith(".json"):
                with open(os.path.join(SAMPLES, f), encoding="utf-8") as fh:
                    d = json.load(fh)
                out.append({"id": f[:-5], "title": d["title"], "kind": d["kind"], "pages": len(d["pages"])})
    return out


@app.get("/api/samples/{sid}")
def sample(sid: str):
    path = os.path.join(SAMPLES, os.path.basename(sid) + ".json")
    if not os.path.isfile(path):
        raise HTTPException(404, "No such sample")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


@app.get("/api/samples/{sid}/pdf")
def sample_pdf(sid: str):
    path = os.path.join(SAMPLE_PDFS, os.path.basename(sid) + ".pdf")
    if not os.path.isfile(path):
        raise HTTPException(404, "No such sample")
    return FileResponse(path, media_type="application/pdf", filename=os.path.basename(path))


# ----------------------------------------------------------------------------- v1 (Android app)
@app.get("/health")
def health_v1():
    return health()


@app.post("/analyze")
def analyze_v1(body: AnalyzeIn):
    _check(body.pages)
    mode = body.mode if body.mode in ("auto", "loan", "insurance") else "auto"
    return engine.analyze([p.model_dump() for p in body.pages], mode)


@app.post("/ask")
def ask_v1(body: AskIn):
    return api_ask(body)


@app.get("/samples")
def samples_v1():
    return samples()


@app.get("/samples/{sid}")
def sample_v1(sid: str):
    return sample(sid)


# ----------------------------------------------------------------------------- website
if os.path.isdir(WEB):
    app.mount("/assets", StaticFiles(directory=os.path.join(WEB, "assets")), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def site(path: str):
        f = os.path.join(WEB, path)
        if path and os.path.isfile(f) and os.path.commonpath([WEB, os.path.abspath(f)]) == WEB:
            return FileResponse(f)
        return FileResponse(os.path.join(WEB, "index.html"))
