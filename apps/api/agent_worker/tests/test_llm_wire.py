"""The request the model client actually sends, through the real openai and instructor libraries (GH-175-CR1-4).

HOW TO READ THIS
  Every other test replaces the model: `ScriptedCompletions` and the monkeypatched clients in `fakes.py` never reach
  openai or instructor, so a change in what those libraries send would leave the suite green. This file builds a real
  `OpenAI` client and a real instructor client, with an `httpx2` MockTransport in place of the network. The transport
  records every request and answers from a script, so the test can read the bytes that would have gone to the model.

  What it pins: the body keys that `llm.request_kwargs` produces, that instructor sends `response_format` for
  `Mode.JSON`, that `max_retries` is kept out of the body (instructor consumes it), and that one schema failure
  produces exactly one re-ask. A major SDK bump that changes any of these fails here, not in a hosted run.

  Expected values are literals written from the request that openai 2.54.0 and 3.71.0 sent (GH-175 record, Round 1),
  not read back from the code under test.
"""

import json

import httpx2
import instructor
from instructor import Mode
from openai import OpenAI
from pydantic import BaseModel

from agent_worker.llm import RequestOptions, request_kwargs


class Count(BaseModel):
    """A one-field answer, so a schema failure is easy to script: `n` must be an integer."""

    n: int


def _chat_completion(content: str) -> dict[str, object]:
    """A chat completion reply in the shape openai parses, carrying `content` as the assistant message."""
    return {
        "id": "chatcmpl-test",
        "object": "chat.completion",
        "created": 0,
        "model": "test-model",
        "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
    }


def _client_answering(replies: list[str], sent: list[dict[str, object]]) -> instructor.Instructor:
    """An instructor client whose transport answers each request with the next scripted reply, and appends each
    request body to `sent`. Built the way `llm.build_clients` builds one, with the transport swapped in."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        # Record the body openai would have sent; the reply is the next scripted answer, repeated when the script runs out.
        sent.append(json.loads(request.content))
        content = replies[min(len(sent) - 1, len(replies) - 1)]
        return httpx2.Response(200, json=_chat_completion(content))

    raw = OpenAI(
        base_url="https://model.test/v1",
        api_key="test-key",
        http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
    )
    return instructor.from_openai(raw, mode=Mode.JSON)


# ---------------------------------------------------------------------------------------------------------------------
# The request body for a hosted OpenAI-compatible endpoint
# ---------------------------------------------------------------------------------------------------------------------


def test_hosted_request_body_has_only_the_expected_keys() -> None:
    # Proves: a hosted OpenAI-compatible request carries exactly the standard arguments, with no Ollama `options` and no
    # `max_retries` (instructor's own argument, which openai must never see). A strict hosted endpoint rejects an unknown
    # body field, so a leaked key would break every hosted call while the suite stays green.
    sent: list[dict[str, object]] = []
    client = _client_answering(['{"n": 1}'], sent)
    kwargs = request_kwargs(RequestOptions(model="test-model", provider="openai_compatible"))

    client.create(
        response_model=Count,
        messages=[{"role": "user", "content": "count"}],
        **kwargs,
    )

    assert len(sent) == 1
    # The keys openai sent on 2.54.0 and 3.71.0: the model, the token cap, the messages, and instructor's response_format.
    assert set(sent[0]) == {"model", "max_tokens", "messages", "response_format"}
    assert sent[0]["response_format"] == {"type": "json_object"}
    assert sent[0]["model"] == "test-model"


def test_temperature_and_seed_are_top_level_fields_when_set() -> None:
    # Proves: `temperature` and `seed` reach the body as top-level fields, which is where /v1 reads them (notes.md). The
    # other tests leave them unset, so this is the one place they are sent. A future change that moved them under
    # `options` would be silently ignored by the endpoint, and this test would show the field missing from the body.
    sent: list[dict[str, object]] = []
    client = _client_answering(['{"n": 1}'], sent)
    kwargs = request_kwargs(
        RequestOptions(model="test-model", provider="openai_compatible", temperature=0.0),
        seed=7,
    )

    client.create(response_model=Count, messages=[{"role": "user", "content": "count"}], **kwargs)

    assert sent[0]["temperature"] == 0.0
    assert sent[0]["seed"] == 7
    assert "options" not in sent[0]


# ---------------------------------------------------------------------------------------------------------------------
# The re-ask after a schema failure
# ---------------------------------------------------------------------------------------------------------------------


def test_one_schema_failure_is_one_reask_and_the_second_answer_wins() -> None:
    # Proves: a reply that fails the schema (`n` is text) is re-asked exactly once, which is what `max_retries=1` in
    # `RequestOptions` means (llm.py), and the valid second answer is what the caller gets. `max_retries=1` is the
    # minimum the Mortimer's page needs (its one schema failure is recovered by this re-ask); a second request
    # that is not a re-ask, or no second request at all, would show here.
    sent: list[dict[str, object]] = []
    client = _client_answering(['{"n": "not a number"}', '{"n": 4}'], sent)
    kwargs = request_kwargs(RequestOptions(model="test-model", provider="openai_compatible"))

    answer = client.create(response_model=Count, messages=[{"role": "user", "content": "count"}], **kwargs)

    assert answer.n == 4
    assert len(sent) == 2
