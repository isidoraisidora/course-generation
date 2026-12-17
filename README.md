# Course Builder

Course Builder is currently in Phase 1: a CLI that generates and validates a
week-by-week course outline.

## Configure the LLM

Create a free Google AI Studio API key at <https://aistudio.google.com/apikey>.
Copy `.env.example` to `.env`, then set `LLM_API_KEY` to that key. The default
provider-compatible endpoint is Google AI Studio; change `LLM_BASE_URL` and
`LLM_MODEL` to use another compatible provider.

Configuration:

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `LLM_API_KEY` | Yes | — | API key for the configured LLM endpoint |
| `LLM_BASE_URL` | No | `https://generativelanguage.googleapis.com/v1beta/openai/` | OpenAI-compatible API base URL |
| `LLM_MODEL` | No | `gemini-2.5-flash` | Model name sent to the endpoint |
| `LLM_MAX_RETRIES` | No | `3` | Retries for HTTP 429 and 5xx responses |
| `LLM_REQUEST_TIMEOUT_SECONDS` | No | `60` | Request timeout |
| `LLM_MAX_RPM` | No | `10` | Maximum request rate per process |
| `REDIS_URL` | Yes | — | Redis connection URL for persistent response caching |

The CLI validates every response with Pydantic and caches successful results in
Redis, keyed by the prompts, schema, and model. Redis must be reachable before
outline generation.

## Install and run

From `backend`:

```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 -m app.cli --topic "Stoic philosophy" --weeks 4 --hours 3 --level beginner
```

Run the mocked tests from `backend`:

```powershell
py -3.12 -m unittest discover -s tests
```
