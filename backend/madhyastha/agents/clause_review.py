"""Shared logic for contract clause review agents."""

from typing import Literal, Self

from langchain_openai import ChatOpenAI
from openai import APIConnectionError, APIError, APIStatusError, APITimeoutError
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from madhyastha.config import NonEmptyText, Settings

class ClauseRequest(BaseModel):
    """Clause text and a party's negotiation instructions."""

    original_clause: str
    clause_category: NonEmptyText
    preferred_terms: list[NonEmptyText] = Field(default_factory=list)
    hard_constraints: list[NonEmptyText] = Field(default_factory=list)
    contract_context: NonEmptyText | None = None

    @field_validator("original_clause")
    @classmethod
    def validate_clause(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("original clause must contain text")
        return value


class ClauseResponse(BaseModel):
    """Structured recommendation for human review."""

    model_config = ConfigDict(
        extra="forbid", strict=True, revalidate_instances="always"
    )

    decision: Literal["accept", "counter", "escalate"]
    proposed_clause: str
    reason: str
    identified_risks: list[str]
    requires_human_review: bool

    @field_validator("proposed_clause", "reason")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("value must contain text")
        return value


class ClauseAgentError(RuntimeError):
    """A configuration, provider, or response failure safe to show to the user."""


class ClauseAgent:
    role: str
    system_prompt: str
    response_schema: type[ClauseResponse]
    hard_constraint_owner: str | None = None

    def __init__(
        self,
        model: ChatOpenAI,
        *,
        method: Literal["json_schema", "function_calling"] = "json_schema",
    ) -> None:
        self._model = model.with_structured_output(
            self.response_schema, method=method, strict=True, include_raw=True
        )

    @classmethod
    def from_settings(cls, settings: Settings) -> Self:
        provider = settings.llm_provider.lower()
        if provider not in {"openai", "openai-compatible"}:
            raise ClauseAgentError(
                f"Set LLM_PROVIDER to openai or openai-compatible to run the {cls.role} Agent."
            )
        api_key = settings.llm_api_key
        if not settings.llm_model or api_key is None or not api_key.get_secret_value().strip():
            raise ClauseAgentError("Set LLM_MODEL and LLM_API_KEY in .env or the environment.")

        if provider == "openai-compatible" and settings.llm_base_url is None:
            raise ClauseAgentError("Set LLM_BASE_URL to the hosted provider's HTTPS API URL.")

        model = ChatOpenAI(
            model=settings.llm_model,
            api_key=api_key,
            base_url=(
                str(settings.llm_base_url)
                if provider == "openai-compatible"
                else "https://api.openai.com/v1"
            ),
            timeout=settings.llm_timeout_seconds,
            max_retries=0,
        )
        method = settings.llm_structured_output_method or (
            "function_calling" if provider == "openai-compatible" else "json_schema"
        )
        return cls(model, method=method)

    def analyze(self, request: ClauseRequest) -> ClauseResponse:
        messages = [
            ("system", self.system_prompt),
            ("human", request.model_dump_json()),
            (
                "human",
                "Return one JSON object with decision (accept, counter, or escalate), "
                "proposed_clause (a string), reason (a string), identified_risks "
                "(an array of strings), and requires_human_review (true).",
            ),
        ]
        try:
            try:
                result = self._model.invoke(messages)
            except APIStatusError as exc:
                if exc.code != "json_validate_failed":
                    raise
                # Groq can reject an individual generation that misses the schema.
                messages.append(
                    ("human", "Return only one JSON object matching the response schema.")
                )
                result = self._model.invoke(messages)
            response = self.response_schema.model_validate(result["parsed"])
        except (APITimeoutError, TimeoutError):
            raise ClauseAgentError(
                f"{self.role} Agent request timed out. Check LLM_TIMEOUT_SECONDS."
            ) from None
        except APIConnectionError:
            raise ClauseAgentError(
                "Could not connect to the LLM provider. Check network and URL."
            ) from None
        except APIStatusError as exc:
            if exc.code == "json_validate_failed":
                raise ClauseAgentError(
                    "The provider could not produce a response matching the schema after one retry."
                ) from None
            raise ClauseAgentError(
                f"LLM provider returned HTTP {exc.status_code}. Check the key, model and provider settings."
            ) from None
        except APIError:
            raise ClauseAgentError(f"The LLM provider could not complete the {self.role} request.") from None
        except (ValidationError, TypeError, KeyError):
            raise ClauseAgentError(
                f"The provider declined the request or returned no valid {self.role} response. "
                "Use a model that supports the configured structured output method."
            ) from None

        response.requires_human_review = True
        if response.decision == "accept" and response.proposed_clause != request.original_clause:
            response.decision = "escalate"
            response.proposed_clause = request.original_clause
            response.reason = "The model recommended acceptance but returned changed wording."
        if request.hard_constraints:
            constraint_owner = self.hard_constraint_owner or f"{self.role}'s"
            response.decision = "escalate"
            response.reason = (
                f"A reviewer must verify the {constraint_owner} hard constraints against the clause. "
                "Any returned wording is tentative."
            )
        return response
