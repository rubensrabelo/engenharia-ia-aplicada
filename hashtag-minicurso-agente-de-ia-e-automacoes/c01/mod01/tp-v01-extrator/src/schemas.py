"""Modelos Pydantic estritos e Enums do domínio."""

from enum import Enum
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class TicketCategory(str, Enum):
    """Categorias possíveis do chamado."""

    BILLING = "billing"
    TECHNICAL_ISSUE = "technical_issue"
    ACCOUNT_ACCESS = "account_access"
    FEATURE_REQUEST = "feature_request"
    OTHER = "other"


class TicketUrgency(str, Enum):
    """Níveis de urgência do chamado."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TicketExtractionSchema(BaseModel):
    """Esquema base enviado para a API do Gemini (sem additionalProperties)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    sender: EmailStr = Field(
        ...,
        min_length=3,
        description="Nome ou e-mail do remetente do chamado.",
    )
    category: TicketCategory = Field(
        ...,
        description="Categoria principal da solicitação.",
    )
    urgency: TicketUrgency = Field(
        ...,
        description="Nível de urgência baseado no impacto e tom da mensagem.",
    )
    summary: str = Field(
        ...,
        min_length=10,
        max_length=300,
        description="Resumo direto em português (pt-br) do problema principal.",
    )
    action_items: list[str] = Field(
        ...,
        min_length=1,
        description="Lista de ações concretas em português (pt-br) para resolver o chamado.",
    )


class TicketExtraction(TicketExtractionSchema):
    """Contrato estrito de saída validado localmente pelo Pydantic."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)



class TelemetryMetrics(BaseModel):
    """Métricas de execução e consumo de tokens."""

    model_config = ConfigDict(extra="forbid")

    model: str
    latency_ms: float
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
