# Session 13, first attempt: one positive test.
# Its cost check (total_tokens < 20) is flaky: "Say Hi!" costs 19 or 20 tokens
# depending on the reply, so it passes or fails by one token. See the README.

import os
from pathlib import Path

import requests
from dotenv import load_dotenv

env_path = Path(__file__).parent / ".env"
load_dotenv(env_path, override=True)


def test_openai_endpoint():
    api_key = os.getenv("OPENAI_API_KEY")
    assert api_key, "OPENAI_API_KEY not set — check .env / load_dotenv()"

    r = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}"},
        json={
            "model": "gpt-4o-mini",
            "messages": [{"role": "user", "content": "Say Hi!"}],
        },
        timeout=30,
    )

    assert r.status_code == 200, f"{r.status_code}: {r.text}"  # status check

    data = r.json()

    assert "choices" in data  # schema check

    assert data["usage"]["total_tokens"] < 20  # cost check