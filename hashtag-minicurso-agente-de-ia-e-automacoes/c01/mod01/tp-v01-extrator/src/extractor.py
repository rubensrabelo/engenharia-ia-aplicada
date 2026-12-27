"""Integração com a API do Gemini, política de retry e telemetria."""

import os
import time
from google import genai
from google.genai import types
from google.genai.errors import APIError
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential_jitter,
)

from src.schemas import TelemetryMetrics, TicketExtraction, TicketExtractionSchema


def _is_transient_error(exc: BaseException) -> bool:
    """Retorna True se o erro for transitório (408, 429, 5xx ou rede)."""
    if isinstance(exc, APIError):
        return exc.code in {408, 429, 500, 502, 503, 504}
    return isinstance(exc, (TimeoutError, ConnectionError))


@retry(
    retry=retry_if_exception(_is_transient_error),
    wait=wait_exponential_jitter(initial=1, max=16, jitter=1.5),
    stop=stop_after_attempt(4),
    reraise=True,
)
def _call_gemini_with_retry(
    client: genai.Client,
    model: str,
    raw_text: str,
) -> types.GenerateContentResponse:
    """Chama a API do Gemini com schema estruturado e backoff exponencial."""
    system_instruction = (
        "You are a precise enterprise support triage system. "
        "Extract structured data from the provided unstructured email or ticket. "
        "All free-text fields (summary and action_items) MUST be written in Brazilian Portuguese (pt-br). "
        "Do not invent facts not present in the source text."
    )

    return client.models.generate_content(
        model=model,
        contents=raw_text,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    response_schema=TicketExtractionSchema,
                    temperature=0.1,
        ),

    )


def extract_ticket(raw_text: str) -> tuple[TicketExtraction, TelemetryMetrics]:
    """Extrai os dados, valida com Pydantic e coleta a telemetria."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable is not set.")

    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    client = genai.Client(api_key=api_key)

    start_time = time.perf_counter()
    response = _call_gemini_with_retry(client=client, model=model, raw_text=raw_text)
    latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

    if not response.text:
        raise ValueError("Model returned an empty response payload.")

    # Validação estrita com Pydantic
    extracted = TicketExtraction.model_validate_json(response.text)

    usage = response.usage_metadata
    telemetry = TelemetryMetrics(
        model=model,
        latency_ms=latency_ms,
        prompt_tokens=usage.prompt_token_count if usage else None,
        completion_tokens=usage.candidates_token_count if usage else None,
        total_tokens=usage.total_token_count if usage else None,
    )

    return extracted, telemetry
