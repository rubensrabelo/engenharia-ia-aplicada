"""Barreira determinística de pré-validação antes de acionar a API do LLM."""

import re
from pydantic import BaseModel, ConfigDict, EmailStr, Field, TypeAdapter, ValidationError, field_validator

EMAIL_ADAPTER = TypeAdapter(EmailStr)
CANDIDATE_EMAIL_REGEX = re.compile(r"\S+@\S+")


class RawTicketInput(BaseModel):
    """Valida se o texto bruto possui tamanho mínimo e um e-mail válido."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    raw_text: str = Field(..., min_length=15)

    @field_validator("raw_text")
    @classmethod
    def must_contain_valid_email(cls, value: str) -> str:
        """Exige ao menos um endereço de e-mail válido segundo o Pydantic EmailStr."""
        candidates = CANDIDATE_EMAIL_REGEX.findall(value)
        for candidate in candidates:
            cleaned = candidate.strip("<>()[],;:\"'")
            try:
                EMAIL_ADAPTER.validate_python(cleaned)
                return value
            except ValidationError:
                continue

        raise ValueError("Input must contain at least one valid sender email address.")
