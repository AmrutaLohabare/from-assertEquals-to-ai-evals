"""
Session 13: LLM API test suite (OpenAI Chat Completions), pytest + requests.

Positive: status, response schema, token budget, latency.
Negative: wrong key, unknown model, empty messages, huge max_tokens, error schema.
Cost:     10 calls, tokens logged, monthly estimate at 1,000 calls/day.

Run:
    python -m pytest test_llm_api_suite.py -v -s     (venv with pytest, requests, python-dotenv)
API key: OPENAI_API_KEY in .env next to this file (never written in this file).
Writes: api_results.json (status codes, error messages, tokens, latency; no keys)
"""
import atexit
import json
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env", override=True)

URL = "https://api.openai.com/v1/chat/completions"
MODEL = "gpt-4o-mini"
KEY = os.getenv("OPENAI_API_KEY")
RESULTS = {}

# gpt-4o-mini price per 1M tokens, as given in the course slides (check the provider's current pricing)
PRICE_IN, PRICE_OUT = 0.15, 0.60


@atexit.register
def _save():
    Path(__file__).with_name("api_results.json").write_text(json.dumps(RESULTS, indent=2), encoding="utf-8")


def call(body, key=None, timeout=30):
    start = time.time()
    r = requests.post(URL, headers={"Authorization": f"Bearer {key or KEY}"}, json=body, timeout=timeout)
    return r, round(time.time() - start, 2)


def say_hi(**extra):
    return {"model": MODEL, "messages": [{"role": "user", "content": "Say Hi!"}], **extra}


def error_of(r):
    e = r.json().get("error", {})
    return {"status": r.status_code, "type": e.get("type"), "code": e.get("code"), "message": e.get("message")}


# ---------- positive ----------

def test_status_and_schema():
    r, secs = call(say_hi())
    assert r.status_code == 200, r.text
    d = r.json()
    for field in ("id", "object", "model", "choices", "usage"):
        assert field in d, f"missing {field}"
    msg = d["choices"][0]["message"]
    assert msg["role"] == "assistant" and isinstance(msg["content"], str) and msg["content"].strip()
    assert d["choices"][0]["finish_reason"] == "stop"
    for field in ("prompt_tokens", "completion_tokens", "total_tokens"):
        assert isinstance(d["usage"][field], int)
    RESULTS["status_and_schema"] = {"status": 200, "model_returned": d["model"], "answer": msg["content"],
                                    "usage": {k: d["usage"][k] for k in ("prompt_tokens", "completion_tokens", "total_tokens")},
                                    "seconds": secs}


def test_token_budget():
    r, _ = call(say_hi())
    total = r.json()["usage"]["total_tokens"]
    RESULTS["token_budget"] = {"total_tokens": total, "budget": 100}
    assert total < 100


def test_latency_under_5_seconds():
    r, secs = call(say_hi())
    RESULTS["latency"] = {"seconds": secs, "limit": 5}
    assert r.status_code == 200 and secs < 5


# ---------- negative ----------

def test_wrong_key_returns_401():
    r, _ = call(say_hi(), key="sk-this-is-not-a-real-key")
    RESULTS["wrong_key"] = error_of(r)
    assert r.status_code == 401
    assert "key" in RESULTS["wrong_key"]["message"].lower()


def test_unknown_model_names_the_problem():
    r, _ = call({"model": "gpt-99", "messages": [{"role": "user", "content": "Hi"}]})
    RESULTS["unknown_model"] = error_of(r)
    assert r.status_code in (400, 404)
    assert "gpt-99" in RESULTS["unknown_model"]["message"]


def test_empty_messages_returns_400():
    r, _ = call({"model": MODEL, "messages": []})
    RESULTS["empty_messages"] = error_of(r)
    assert r.status_code == 400


def test_huge_max_tokens_rejected_or_capped():
    r, _ = call(say_hi(max_tokens=10_000_000))
    RESULTS["huge_max_tokens"] = error_of(r) if r.status_code != 200 else {"status": 200, "note": "accepted and capped"}
    assert r.status_code in (200, 400)


def test_error_schema_is_consistent():
    r, _ = call({"model": "gpt-99", "messages": [{"role": "user", "content": "Hi"}]})
    err = r.json().get("error")
    assert isinstance(err, dict)
    for field in ("message", "type", "code"):
        assert field in err, f"error.{field} missing"


# ---------- cost ----------

def test_cost_report_10_calls():
    rows = []
    for _ in range(10):
        r, secs = call(say_hi())
        u = r.json()["usage"]
        rows.append({"prompt": u["prompt_tokens"], "completion": u["completion_tokens"],
                     "total": u["total_tokens"], "seconds": secs})
    tin = sum(x["prompt"] for x in rows)
    tout = sum(x["completion"] for x in rows)
    per_call = (tin * PRICE_IN + tout * PRICE_OUT) / 1_000_000 / len(rows)
    RESULTS["cost_report"] = {"calls": rows,
                              "total_tokens_10_calls": sum(x["total"] for x in rows),
                              "min_total": min(x["total"] for x in rows),
                              "max_total": max(x["total"] for x in rows),
                              "usd_per_call": round(per_call, 8),
                              "usd_per_month_at_1000_per_day": round(per_call * 1000 * 30, 4)}
    print("\nCOST REPORT:", json.dumps({k: v for k, v in RESULTS["cost_report"].items() if k != "calls"}))
    assert all(x["total"] < 100 for x in rows)
