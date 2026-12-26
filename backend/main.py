# -*- coding: utf-8 -*-
"""FastAPI backend for Book Pulse (Web full-stack course design)."""
from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
DASHBOARD = WEB / "data" / "dashboard.json"

app = FastAPI(title="Book Pulse API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def load_dashboard() -> dict:
    return json.loads(DASHBOARD.read_text(encoding="utf-8"))


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "book-pulse", "data_ready": DASHBOARD.exists()}


@app.get("/api/dashboard")
def dashboard():
    return load_dashboard()


# Serve the Vue/ECharts frontend at the root. API routes above take precedence.
app.mount("/", StaticFiles(directory=str(WEB), html=True), name="web")
