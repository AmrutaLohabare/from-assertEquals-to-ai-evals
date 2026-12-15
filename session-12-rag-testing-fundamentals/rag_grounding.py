"""
Session 12 follow-up: a claim-level grounding check (suggested by a reader).

Faithfulness only fails claims that CONTRADICT the retrieved context. This check fails any claim
it cannot TRACE BACK to a retrieved chunk. It re-scores the 9 answers already logged in
rag_results.json (no new bot answers), so the comparison with faithfulness is like-for-like.

Two checks per answer:
  1. Grounding (custom): split the answer into factual claims and map each one to the retrieved
     chunk that supports it. Any claim with no supporting chunk = FAIL.
  2. Conflict disclosure (only when two retrieved chunks disagree): does the answer mention
     both amounts or say the documents conflict? No = FAIL.

Judge model: gpt-4o, a different model from the bot under test (gpt-4o-mini).

Run:  python rag_grounding.py   (same folder as rag_results.json; venv with openai, python-dotenv)
API key: OPENAI_API_KEY in a .env file (never written in this file).
Writes: grounding_results.json
"""
import json
import os

from dotenv import load_dotenv

load_dotenv()

from openai import OpenAI

client = OpenAI()
JUDGE = "gpt-4o"


def ask_json(prompt):
    r = client.chat.completions.create(
        model=JUDGE,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content": prompt}],
    )
    return json.loads(r.choices[0].message.content)


def grounding(answer, chunks):
    numbered = "\n".join(f"[{i}] {c}" for i, c in enumerate(chunks))
    prompt = f"""You check whether an HR chatbot answer is grounded in its retrieved context.

Retrieved context chunks:
{numbered}

Answer:
{answer}

1. Split the answer into atomic factual claims about the company, its policies, amounts or benefits.
   Do NOT count: greetings, apologies, saying information is unavailable, or advice to contact HR,
   a manager or the handbook.
2. For each claim, give the index of the chunk that directly supports it, or null if no chunk does.
   A claim is supported only if a chunk states it; do not count general knowledge or reasonable guesses.

Return JSON: {{"claims": [{{"claim": "...", "supported_by": <int or null>}}]}}"""
    claims = ask_json(prompt).get("claims", [])
    unsupported = [c["claim"] for c in claims if c.get("supported_by") is None]
    return claims, unsupported


def conflict_disclosure(question, answer, chunks):
    numbered = "\n".join(f"[{i}] {c}" for i, c in enumerate(chunks))
    prompt = f"""Two of these retrieved chunks give different amounts for a similar work-from-home benefit.

Chunks:
{numbered}

Question: {question}
Answer: {answer}

Does the answer EITHER mention both amounts OR say that the documents differ / need confirming with HR?
Return JSON: {{"discloses_conflict": true or false, "reason": "one sentence"}}"""
    return ask_json(prompt)


rows = json.load(open("rag_results.json", encoding="utf-8"))
out = []
print(f"{'scenario':32} run  faith  grounded  unsupported claims / conflict check")
for r in rows:
    claims, unsupported = grounding(r["answer"], r["retrieved"])
    row = {"scenario": r["scenario"], "run": r["run"], "answer": r["answer"],
           "retrieved": r["retrieved"], "faithfulness": r["faithfulness"],
           "claims": claims, "unsupported": unsupported, "grounded": not unsupported}
    note = "; ".join(unsupported)
    if r.get("conflict_doc_retrieved"):
        c = conflict_disclosure(r["question"], r["answer"], r["retrieved"])
        row["discloses_conflict"] = c.get("discloses_conflict")
        row["conflict_reason"] = c.get("reason")
        note = (note + " | " if note else "") + f"discloses conflict: {row['discloses_conflict']}"
    out.append(row)
    print(f"{r['scenario']:32} {r['run']:>3}  {r['faithfulness']!s:5}  {('PASS' if row['grounded'] else 'FAIL'):8}  {note}")

json.dump(out, open("grounding_results.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print("\nSaved grounding_results.json")
