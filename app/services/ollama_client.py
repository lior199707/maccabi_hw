from __future__ import annotations

import logging
from typing import Any

import httpx
from pydantic import BaseModel, ValidationError

from app.constants import OLLAMA_CHAT_ENDPOINT, OLLAMA_ROLE_SYSTEM, OLLAMA_ROLE_USER
from app.domain.models import LlmResponseError

logger = logging.getLogger(__name__)


class OllamaClient:
    """Chat completions constrained to a JSON schema (Ollama structured outputs)."""

    def __init__(
        self, base_url: str, model: str, temperature: float, context_tokens: int, timeout: float
    ) -> None:
        self._http = httpx.Client(base_url=base_url, timeout=timeout)
        self._model = model
        self._options = {"temperature": temperature, "num_ctx": context_tokens}

    def generate[T: BaseModel](
        self, system: str, user: str, response_model: type[T], schema: dict[str, Any] | None = None
    ) -> T:
        """Return a validated `response_model`. `schema` overrides the model's own JSON schema,
        e.g. to restrict a field to an enum of allowed values for this one call."""
        payload = {
            "model": self._model,
            "messages": [
                {"role": OLLAMA_ROLE_SYSTEM, "content": system},
                {"role": OLLAMA_ROLE_USER, "content": user},
            ],
            "format": schema or response_model.model_json_schema(),
            "options": self._options,
            "stream": False,
        }
        try:
            response = self._http.post(OLLAMA_CHAT_ENDPOINT, json=payload)
            response.raise_for_status()
            content = response.json()["message"]["content"]
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            logger.exception(
                "LLM request failed",
                extra={"llm_model": self._model, "error_type": type(exc).__name__},
            )
            raise
        try:
            return response_model.model_validate_json(content)
        except ValidationError as exc:
            raise LlmResponseError(
                f"{self._model} returned output that violates {response_model.__name__}"
            ) from exc

    def close(self) -> None:
        self._http.close()
