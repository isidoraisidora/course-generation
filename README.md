# Course Builder

Course Builder generates and validates a week-by-week self-study course using
reference material retrieved from Wikipedia and Project Gutenberg. Each week
includes a lesson summary, learning objectives, key concepts, and review
questions. The output includes source citations.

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

For each course topic, the CLI searches Wikipedia for an article extract,
Project Gutenberg for a plain-text book, and arXiv for a research-paper
abstract. It uses whichever sources return usable material, so a course can
still be generated when one or more providers have no matching results or are
unavailable. The available sources' excerpts inform course generation, and
their titles and URLs are included in the output.
The CLI validates every LLM response with Pydantic and caches successful
responses in Redis, keyed by the prompts, schema, and model. Redis must be
reachable before course generation.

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

## Run the API

From `backend`:

```powershell
py -3.12 -m uvicorn app.main:app --reload
```

The browser UI is available at the root URL. The API also exposes `GET /health`
and `POST /courses`. Example request:

```json
{
  "topic": "Stoic philosophy",
  "weeks": 4,
  "weekly_hours": 3,
  "level": "beginner"
}
```

Each generated week contains a short `lesson_summary`, `learning_objectives`,
`key_concepts`, and `review_questions`. Retrieved source titles and URLs are
returned in the course's `sources` list. Generated courses can be saved and
reopened from the separate **My courses** page at <http://localhost:8000/my-courses>.
The library uses this browser's local storage and does not sync across browsers
or devices.

## Run with Docker

From the repository root, create `.env` and set `LLM_API_KEY`:

```powershell
Copy-Item .env.example .env
```

Then build and start the API and Redis:

```powershell
docker compose up --build
```

The browser app is available at <http://localhost:8000>; interactive API docs
are at <http://localhost:8000/docs>. Redis data is stored in a named Docker
volume. Stop the services with `docker compose down`.

## GitHub Actions

The CI workflow runs the backend tests on every push and on pull requests
targeting `main`. After tests pass, it builds the Docker image to verify the
container configuration. It can also be started manually from the Actions tab.
The workflow does not publish the image or deploy the app.
