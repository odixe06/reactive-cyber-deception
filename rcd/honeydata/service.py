"""Fake-data part of the deceptive clone generator (paper Fig. 1): HTTP service around rcd.honeydata.

    uvicorn rcd.honeydata.service:app --host 0.0.0.0 --port 8000
POST /generate {"docs": [{doc_id, text, pii, name}], "provider": optional spec}
  -> {"files": {name: honeydata text}, "provider": spec, "seconds": float, "errors": {name: msg}}
Inputs are the asset's sensitive files with their sensitive values marked (asset database); only
the sanitized template reaches the LLM (reference-based generation, §3.3).
HONEYDATA_METHOD=combo (trial 2026-10-30, outside the paper): field JSON per placeholder (hybrid,
sentence style) -> canonical entity repair -> P5 format repair; default is the paper's full rewrite.
"""
from __future__ import annotations

import os
import time
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI
from pydantic import BaseModel

from .entity_repair import EntityRepair
from .format_repair import FormatRepair
from .processing import field_messages, repair_fields
from .providers import GenParams, make_provider
from .sanitize import sanitize

app = FastAPI()
_providers: dict = {}


class Doc(BaseModel):
    name: str
    doc_id: str
    text: str
    pii: list[dict]


class Req(BaseModel):
    docs: list[Doc]
    provider: str | None = None


def provider(spec: str):
    if spec not in _providers:
        _providers[spec] = make_provider(spec)
    return _providers[spec]


@app.post("/generate")
def generate(req: Req):
    spec = req.provider or os.environ.get("HONEYDATA_PROVIDER", "gemini:gemini-3.5-flash-lite")
    p, params, t0 = provider(spec), GenParams(), time.time()
    combo = os.environ.get("HONEYDATA_METHOD") == "combo"

    def one(d: Doc):
        template, mapping = sanitize(d.text, d.pii)
        if combo:  # raw field JSON; repairs run below in document order (shared entity registry)
            return d.name, p.complete(*field_messages(template, mapping), params)[0]
        return d.name, p.generate_doc(d.model_dump(), template, mapping, params).text

    files, errors = {}, {}
    entity, fmt = EntityRepair(registry=True, canonical_phone=True), FormatRepair()
    with ThreadPoolExecutor(max_workers=int(os.environ.get("HONEYDATA_WORKERS", "5"))) as ex:
        for d, fut in [(d, ex.submit(one, d)) for d in req.docs]:
            try:
                name, text = fut.result()
                if combo:
                    doc = d.model_dump()
                    template, mapping = sanitize(d.text, d.pii)
                    text = repair_fields(text, doc, template, mapping, sentence_style=True)[0]
                    text = fmt.repair(doc, entity.repair(doc, text)[0])[0]
                files[name] = text
            except Exception as e:  # report per file; the clone manager decides what to plant
                errors[d.name] = f"{type(e).__name__}: {str(e)[:200]}"
    return {"files": files, "provider": spec, "seconds": round(time.time() - t0, 3), "errors": errors}


@app.get("/health")
def health():
    return {"ok": True}
