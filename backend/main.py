# -*- coding: utf-8 -*-
"""FastAPI backend for Book Pulse (Web full-stack course design)."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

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


@app.get("/api/books")
def books(q: str = "", category: str = "", page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    data = load_dashboard()
    items = data.get("books", [])
    q = q.strip().lower()
    if q:
        items = [b for b in items if q in b["title"].lower() or q in b["category"].lower()]
    if category:
        items = [b for b in items if b["category"] == category]
    total = len(items)
    start = (page - 1) * page_size
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": items[start : start + page_size],
    }


def fallback_answer(question: str) -> str:
    d = load_dashboard()
    o = d["overview"]
    clusters = d["rfm"]["clusters"]
    high = next((c for c in clusters if c["name"] == "高价值用户"), {"users": 0, "total_monetary": 0})
    risk = next((c for c in clusters if c["name"] == "流失风险用户"), {"users": 0})
    cat = d["category"][0] if d.get("category") else {"category": "-", "revenue": 0}
    return (
        f"【规则版数据解读】当前共有 {o['total_books']} 本图书、{o['total_events']:,} 条行为事件，"
        f"购买用户 {o['total_users']:,} 人，成交额 £{o['total_revenue']:,.2f}。"
        f"成交额最高的品类是“{cat['category']}”（£{cat['revenue']:,.2f}）；"
        f"高价值用户 {high['users']} 人，流失风险用户 {risk['users']} 人。"
        f"建议优先维护高价值用户、对流失风险用户做召回。\n\n"
        f"你的问题：{question or '请分析当前经营情况'}\n"
        "说明：当前未配置 LLM API Key，返回的是基于 Spark 聚合结果的规则化解读；"
        "配置 DEEPSEEK_API_KEY 后可切换为真实大模型回答。"
    )


def ask_llm(question: str) -> str:
    key = os.getenv("DEEPSEEK_API_KEY") or os.getenv("LLM_API_KEY")
    if not key:
        return fallback_answer(question)
    data = load_dashboard()
    o = data["overview"]
    clusters = data["rfm"]["clusters"]
    context = (
        f"图书数 {o['total_books']}，品类 {o['total_categories']}，事件 {o['total_events']}，"
        f"订单 {o['total_orders']}，成交额 £{o['total_revenue']:.2f}，"
        f"用户 {o['total_users']}，平均客单价 £{o['total_revenue']/o['total_orders']:.2f}，"
        f"RFM 分群：{clusters}。"
    )
    base = os.getenv("LLM_BASE_URL", "https://api.deepseek.com").rstrip("/")
    model = os.getenv("LLM_MODEL", "deepseek-chat")
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "你是图书零售数据分析助手，回答要基于给定数据，简洁、具体，不编造数字。"},
            {"role": "user", "content": f"数据摘要：{context}\n\n问题：{question}"},
        ],
        "temperature": 0.4,
    }
    req = urllib.request.Request(
        f"{base}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        return body["choices"][0]["message"]["content"]
    except (urllib.error.URLError, KeyError, TimeoutError, json.JSONDecodeError) as exc:
        return f"LLM 调用暂时失败（{exc}），下面是规则版解读：\n\n{fallback_answer(question)}"


class InsightRequest(BaseModel):
    question: str = ""


@app.post("/api/ai/insight")
def ai_insight(payload: InsightRequest):
    question = payload.question.strip() or "请分析当前图书销售与用户分群情况，给出三条建议。"
    return {"answer": ask_llm(question), "mode": "llm" if (os.getenv("DEEPSEEK_API_KEY") or os.getenv("LLM_API_KEY")) else "mock"}


# Serve the Vue/ECharts frontend at the root. API routes above take precedence.
app.mount("/", StaticFiles(directory=str(WEB), html=True), name="web")
