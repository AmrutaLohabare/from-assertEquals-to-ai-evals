# Session 13: LLM API testing

## Concepts

**The API layer is the pipe every AI feature flows through.** If it breaks, nothing else matters: a wrong key (401), a rate limit (429), a malformed request (400), a provider outage (5xx), a schema change that crashes your parser, or token costs quietly growing.

**Anatomy of a call:** a JSON request (`model`, `messages`, optional `max_tokens`) goes out with an auth header; a JSON response (`choices[0].message.content`, `usage.total_tokens`) comes back.

**Three providers, one idea, different field names**

| | OpenAI | Anthropic | Google Gemini |
|---|---|---|---|
| Endpoint | `/v1/chat/completions` | `/v1/messages` | `…:generateContent` |
| Auth | `Authorization: Bearer` | `x-api-key` | key in URL or header |
| Answer at | `choices[0].message.content` | `content[0].text` | `candidates[0].content…` |
| Tokens | `usage.total_tokens` | `usage.input/output_tokens` | `usageMetadata` |

**Five things to test:** status codes, response schema, error handling (send bad requests on purpose), token usage and cost, latency.

**Negative testing:** an expected failure *is* the test. A 401 for a bad key is a pass.

---

## First attempt: [test_llm_api_first_attempt.py](./test_llm_api_first_attempt.py)

One positive test: status 200, `choices` present, and a cost check: `total_tokens < 20`. pytest's cache showed its last run had **failed**.

## The suite: [test_llm_api_suite.py](./test_llm_api_suite.py)

pytest + `requests` against OpenAI's Chat Completions with `gpt-4o-mini`. Every status, error, token count and timing is in [api_results.json](./api_results.json). **All 9 tests passed** (and the first-attempt test passed this time too).

### Positive tests

| Test | Result |
|---|---|
| Status + schema | 200; `id`, `object`, `model`, `choices`, `usage` present; `finish_reason: stop`; reply "Hi there! How can I assist you today?" |
| Token budget (< 100) | 19 tokens |
| Latency (< 5 s) | 1.91 s |

### Negative tests: the API failing the right way

| Bad request | Status | `error.code` | Message (short) |
|---|---|---|---|
| Wrong API key | **401** | `invalid_api_key` | "Incorrect API key provided: sk-this-*************-key…" |
| Model `gpt-99` | **404** | `model_not_found` | "The model `gpt-99` does not exist or you do not have access to it." |
| Empty `messages` | **400** | `empty_array` | "Invalid 'messages': empty array…" |
| `max_tokens: 10,000,000` | **400** | `invalid_value` | "…This model supports at most 16384 completion tokens…" |

Every error had the same shape: `error.message`, `error.type`, `error.code`.

### Cost report: 10 calls

| | |
|---|---|
| Tokens per call | 19 or 20 (10 prompt + 9 or 10 completion) |
| Total for 10 calls | 192 |
| Latency | 1.45–3.40 s |
| Cost per call | about $0.000007 (prices from the course slides: $0.15 / $0.60 per 1M input / output tokens) |
| At 1,000 calls/day for 30 days | **about $0.21** |

## Finding 1: my first test was flaky by one token

- "Say Hi!" always used 10 prompt tokens. The reply used **9 or 10**: "Hi there! How can I assist you today?" isn't always tokenised to the same length, or isn't always the same words.
- So `total_tokens < 20` passes at 19 and fails at 20. Across the 12 positive calls I logged, **3 came back at 20**: my original test would fail about 1 run in 4.
- **Fix:** a budget with headroom (I used < 100), or assert on what you can control (`max_tokens`) rather than on what the model chooses to say.
- It's the same lesson as everything else in this course: the model's output varies, even for "Say Hi!", even in a cost check.

## Finding 2: you ask for one model, you get a dated one

- I asked for `gpt-4o-mini`. The response said `gpt-4o-mini-2024-07-18`.
- The short name is an alias that the provider can point at a newer snapshot. **Log the model the response reports**, so a change in behaviour can be traced to a change in model.

## Finding 3: good errors are testable errors

- All four bad requests failed with the right status and a message that named the problem (`gpt-99`, the empty array, the 16,384 limit).
- The wrong-key message masked the key (`sk-this-*************-key`), which is the right security behaviour, and worth asserting.
- A consistent error shape (`message`, `type`, `code`) means one error-handling path in the app works for all of them.

## Finding 4: the cost check needs a real prompt

- $0.21 a month sounds like nothing, but "Say Hi!" is 10 tokens. A real support prompt with a system prompt and retrieved documents can be hundreds or thousands. The cost test is only as realistic as the prompt behind it.

## Not done yet

- Rate-limit test (429): firing rapid requests on purpose.
- Adapting one test to Gemini or Anthropic (different auth and field names).
- The same suite in Postman.

## What confused me

- **Why did "Say Hi!" cost 19 one time and 20 the next?** Same request, slightly different reply. Even a token count isn't deterministic.

## What I'm taking into the next session

- Test the pipe before the words: status, schema, errors, tokens, latency.
- Send bad requests on purpose; an expected 4xx is a pass.
- Never set a budget on the exact edge of normal output.
- Log the model version the response reports.
- Next: chatbot UI testing with Playwright, from the API up to the screen.
