import contextlib
import io
import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from pydantic import BaseModel, Field

from app.llm import generate_json
from app.settings import Settings


class Result(BaseModel):
    answer: str = Field(min_length=1)


class FakeAPIStatusError(Exception):
    def __init__(self, message, *, status_code, body=None):
        super().__init__(message)
        self.status_code = status_code
        self.body = body


def response_with(content: str) -> SimpleNamespace:
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
    )


class GenerateJsonTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings(
            llm_api_key="test-key",
            redis_url="redis://cache",
        )
        self.cache = Mock()
        self.cache.get.return_value = None
        self.client = Mock()

    def dependencies(self):
        return (
            patch("app.llm.Settings", return_value=self.settings),
            patch("app.llm.Redis.from_url", return_value=self.cache),
            patch("app.llm.OpenAI", return_value=self.client),
            patch("app.llm._throttle"),
            patch("app.llm.APIStatusError", FakeAPIStatusError),
        )

    def test_parses_fenced_json_and_caches_validated_result(self):
        self.client.chat.completions.create.return_value = response_with(
            '```json\n{"answer":"ready"}\n```'
        )
        settings_patch, redis_patch, openai_patch, throttle_patch, status_patch = self.dependencies()
        with settings_patch, redis_patch, openai_patch, throttle_patch, status_patch:
            result = generate_json("system", "user", Result)

        self.assertEqual(result.answer, "ready")
        self.cache.set.assert_called_once()
        request = self.client.chat.completions.create.call_args.kwargs
        self.assertEqual(request["response_format"], {"type": "json_object"})

    def test_returns_cached_result_without_calling_llm(self):
        self.cache.get.return_value = '{"answer":"cached"}'
        settings_patch, redis_patch, openai_patch, throttle_patch, status_patch = self.dependencies()
        with settings_patch, redis_patch, openai_patch, throttle_patch, status_patch:
            result = generate_json("system", "user", Result)

        self.assertEqual(result.answer, "cached")
        self.client.chat.completions.create.assert_not_called()

    def test_retries_once_with_validation_error(self):
        self.client.chat.completions.create.side_effect = [
            response_with('{"answer":""}'),
            response_with('{"answer":"corrected"}'),
        ]
        settings_patch, redis_patch, openai_patch, throttle_patch, status_patch = self.dependencies()
        output = io.StringIO()
        with (
            settings_patch,
            redis_patch,
            openai_patch,
            throttle_patch,
            status_patch,
            contextlib.redirect_stdout(output),
        ):
            result = generate_json("system", "user", Result)

        self.assertEqual(result.answer, "corrected")
        second_request = self.client.chat.completions.create.call_args_list[1].kwargs
        self.assertIn("previous response was invalid", second_request["messages"][1]["content"])
        self.assertEqual(json.loads(output.getvalue())["reason"], "invalid_json_or_schema")

    def test_retries_once_with_invalid_json(self):
        self.client.chat.completions.create.side_effect = [
            response_with("not json"),
            response_with('{"answer":"corrected"}'),
        ]
        settings_patch, redis_patch, openai_patch, throttle_patch, status_patch = self.dependencies()
        with settings_patch, redis_patch, openai_patch, throttle_patch, status_patch:
            result = generate_json("system", "user", Result)

        self.assertEqual(result.answer, "corrected")
        self.assertEqual(self.client.chat.completions.create.call_count, 2)

    def test_retries_rate_limit_and_logs_structured_record(self):
        rate_limit = FakeAPIStatusError("rate limited", status_code=429)
        self.client.chat.completions.create.side_effect = [
            rate_limit,
            response_with('{"answer":"ready"}'),
        ]
        settings_patch, redis_patch, openai_patch, throttle_patch, status_patch = self.dependencies()
        output = io.StringIO()
        with (
            settings_patch,
            redis_patch,
            openai_patch,
            throttle_patch,
            status_patch,
            patch("app.llm.time.sleep"),
            patch("app.llm.random.uniform", return_value=0.25),
            contextlib.redirect_stdout(output),
        ):
            result = generate_json("system", "user", Result)

        self.assertEqual(result.answer, "ready")
        self.assertEqual(json.loads(output.getvalue())["reason"], "http_429")
        self.assertNotIn("test-key", output.getvalue())


if __name__ == "__main__":
    unittest.main()
