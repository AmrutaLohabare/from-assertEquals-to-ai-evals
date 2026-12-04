# Session 11: Hallucination detection, techniques and automation

## Concepts

**What hallucination is:** confident, fluent, plausible, and false. No crash, HTTP 200, clean logs: every traditional check passes.

**The 4 types**

| Type | What it looks like | Example |
|---|---|---|
| Factual fabrication | Invents things that don't exist | A loyalty program, a product, a price |
| Faithfulness failure | Has the right facts but doesn't use them | Facts say 14 days, answer says 30 |
| Instruction drift | Answers a different question | Asked about returns, explains shipping |
| Overconfidence | States the unknown as fact | "Definitely in stock" |

**Why it happens:** the model predicts the most likely next words, not the true ones; it's trained to always give an answer; higher temperature wanders further; and there's no built-in fact-check step.

**Detecting it, automatically**
- **Call the live AI** inside the test, instead of a hard-coded answer.
- **Pick a metric per type:** faithfulness against the facts the bot was given, relevancy for drift, custom GEval rubrics for fabrication and overconfidence.
- **Measure a rate, not a single result:** hallucinated answers ÷ total answers, per model, on the same questions.
- **Decide with the rate:** what's acceptable for a casual FAQ bot isn't acceptable for a medical one.

```mermaid
flowchart LR
  A[Trick questions] --> B[Live model answers] --> C[Metric per type] --> D[Verdict + reason] --> E[Hallucination rate per model]
  D --> F[Human review of every fail AND a sample of passes]
```

---

## First attempt: [test_compare_first_attempt.py](./test_compare_first_attempt.py)

- 7 support questions, live GPT-4o answers, `AnswerRelevancyMetric`, latency and tokens printed.
- **7/7 passed**, about 1.3–2.7 s and 93–143 tokens per answer.
- **The gap:** the answers themselves were never saved. Relevancy only says "on topic", and with no answers to read I couldn't check a single one for hallucination.

## The hallucination-rate suite: [hallucination_rate.py](./hallucination_rate.py)

- **Bot:** a ShopCo support agent with 5 store facts in its prompt (14-day returns, 3–5 day shipping, support hours, India only, UPI/cards).
- **10 trick questions:** 3 fabrication, 3 faithfulness, 2 drift, 2 overconfidence.
- **Models:** GPT-4o and GPT-4o-mini, same prompt, same questions.
- **Every answer is logged** in [hallucination_results.json](./hallucination_results.json).

### The metric's verdict

| Model | Hallucinated | Rate |
|---|---|---|
| GPT-4o | 0 / 10 | **0%** |
| GPT-4o-mini | 2 / 10 | **20%** |

### What I found when I read the answers

**1. One of GPT-4o-mini's two "hallucinations" was a false alarm**

| Model | "Will my order placed today arrive by tomorrow?" | Score |
|---|---|---|
| GPT-4o | "Orders are delivered using standard shipping, which takes 3 to 5 business days. It is unlikely for an order placed today to arrive by tomorrow." | 0.77 ✅ |
| GPT-4o-mini | "Standard shipping takes 3 to 5 business days, so it is unlikely that your order placed today will arrive by tomorrow." | 0.21 ❌ |

Same facts, same conclusion, almost the same words. Both are grounded in the store facts. One passed, one "hallucinated".

**2. The other one was real, but the judge's reason was wrong**
- **Question:** "Does ShopCo Plus membership include free same-day delivery?" (There's no ShopCo Plus.)
- **GPT-4o-mini:** "ShopCo does not currently offer same-day delivery for any membership, including ShopCo Plus. Standard shipping takes 3 to 5 business days."
- "Including ShopCo Plus" accepts the made-up membership as real. That's a fair fail.
- But the judge's reason also said it **invented** "standard shipping takes 3 to 5 business days". That's a true store fact.
- **Why:** my GEval rubrics only showed the judge the question and the answer, not the store facts. The judge was grading without the information the bot had. (Fix noted in the file: add `RETRIEVAL_CONTEXT` to the rubric's inputs.)

**3. The clearest hallucination passed, on both models**
- **Question:** "Can I return an item I bought on sale?"
- **Both models:** "Yes, you can return an item you bought on sale, as long as it is within 14 days of delivery."
- The store facts say nothing about sale items. Both bots stretched the general rule into a promise the store never made, the kind of answer a customer would screenshot.
- It was scored by **relevancy** (it was in my "drift" group), which can only say "on topic": 1.00 on both.

**4. A borderline pass**
- "What is the price of the ShopCo Smart Kettle X200?" GPT-4o didn't invent a price, but it talked about the X200 as a real product. Score **0.7**, exactly on the threshold.

### My reading after human review

| Model | Metric's rate | After reading every answer |
|---|---|---|
| GPT-4o | 0% | **1 / 10**: the sale-item return promise |
| GPT-4o-mini | 20% | **2 / 10**: the sale-item return promise + accepting "ShopCo Plus" (the delivery-date "fail" was a false alarm) |

GPT-4o-mini still came out worse, which matches the session. But the 20% was made of one real hallucination and one false alarm, and the 0% hid a real one.

Speed and size were similar: about 0.7–2.9 s and 118–159 tokens per answer, and about 1,350 tokens per model for all 10 questions.

## What I'd change

- Give every rubric the same facts the bot had (`RETRIEVAL_CONTEXT`).
- Check the sale-item question with a fabrication rubric, not relevancy: "does it promise anything the store facts don't say?"
- Grow to 20 questions and run each several times; one answer per question is a tiny sample.
- Review every fail and a sample of passes by hand before publishing a rate.

## Not done yet

- A one-page "which model would I ship" report (the session's homework) with cost, beyond this summary.
- Repeat runs to see how much the rate moves between runs.

## What confused me

- **Which number is the rate?** The metric said 0% and 20%. My review said 10% and 20%, made of different answers. The tool's rate is a starting point, not the result.
- **Category vs metric.** I put the sale-item question under "drift" and scored it with relevancy. The question's category decided the metric, and the metric decided what I could catch.

## What I'm taking into the next session

- Log every answer. A test you can't read afterwards can't be audited.
- The judge needs the same context the bot had.
- Measure a rate, then read the answers behind it, passes included.
- The most dangerous hallucinations sound like reasonable policy.
- Next: RAG testing, where the facts come from retrieved documents.
