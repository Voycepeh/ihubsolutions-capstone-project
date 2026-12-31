"""Bounded HTTP demo for the maintained packing package; no packing logic here."""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path
import subprocess
import sys
from threading import BoundedSemaphore
from time import perf_counter
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, model_validator

ROOT = Path(__file__).resolve().parent.parent
WEB = Path(__file__).resolve().parent / "web"
app = FastAPI(title="iHub 3D Packing Solver", version="1.0", description="Demo API for the maintained Fast and Best solver. Dimensions in mm, weight in kg.")
app.mount("/assets", StaticFiles(directory=WEB), name="assets")
slot = BoundedSemaphore(1)
log = logging.getLogger(__name__)
Dimension = Annotated[float, Field(gt=0, le=3000, allow_inf_nan=False)]
Weight = Annotated[float, Field(gt=0, le=1000, allow_inf_nan=False)]
Code = Annotated[str, Field(min_length=1, max_length=64, pattern=r"\S")]
Percent = Annotated[float, Field(gt=0, le=100, allow_inf_nan=False)]
Clearance = Annotated[float, Field(ge=0, le=3000, allow_inf_nan=False)]



class RequestSizeLimit:
    """Bound request memory before FastAPI parses the JSON body."""

    def __init__(self, app, max_bytes=32_768):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            await self.app(scope, receive, send)
            return
        chunks = []
        size = 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body = message.get("body", b"")
            size += len(body)
            if size > self.max_bytes:
                await JSONResponse({"detail": "Request body exceeds 32 KiB."}, status_code=413)(scope, receive, send)
                return
            chunks.append(body)
            if not message.get("more_body", False):
                break

        delivered = False

        async def replay():
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": b"".join(chunks), "more_body": False}

        await self.app(scope, replay, send)


app.add_middleware(RequestSizeLimit)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Item(StrictModel):
    Code: Code
    Length: Dimension
    Width: Dimension
    Height: Dimension
    Weight: Weight
    Quantity: Annotated[int, Field(ge=1, le=24)] = 1
    VerticalRotation: Literal[0, 1] = 1


class Carton(StrictModel):
    Code: Code
    Length: Dimension
    Width: Dimension
    Height: Dimension
    MaxWeight: Weight


class Buffer(StrictModel):
    length: Clearance = 0
    width: Clearance = 0
    height: Clearance = 6


class PackingConfig(StrictModel):
    mode: Literal["fast", "best"] = "fast"
    max_fill_pct: Percent = 100
    high_item_count_threshold: Annotated[int, Field(ge=0, le=24)] = 6
    high_item_count_max_fill_pct: Percent = 70
    bin_buffer: Buffer = Field(default_factory=Buffer)
    max_runtime_ms: Annotated[int, Field(ge=1, le=5000)] = 5000


class PackRequest(StrictModel):
    items: Annotated[list[Item], Field(min_length=1, max_length=24)]
    boxes: Annotated[list[Carton], Field(min_length=1, max_length=8)]
    config: PackingConfig = Field(default_factory=PackingConfig)

    @model_validator(mode="after")
    def validate_demo_limits(self):
        if sum(i.Quantity for i in self.items) > 24:
            raise ValueError("Demo allows at most 24 physical items per request.")
        return self


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(WEB / "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/pack")
def pack(request: PackRequest):
    """Execute one mode in an isolated process with a hard 25-second wall limit."""
    if not slot.acquire(blocking=False):
        raise HTTPException(429, "Solver is busy. Try again shortly.")
    started = perf_counter()
    try:
        env = dict(os.environ)
        env["PYTHONPATH"] = str(ROOT / "src")
        proc = subprocess.run(
            [sys.executable, "-m", "deployment.worker"],
            input=request.model_dump_json(),
            text=True,
            capture_output=True,
            cwd=ROOT,
            env=env,
            timeout=25,
        )
        if proc.returncode:
            log.error("Packing worker exited with status %s", proc.returncode)
            raise HTTPException(500, "Solver execution failed.")
        answer = json.loads(proc.stdout)
        if "error" in answer:
            raise HTTPException(422, answer["error"])
        return {"mode": request.config.mode, "api_elapsed_ms": round((perf_counter()-started)*1000, 2), "result": answer["result"]}
    except subprocess.TimeoutExpired:
        raise HTTPException(504, "Demo execution exceeded 25 seconds. Reduce item count or search budget.")
    except (OSError, json.JSONDecodeError):
        log.exception("Worker could not return valid JSON")
        raise HTTPException(500, "Solver execution failed.")
    finally:
        slot.release()
