import hashlib
import json
import random
import re
import sys
import threading
import time
from typing import TypeVar

from openai import APIStatusError, OpenAI
from pydantic import BaseModel, ValidationError
from redis import Redis

from app.settings import Settings

OutputModel = TypeVar("OutputModel", bound=BaseModel)
_FENCED_JSON = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL | re.IGNORECASE)
_THROTTLE_LOCK = threading.Lock()
_NEXT_REQUEST_AT = 0.0
_CACHE_PREFIX = "course-builder:llm:"


def _log_retry(*, reason: str, attempt: int, delay_seconds: float) -> None:
    print(
        json.dumps(
            {
                "event": "llm_retry",
                "reason": reason,
                "attempt": attempt,
                "delay_seconds": round(delay_seconds, 3),
            }
        ),
        file=sys.stdout,
        flush=True,
    )


def _throttle(max_rpm: int) -> None:
    global _NEXT_REQUEST_AT

    interval = 60.0 / max_rpm
    with _THROTTLE_LOCK:
        now = time.monotonic()
        delay = max(0.0, _NEXT_REQUEST_AT - now)
        _NEXT_REQUEST_AT = max(now, _NEXT_REQUEST_AT) + interval
    if delay:
        time.sleep(delay)


def _cache_key(
    *,
    system_prompt: str,
    user_prompt: str,
    schema: type[BaseModel],
    model: str,
    base_url: str,
) -> str:
    identity = json.dumps(
        {
            "model": model,
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
            "schema": schema.model_json_schema(),
            "base_url": base_url,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()
    return f"{_CACHE_PREFIX}{digest}"


def _request_with_retries(
    *,
    client: OpenAI,
    settings: Settings,
    system_prompt: str,
    user_prompt: str,
) -> str:
    transient_retries = 0
    json_mode = True
    while True:
        _throttle(settings.llm_max_rpm)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        try:
            if json_mode:
                response = client.chat.completions.create(
                    model=settings.llm_model,
                    messages=messages,
                    response_format={"type": "json_object"},
                )
            else:
                response = client.chat.completions.create(
                    model=settings.llm_model,
                    messages=messages,
                )
            content = response.choices[0].message.content
            return content if isinstance(content, str) else ""
        except APIStatusError as error:
            if json_mode and error.status_code == 400 and _json_mode_unsupported(error):
                json_mode = False
                _log_retry(reason="json_mode_unsupported", attempt=1, delay_seconds=0)
                continue
            retryable = error.status_code == 429 or 500 <= error.status_code < 600
            if not retryable or transient_retries >= settings.llm_max_retries:
                raise

            transient_retries += 1
            delay = random.uniform(0, min(2**transient_retries, 30))
            _log_retry(
                reason=f"http_{error.status_code}",
                attempt=transient_retries,
                delay_seconds=delay,
            )
            time.sleep(delay)


def _json_mode_unsupported(error: APIStatusError) -> bool:
    body = error.body
    if not isinstance(body, dict):
        return False
    details = body.get("error")
    message = details.get("message", "") if isinstance(details, dict) else ""
    message = str(message).lower()
    return "response_format" in message and (
        "unsupported" in message or "not support" in message
    )


def _parse_and_validate(content: str, schema: type[OutputModel]) -> OutputModel:
    match = _FENCED_JSON.match(content)
    json_text = match.group(1) if match else content
    value = json.loads(json_text)
    return schema.model_validate(value)


def generate_json(
    system_prompt: str,
    user_prompt: str,
    schema: type[OutputModel],
) -> OutputModel:
    settings = Settings()
    cache_key = _cache_key(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        schema=schema,
        model=settings.llm_model,
        base_url=settings.llm_base_url,
    )
    cache = Redis.from_url(settings.redis_url, decode_responses=True)
    cached = cache.get(cache_key)
    if cached is not None:
        return schema.model_validate_json(cached)

    client = OpenAI(
        api_key=settings.llm_api_key.get_secret_value(),
        base_url=settings.llm_base_url,
        timeout=settings.llm_request_timeout_seconds,
        max_retries=0,
    )
    correction_prompt = user_prompt
    for correction_attempt in range(2):
        content = _request_with_retries(
            client=client,
            settings=settings,
            system_prompt=system_prompt,
            user_prompt=correction_prompt,
        )
        try:
            result = _parse_and_validate(content, schema)
        except (json.JSONDecodeError, ValidationError, ValueError) as error:
            if correction_attempt == 1:
                raise ValueError(
                    "The model returned invalid JSON after one correction attempt."
                ) from error
            correction_prompt = (
                f"{user_prompt}\n\nYour previous response was invalid: {error}\n"
                "Return corrected JSON only, matching the required schema."
            )
            _log_retry(reason="invalid_json_or_schema", attempt=1, delay_seconds=0)
            continue

        cache.set(cache_key, result.model_dump_json())
        return result

    raise RuntimeError("JSON generation ended without a validated response.")
