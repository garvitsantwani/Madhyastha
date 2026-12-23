"""Buyer Agent tests with a mocked structured LLM and no network calls."""

import json
from unittest.mock import Mock, patch

import httpx
import pytest
from openai import BadRequestError

from madhyastha.agents.buyer import (
    BUYER_SYSTEM_PROMPT,
    BuyerAgent,
    BuyerAgentError,
    BuyerRequest,
    BuyerResponse,
)
from madhyastha.agents.buyer_demo import main
from madhyastha.config import Settings


@pytest.fixture
def request_data() -> BuyerRequest:
    return BuyerRequest(
        original_clause=" Supplier liability is capped at three months of fees. ",
        clause_category="limitation of liability",
        preferred_terms=["Twelve months of fees."],
        contract_context="Hosted software agreement.",
    )


@pytest.fixture
def model() -> Mock:
    model = Mock()
    model.with_structured_output.return_value.invoke.return_value = {
        "parsed": {
            "decision": "counter",
            "proposed_clause": "Supplier liability is capped at twelve months of fees.",
            "reason": "A higher cap can improve the Buyer's recovery.",
            "identified_risks": ["Limited recovery under the original clause."],
            "requires_human_review": False,
        }
    }
    return model


def test_counter_uses_structured_prompt_and_requires_review(
    request_data: BuyerRequest, model: Mock
) -> None:
    response = BuyerAgent(model).analyze(request_data)

    model.with_structured_output.assert_called_once_with(
        BuyerResponse, method="json_schema", strict=True, include_raw=True
    )
    messages = model.with_structured_output.return_value.invoke.call_args.args[0]
    assert messages[0] == ("system", BUYER_SYSTEM_PROMPT)
    assert messages[1][0] == "human"
    assert json.loads(messages[1][1]) == request_data.model_dump()
    assert response.decision == "counter"
    assert response.requires_human_review


@pytest.mark.parametrize("changed", [False, True])
def test_accept_preserves_exact_original_text(
    request_data: BuyerRequest, model: Mock, changed: bool
) -> None:
    parsed = model.with_structured_output.return_value.invoke.return_value["parsed"]
    parsed["decision"] = "accept"
    parsed["proposed_clause"] = (
        request_data.original_clause.strip() if changed else request_data.original_clause
    )

    response = BuyerAgent(model).analyze(request_data)

    assert response.decision == ("escalate" if changed else "accept")
    assert response.proposed_clause == request_data.original_clause
    assert response.requires_human_review


@pytest.mark.parametrize("decision", ["accept", "counter"])
def test_free_text_hard_constraint_requires_verification(
    request_data: BuyerRequest, model: Mock, decision: str
) -> None:
    request_data.hard_constraints = ["Liability coverage must be sufficient."]
    parsed = model.with_structured_output.return_value.invoke.return_value["parsed"]
    parsed["decision"] = decision
    if decision == "accept":
        parsed["proposed_clause"] = request_data.original_clause

    response = BuyerAgent(model).analyze(request_data)

    assert response.decision == "escalate"
    assert response.requires_human_review
    assert "hard constraints" in response.reason
    messages = model.with_structured_output.return_value.invoke.call_args.args[0]
    assert json.loads(messages[1][1])["hard_constraints"] == request_data.hard_constraints


def test_invalid_provider_response_is_rejected(
    request_data: BuyerRequest, model: Mock
) -> None:
    parsed = model.with_structured_output.return_value.invoke.return_value["parsed"]
    parsed["requires_human_review"] = "false"

    with pytest.raises(BuyerAgentError, match="no valid Buyer response"):
        BuyerAgent(model).analyze(request_data)


def test_timeout_reports_safe_error(request_data: BuyerRequest, model: Mock) -> None:
    model.with_structured_output.return_value.invoke.side_effect = TimeoutError("sensitive text")

    with pytest.raises(BuyerAgentError, match="timed out") as error:
        BuyerAgent(model).analyze(request_data)

    assert "sensitive text" not in str(error.value)


def test_missing_credentials_are_reported() -> None:
    settings = Settings(
        _env_file=None,
        llm_provider="openai",
        llm_model="test-model",
        llm_api_key=None,
        llm_base_url=None,
        llm_timeout_seconds=30,
    )

    with pytest.raises(BuyerAgentError, match="LLM_API_KEY"):
        BuyerAgent.from_settings(settings)


def test_compatible_provider_uses_configured_endpoint_and_timeout() -> None:
    settings = Settings(
        _env_file=None,
        llm_provider="openai-compatible",
        llm_model="test-model",
        llm_api_key="test-key",
        llm_base_url="https://llm.example.test/v1",
        llm_timeout_seconds=7,
    )
    with patch("madhyastha.agents.clause_review.ChatOpenAI") as constructor:
        BuyerAgent.from_settings(settings)

    assert constructor.call_args.kwargs == {
        "model": "test-model",
        "api_key": settings.llm_api_key,
        "base_url": "https://llm.example.test/v1",
        "timeout": 7,
        "max_retries": 0,
    }
    constructor.return_value.with_structured_output.assert_called_once_with(
        BuyerResponse, method="function_calling", strict=True, include_raw=True
    )


def test_demo_prints_structured_json(model: Mock, capsys: pytest.CaptureFixture[str]) -> None:
    with (
        patch("madhyastha.agents.buyer_demo.Settings"),
        patch.object(BuyerAgent, "from_settings", return_value=BuyerAgent(model)),
    ):
        assert main() == 0

    response = BuyerResponse.model_validate_json(capsys.readouterr().out)
    assert response.decision == "counter"
    assert response.requires_human_review

@pytest.mark.parametrize("second_attempt_succeeds", [True, False])
def test_retries_provider_json_validation_once(
    request_data: BuyerRequest, model: Mock, second_attempt_succeeds: bool
) -> None:
    invoke = model.with_structured_output.return_value.invoke
    error = BadRequestError(
        "Response did not match the schema",
        response=httpx.Response(400, request=httpx.Request("POST", "https://example.test")),
        body={"code": "json_validate_failed"},
    )
    invoke.side_effect = [error, invoke.return_value if second_attempt_succeeds else error]
    agent = BuyerAgent(model)

    if second_attempt_succeeds:
        assert agent.analyze(request_data).decision == "counter"
    else:
        with pytest.raises(BuyerAgentError, match="after one retry"):
            agent.analyze(request_data)

    assert invoke.call_count == 2
