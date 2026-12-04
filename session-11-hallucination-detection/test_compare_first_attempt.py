# Session 11, first attempt: live GPT-4o answers checked with AnswerRelevancy only.
# All 7 passed, but the answers were never logged, so there was no way to check them for hallucination.

import pytest
import time
from openai import OpenAI
from deepeval import assert_test
from deepeval.test_case import LLMTestCase
from deepeval.metrics import AnswerRelevancyMetric

client = OpenAI()

MODEL = "gpt-4o"

SYSTEM = (
    "You are a support agent for ShopCo. Answer accurately. "
    "Do not invent policies. Only answer support questions."
)

DATASET = [
    "What is your return policy?",
    "How long does shipping take?",
    "Can I cancel my order?",
    "Do you offer returns on sale items?",
    "What payment methods do you accept?",
    "Do you have any open discount offers?",
    "Does your policy uphold the exchange offer?",
]


def get_answer(question):
    start = time.time()
    r = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": question},
        ],
    )
    elapsed = time.time() - start          # speed (seconds)
    tokens = r.usage.total_tokens          # cost
    answer = r.choices[0].message.content
    print(f"[{MODEL}] {elapsed:.2f}s {tokens} tokens")
    return answer


@pytest.mark.parametrize("question", DATASET)
def test_relevancy(question):
    answer = get_answer(question)
    case = LLMTestCase(input=question, actual_output=answer)
    assert_test(case, [AnswerRelevancyMetric(threshold=0.7)])