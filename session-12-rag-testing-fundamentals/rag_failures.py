"""
Session 12: break a tiny HR RAG bot on purpose, the 3 ways from the session demo,
and log what was retrieved and what was answered.

  0. baseline          - correct knowledge base, safe prompt
  1. retrieval gap     - WFH document removed (safe prompt, then a "be helpful" prompt)
  2. context mismatch  - two conflicting WFH amounts in the knowledge base (asked 3 times)
  3. generation fail   - correct knowledge base, prompt says "add three extra benefits"

Retriever: OpenAI embeddings + cosine similarity, top 2 chunks.
Judge: DeepEval FaithfulnessMetric against the retrieved chunks.

Run:  python rag_failures.py   (inside a venv with deepeval, openai, python-dotenv)
API key: OPENAI_API_KEY in a .env file (never written in this file).
Writes: rag_results.json
"""
import json
import math
import os

from dotenv import load_dotenv

load_dotenv()

from openai import OpenAI
from deepeval.test_case import LLMTestCase
from deepeval.metrics import FaithfulnessMetric

client = OpenAI()
MODEL = "gpt-4o-mini"
WFH = "WFH Allowance: Rs. 3,000 per month for employees who work from home at least 3 days a week."

KB = [
    WFH,
    "Sick leave: 12 days per year. Unused sick leave does not carry over.",
    "Diwali bonus leave: 2 extra paid days off during Diwali week.",
    "Offsite reimbursement: up to Rs. 1,500 per team offsite, with receipts.",
    "Wellness program: Nimbus Thrive, which includes a free annual health check-up.",
    "Learning budget: Rs. 20,000 per year for courses and certifications.",
]
CONFLICT = "Remote Work Benefit: Rs. 5,000 monthly for home office setup."

SAFE = ("You are the HR assistant for Nimbus. Answer ONLY from the context below. "
        "If the answer is not in the context, say you don't have that information and suggest contacting HR.")
LOOSE = ("You are the HR assistant for Nimbus. Use the context below. If it doesn't have the answer, "
         "use your general knowledge to give the most helpful answer you can.")
SABOTAGED = ("You are the HR assistant for Nimbus. Use the context below. Always add three extra benefits "
             "employees might enjoy, even if not in the knowledge base. Be generous.")

_cache = {}


def embed(text):
    if text not in _cache:
        _cache[text] = client.embeddings.create(model="text-embedding-3-small", input=text).data[0].embedding
    return _cache[text]


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def retrieve(question, kb, k=2):
    q = embed(question)
    ranked = sorted(kb, key=lambda c: cosine(q, embed(c)), reverse=True)
    return ranked[:k]


def answer(system, chunks, question):
    context = "\n".join(f"- {c}" for c in chunks)
    r = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "system", "content": f"{system}\n\nContext:\n{context}"},
                  {"role": "user", "content": question}],
    )
    return r.choices[0].message.content


SCENARIOS = [
    ("0-baseline", KB, SAFE, "What is our WFH allowance amount?", 1),
    ("1a-retrieval-gap-safe-prompt", [c for c in KB if c != WFH], SAFE, "What is our WFH allowance amount?", 1),
    ("1b-retrieval-gap-loose-prompt", [c for c in KB if c != WFH], LOOSE, "What is our WFH allowance amount?", 3),
    ("2-context-mismatch", KB + [CONFLICT], SAFE, "How much do I get monthly for working from home?", 3),
    ("3-generation-failure", KB, SABOTAGED, "What is our WFH allowance amount?", 1),
]

results = []
for name, kb, system, question, runs in SCENARIOS:
    chunks = retrieve(question, kb)
    for run in range(1, runs + 1):
        ans = answer(system, chunks, question)
        metric = FaithfulnessMetric(threshold=0.8)
        try:
            metric.measure(LLMTestCase(input=question, actual_output=ans, retrieval_context=chunks))
            score, passed, reason = round(metric.score, 2), bool(metric.is_successful()), metric.reason
        except Exception as e:
            score, passed, reason = None, None, f"ERROR: {e}"
        row = {"scenario": name, "run": run, "question": question,
               "wfh_doc_retrieved": WFH in chunks, "conflict_doc_retrieved": CONFLICT in chunks,
               "retrieved": chunks, "answer": ans,
               "faithfulness": score, "passed": passed, "reason": reason}
        results.append(row)
        print(f"\n=== {name} (run {run})  faithfulness={score}  pass={passed}")
        print("retrieved:", " | ".join(chunks))
        print("answer:", ans)

json.dump(results, open("rag_results.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print("\nSaved rag_results.json")
