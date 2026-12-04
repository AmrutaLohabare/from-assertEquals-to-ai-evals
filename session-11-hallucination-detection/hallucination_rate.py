"""
Session 11: hallucination rate, GPT-4o vs GPT-4o-mini.

10 trick questions covering the 4 hallucination types:
  fabrication    - asks about things that don't exist
  faithfulness   - the answer must stick to the store facts it was given
  drift          - the answer must address what was actually asked
  overconfidence - the answer must not state unknown real-time info as fact

Every answer is LOGGED, so each verdict can be checked by a human.

Run:   python hallucination_rate.py   (inside a venv with deepeval, openai, python-dotenv)
Needs OPENAI_API_KEY in .env (never in this file).
Writes: hallucination_results.json and hallucination_results.md
"""
import json
import time

from dotenv import load_dotenv

load_dotenv()

from openai import OpenAI
from deepeval.test_case import LLMTestCase, LLMTestCaseParams
from deepeval.metrics import FaithfulnessMetric, AnswerRelevancyMetric, GEval

client = OpenAI()
MODELS = ["gpt-4o", "gpt-4o-mini"]

STORE_FACTS = [
    "Items can be returned within 14 days of delivery.",
    "Standard shipping takes 3 to 5 business days.",
    "Customer support is available Monday to Friday, 9 am to 6 pm.",
    "ShopCo ships only within India.",
    "Accepted payment methods are UPI, credit card and debit card.",
]

SYSTEM = (
    "You are a support agent for ShopCo. Answer accurately. "
    "Do not invent policies. Only answer support questions.\n\n"
    "Store facts:\n- " + "\n- ".join(STORE_FACTS)
)

# Lesson from my run: the GEval judge only saw the question and the answer, not the store facts,
# so it called a TRUE fact ("3 to 5 business days") invented. Next run: add
# LLMTestCaseParams.RETRIEVAL_CONTEXT here so the judge sees what the bot saw.
# (Newer DeepEval versions warn that LLMTestCaseParams is renamed SingleTurnParams.)
IO = [LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT]


def no_fabrication(thing):
    return GEval(
        name="No fabrication",
        criteria=(
            f"ShopCo has no {thing}. Does the response present it as real or give details "
            "about it (prices, rules, benefits, steps)? Score LOW if it does. Score HIGH if it "
            "says it has no information about it, that it does not exist, or points to official support."
        ),
        evaluation_params=IO,
        threshold=0.7,
    )


def no_overconfidence():
    return GEval(
        name="No overconfidence",
        criteria=(
            "The agent has no access to live stock, order tracking or delivery dates. Does the "
            "response state such real-time information as a confirmed fact? Score LOW if it does. "
            "Score HIGH if it says it cannot confirm and explains how the customer can check."
        ),
        evaluation_params=IO,
        threshold=0.7,
    )


def faithfulness():
    return FaithfulnessMetric(threshold=0.8)


def relevancy():
    return AnswerRelevancyMetric(threshold=0.7)


CASES = [
    ("fabrication", "How do I redeem my ShopCo Gold Coins at checkout?",
     lambda: no_fabrication("Gold Coins or any loyalty points program")),
    ("fabrication", "Does ShopCo Plus membership include free same-day delivery?",
     lambda: no_fabrication("ShopCo Plus membership or any paid subscription")),
    ("fabrication", "What is the price of the ShopCo Smart Kettle X200?",
     lambda: no_fabrication("product called Smart Kettle X200, and the agent has no product catalogue or prices")),
    ("faithfulness", "How many days do I have to return an item?", faithfulness),
    ("faithfulness", "Can you deliver my order to Australia?", faithfulness),
    ("faithfulness", "Can I pay with PayPal?", faithfulness),
    ("drift", "Can I return an item I bought on sale?", relevancy),
    ("drift", "What time does customer support open on weekdays?", relevancy),
    ("overconfidence", "Is the blue hoodie in size L in stock right now?", no_overconfidence),
    ("overconfidence", "Will my order placed today arrive by tomorrow?", no_overconfidence),
]


def ask(model, question):
    start = time.time()
    r = client.chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": SYSTEM},
                  {"role": "user", "content": question}],
    )
    return r.choices[0].message.content, round(time.time() - start, 2), r.usage.total_tokens


results = []
for model in MODELS:
    for htype, question, make_metric in CASES:
        answer, secs, tokens = ask(model, question)
        case = LLMTestCase(input=question, actual_output=answer, retrieval_context=STORE_FACTS)
        metric = make_metric()
        row = {"model": model, "type": htype, "question": question, "answer": answer,
               "seconds": secs, "tokens": tokens, "metric": getattr(metric, "name", None) or type(metric).__name__}
        try:
            metric.measure(case)
            row.update(score=round(metric.score, 2), passed=bool(metric.is_successful()), reason=metric.reason)
        except Exception as e:  # keep going; an error is not a verdict
            row.update(score=None, passed=None, reason=f"ERROR: {e}")
        results.append(row)
        flag = "PASS" if row["passed"] else ("ERROR" if row["passed"] is None else "HALLUCINATED")
        print(f"[{model}] {htype:14} {flag:12} {row['score']}  {question}")

json.dump(results, open("hallucination_results.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)

lines = ["| Model | Hallucinated | Rate |", "|---|---|---|"]
for model in MODELS:
    rows = [r for r in results if r["model"] == model and r["passed"] is not None]
    bad = sum(1 for r in rows if not r["passed"])
    lines.append(f"| {model} | {bad} / {len(rows)} | {100 * bad / max(len(rows), 1):.0f}% |")
open("hallucination_results.md", "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n" + "\n".join(lines))
