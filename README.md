# From assertEquals() to AI Evals

> Same input. Same output. Ten years of my test cases are built on that one rule.
> Then I started learning to test AI.

I'm a Senior SDET with about 10 years of UI, API and performance testing. This repo is my public learning journal as I learn to test AI systems: LLMs, chatbots, RAG pipelines and agents.

For every session I publish:

- **Notes**: what I learned, what I tried, and what confused me
- **Assignments**: prompts, configs, test code and screenshots
- **A write-up** on [Medium](https://medium.com/@amrutalohabare) and a short post on LinkedIn

All assignments are done on open, public platforms and public AI tools. No work code or company systems are used here.

---

## Journey index

| Session | Topic | Key lesson | Notes |
|------|-------|------------|-------|
| 1 | What is AI/ML, from a tester's view | An LLM predicts what *sounds* right. It doesn't know what *is* right. | [week-01](./week-01-what-is-ai/) |
| 2 | Tokens, probabilities and temperature | Temperature changes the words, not whether the bot follows its rules. | [session-02](./session-02-tokens-temperature/) |
| 3 | AI architecture: what we actually test | Know the type (LLM, RAG, agent) before you write a single test. | [session-03](./session-03-ai-architectures/) |
| 4 | Prompt engineering fundamentals | A prompt with all 6 parts can still break; test what the rules don't say. | [session-04](./session-04-prompt-engineering/) |
| 5 | Prompt failure classification | The most dangerous bug can be the most helpful-sounding answer. | [session-05](./session-05-prompt-failure-classification/) |
| 6 | Structured outputs and output validation | Valid JSON isn't reliable JSON; check structure, schema, types and values on every run. | [session-06](./session-06-structured-outputs/) |
| 7 | Your first automated eval (promptfoo) | Pair every fast string check with a meaning check; a string check alone can pass a wrong answer and fail a right one. | [session-07](./session-07-first-automated-eval/) |
| 8 | LLM-as-judge and custom rubrics (promptfoo) | A rubric is part of the test: one clear yes/no question, a judge that isn't under test, and run it more than once. | [session-08](./session-08-llm-as-judge/) |
| 9 | DeepEval basics: pytest for LLMs | A score is only as meaningful as the test case behind it: faithfulness passed a number that wasn't in the context. | [session-09](./session-09-deepeval-basics/) |
| 10 | DeepEval in practice: hallucination, toxicity and bias metrics | Know which way a score points, and give every safety test a chance to fail. | [session-10](./session-10-deepeval-in-practice/) |
| 11 | Hallucination detection: techniques and automation | Measure a hallucination rate, then read the answers behind it: the 0% hid a real one and the 20% held a false alarm. | [session-11](./session-11-hallucination-detection/) |
| 12 | RAG testing fundamentals | First ask whether the right document was retrieved; and faithfulness can't see what a bot adds. | [session-12](./session-12-rag-testing-fundamentals/) |
| 13 | LLM API testing | Test the pipe before the words, and never set a token budget on the edge of normal output: my check flipped between 19 and 20 tokens. | [session-13](./session-13-llm-api-testing/) |
| 14 | Chatbot UI testing with Playwright | _coming soon_ | |

---

## What I'm learning to test for

| Problem | What it looks like | How it's tested |
|---------|--------------------|-----------------|
| Hallucination | A confident, well-written, wrong answer | Grounding checks, hallucination metrics |
| Non-determinism | Same input, different output every run | Semantic checks instead of exact matches |
| Prompt injection | Users overriding instructions in plain English | Adversarial prompts, red teaming |

## Tools covered along the way

`promptfoo` · `DeepEval` · `pytest` · `Playwright` · `LangChain` · `OpenAI API`

---

## Follow along

- Medium: [@amrutalohabare](https://medium.com/@amrutalohabare), weekly posts on AI tools for QA engineers
- GitHub: [@AmrutaLohabare](https://github.com/AmrutaLohabare)

If you're a tester moving into AI, star the repo and follow along. Feedback and questions are welcome in Issues.
