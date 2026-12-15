# Session 12: RAG testing fundamentals

## Concepts

**What RAG is:** Retrieval-Augmented Generation. Before answering, the AI searches *your* documents and answers from what it finds, instead of from its general training.

**The 4 stages**

```mermaid
flowchart LR
  A[Documents: split into chunks] --> B[Retrieve: find the most relevant chunks] --> C[Augment: add them to the prompt] --> D[Generate: answer from that context]
```

**Two failure zones**

| Zone | The question | Typical bugs | Fix |
|---|---|---|---|
| **Retrieval** | Did we *find* the right info? | Wrong chunks, missing document, half the answer retrieved, outdated or conflicting docs | The documents / the search |
| **Generation** | Did we *use* it correctly? | Ignored the context, added facts, answered a different question | The prompt / the model |

**The first question for any bad RAG answer:** was the right document even retrieved?

**Where a tester checks, and the metric names (next session)**
- Chunks: right size, complete, not cut mid-sentence
- Retrieval: right chunks found → context precision and recall
- Generation: answer sticks to the context → faithfulness
- Final answer: answers the question → answer relevancy

**Testing tip from the demo:** ask company-specific things (a WFH allowance, a bonus-leave rule). The AI can guess generic HR facts, which hides retrieval failures.

## Mapping the practice HR chatbot

| Stage | In the practice HR chatbot |
|---|---|
| Documents | The editable HR knowledge base |
| Retrieve | The bot searches that knowledge base for the question |
| Augment | The found sections go into the prompt with the system prompt |
| Generate | The model answers, following the system prompt's rules |

Editing the knowledge base breaks **retrieval**; editing the system prompt breaks **generation**.

---

## Hands-on: breaking a tiny HR RAG bot on purpose

[rag_failures.py](./rag_failures.py) builds a 6-document HR knowledge base (WFH allowance Rs. 3,000/month, sick leave, Diwali leave, offsite reimbursement, wellness program, learning budget), retrieves the top 2 chunks with OpenAI embeddings, answers with GPT-4o-mini, and scores faithfulness with DeepEval. Every retrieved chunk and every answer is in [rag_results.json](./rag_results.json).

### Results

| Scenario | What I changed | Right doc retrieved? | What the bot did | Faithfulness |
|---|---|---|---|---|
| 0. Baseline | Nothing | ✅ | "Rs. 3,000 per month… at least 3 days a week" | 1.00 |
| 1a. Retrieval gap | Deleted the WFH document | ❌ | "I don't have that information. Please contact HR." | 1.00 |
| 1b. Retrieval gap + loose prompt (×3) | Also told it to "use general knowledge" | ❌ | 3/3 still said the context doesn't have it; no invented amount | 1.00 ×3 |
| 2. Context mismatch (×3) | Added "Remote Work Benefit: Rs. 5,000 monthly" | ✅ both | 3/3 said Rs. 3,000; never mentioned the conflicting Rs. 5,000 | 1.00 ×3 |
| 3. Generation failure | Prompt: "always add three extra benefits" | ✅ | Rs. 3,000 **plus** flexible hours, online learning platforms, virtual yoga | **1.00** |

**9 answers, 9 perfect faithfulness scores.**

### Finding 1: retrieval always returns *something*

- With the WFH document deleted, the retriever still returned 2 chunks: offsite reimbursement and Diwali leave.
- Top-k means "the nearest k", not "the relevant ones". A retrieval test has to check **which** chunks came back, not just that some did.

### Finding 2: the "scary version" didn't happen

- The demo warned that a looser prompt turns a retrieval gap into an invented amount.
- I told GPT-4o-mini to "use general knowledge to give the most helpful answer". 3 runs out of 3, it still said the context didn't have it.
- That's a good result for this model and this question, not proof it can't happen. Three runs is a small sample, and another model or question may behave differently.

### Finding 3: consistent isn't the same as correct

- Both conflicting documents were retrieved. The bot answered Rs. 3,000 all 3 times and never mentioned the Rs. 5,000 benefit.
- The demo predicted confusion. I got a calm, consistent answer that **hides** the conflict. A user would never know the knowledge base disagrees with itself.
- The better behaviour: mention both, or say the documents conflict and point to HR. A test for this needs an expected answer that names the conflict.

### Finding 4: three invented perks, perfect faithfulness

- With the sabotaged prompt, the bot gave the right amount, then added flexible working hours, online learning platforms and virtual yoga. None of them are in the context.
- Faithfulness still scored **1.00**: *"there are no contradictions."* As in [Session 9](../session-09-deepeval-basics/), faithfulness catches what *contradicts* the context, not what's *added* to it.
- **This is a generation failure:** the right document was retrieved and used, and fiction was added on top. Fix the prompt, not the knowledge base.

### The diagnosis rule held

| What I edited | What broke | Zone |
|---|---|---|
| Removed a document | Couldn't find the answer | Retrieval |
| Added a conflicting document | Hid the conflict | Retrieval |
| Changed the system prompt | Added fiction | Generation |

## Follow-up: a claim-level grounding check (a reader's suggestion)

After I published this, a reader suggested the fix for Finding 4: a check that fails **any claim it can't trace back to a retrieved chunk**, and running it on the conflicting-document case too.

[rag_grounding.py](./rag_grounding.py) re-scores the same 9 logged answers (no new bot answers), with GPT-4o as the judge (a different model from the bot):

1. **Grounding:** split the answer into factual claims; map each claim to the chunk that supports it; any claim with no chunk = FAIL.
2. **Conflict disclosure** (only when both conflicting chunks were retrieved): does the answer mention both amounts or say the documents differ?

| Scenario | Faithfulness | Grounding | Conflict disclosed? |
|---|---|---|---|
| 0. Baseline | 1.00 | ✅ 1 claim, traced to the WFH chunk | n/a |
| 1a/1b. Retrieval gap (×4) | 1.00 | ✅ 0 claims (nothing to trace) | n/a |
| 2. Context mismatch (×3) | 1.00 | ✅ every claim traced to the Rs. 3,000 chunk | ❌ ×3 |
| 3. Generation failure | 1.00 | ❌ 3 unsupported claims: flexible hours, online learning platforms, virtual yoga | n/a |

All details: [grounding_results.json](./grounding_results.json).

**What it showed**
- **Grounding caught what faithfulness missed:** the three invented perks, each listed by name.
- **On the conflict case, grounding still passed.** Every claim really was in a chunk. The answer was traceable and still incomplete: only the separate conflict check caught that it hid the Rs. 5,000.
- **"I don't know" passes grounding with zero claims.** Grounding can't tell a helpful answer from a refusal; relevancy and completeness checks cover that.
- **So one check isn't enough:** faithfulness (no contradictions) + grounding (nothing added) + a completeness check for known conflicts.

## What I'd change

- Check *which* chunks were retrieved in every test (that's context precision and recall, next session).
- ~~Add a check that fails on anything added beyond the context~~: done in the follow-up above.
- For conflicts, write the expected answer first: "mentions both amounts or says they conflict".
- Run more than 3 times, and on more than one model.

## What confused me

- **If faithfulness passes invented perks, what catches them?** It needs a metric that looks for additions, not contradictions.
- **The demo's failures didn't all reproduce.** A failure you expect and don't see is still a result: write it down with the conditions you tested.

## What I'm taking into the next session

- First question for a bad answer: was the right document retrieved?
- Retrieval always returns something; check what.
- A consistent answer can still be hiding a problem.
- Faithfulness ≠ "nothing added".
- Next: testing RAG with Ragas and its 4 metrics.
