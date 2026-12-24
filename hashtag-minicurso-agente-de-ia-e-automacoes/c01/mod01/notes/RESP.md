# Módulo 1 — Respostas dos Exercícios e Feedback

## Questão 01 — Contratos (JSON via prompt vs. JSON mode vs. Structured Outputs)

**Minha resposta (revisada):**
O problema de apenas pedir `"responda apenas em JSON"` no *prompt* é que essa abordagem é muito frágil: ela não impõe um modelo fixo para o agente, permitindo que o formato quebre ou que o modelo retorne dados que não fazem sentido para a regra de negócio.

O *JSON mode* ajuda a prevenir que o modelo desobedeça ao comando de responder em JSON (reduzindo erros de sintaxe), mas não garante uma estrutura rígida de campos e tipos, podendo retornar payloads inconsistentes dentro da mesma regra de negócio.

Já o *Structured Outputs* impede que o modelo varie a estrutura da resposta, pois impõe um contrato mais rígido. No entanto, ele não previne divergências de modelagem entre diferentes equipes (o que pode prejudicar a integração entre times/serviços).

**Feedback (Nota de referência: 7,5/10):**
* **Acertos:** Boa intuição de que *prompting* puro é frágil e que *Structured Outputs* oferecem rigidez superior.
* **Ajuste técnico:** O que o *Structured Outputs* realmente **não previne** em nível de LLM é a **veracidade/alucinação** (o dado pode estar perfeitamente tipado e ainda assim ser falso ou violar uma regra semântica complexa que o schema não expressa).

---

## Questão 02 — Falhas de Rede e Parse

**Minha resposta (revisada):**
* **Retentativa automática — 12 erros `429` e 3 *timeouts* de leitura:** São erros transitórios comuns em chamadas de API. O ideal é aplicar um mecanismo de defesa com aumento progressivo do tempo de espera entre requisições (*backoff* exponencial) e um limite máximo de tentativas.
* **Correção de schema/prompt — 4 falhas de validação Pydantic onde `moeda` veio `"R$"` em vez de `"BRL"`:** Indica desalinhamento no contrato esperado. A solução é restringir o campo no schema (usando `Enum` em vez de `str` aberta) para aceitar apenas valores válidos como `BRL`.
* **Quarentena / DLQ:** Quando os erros acima se repetirem além do esperado, vale isolá-los em uma fila de quarentena (DLQ) para investigar a causa raiz.

**Feedback (Nota de referência: 8,0/10):**
* **Acertos:** Classificação correta dos erros transitórios (`429` e *timeout*) para retentativa e do erro de `"R$"` para ajuste de schema/prompt.
* **Ajuste técnico:** Em produção, a **DLQ/quarentena** não é para tratar `429` como erro fatal de schema — ela recebe apenas itens que **esgotaram** as retentativas ou falharam de forma irrecuperável. Além disso, usar `Enum` ajuda o modelo a escolher `BRL`, mas não impede sozinho que o texto original traga `"R$"` sem uma instrução ou normalização explícita.

---

## Questão 03 — Modelagem Pydantic

**Minha resposta (original):**
```python
from enum import Enum
from pydantic import BaseModel, Field

# Criei a classe para deixar o código mais limpo e organizado
class MoedaEnum(Enum):
    BRL = "BRL"
    USD = "USD"
    EUR = "EUR"

class ItemPedido(BaseModel):
    sku: str = Field(min_length=1)
    quantidade: int = Field(gt=0)
    preco_unitario: float = Field(ge=0)

class ExtracaoPedido:
    id_cliente: str = Field(..., primary_key=True)
    itens: list[ItemPedido] = Field(..., min_length=1)
    moeda: MoedaEnum = Field(MoedaEnum.BRL)
```

**Feedback (Nota de referência: 5,5/10):**
* **Acertos:** Separação correta de `ItemPedido` com `sku` (`min_length=1`), `quantidade` (`gt=0`), `preco_unitario` (`ge=0`) e uso de `Enum` para moeda.
* **Pontos a corrigir:**
  1. `ExtracaoPedido` precisa herdar de `BaseModel`.
  2. `primary_key=True` não existe no `Field` do Pydantic (é conceito de ORM/SQL).
  3. Faltaram os campos `cupom`, `desconto_percentual` e a validação cruzada com `@model_validator(mode="after")`.
  4. Prefira `class MoedaEnum(str, Enum):` (ou `Literal["BRL", "USD", "EUR"]`).

**Versão corrigida:**
```python
from enum import Enum
from pydantic import BaseModel, Field, model_validator

class MoedaEnum(str, Enum):
    BRL = "BRL"
    USD = "USD"
    EUR = "EUR"

class ItemPedido(BaseModel):
    sku: str = Field(min_length=1)
    quantidade: int = Field(gt=0)
    preco_unitario: float = Field(ge=0)

class ExtracaoPedido(BaseModel):
    id_cliente: str = Field(min_length=1)
    itens: list[ItemPedido] = Field(min_length=1)
    moeda: MoedaEnum = MoedaEnum.BRL
    cupom: str | None = None
    desconto_percentual: float | None = Field(default=None, gt=0, le=100)

    @model_validator(mode="after")
    def validar_cupom_desconto(self) -> "ExtracaoPedido":
        if self.desconto_percentual is not None and not self.cupom:
            raise ValueError("desconto_percentual exige cupom informado")
        return self
```

---

## Questão 04 — Revisão Crítica de Código

**Minha resposta (revisada):**
O principal ponto de falha é pedir ao modelo que retorne JSON apenas via *prompt*, sem oferecer um mecanismo mais rígido para garantir a obediência ao formato. Além disso, a ausência de um schema explícito permite que a estrutura dos dados varie conforme a entrada recebida.

**Feedback (Nota de referência: 6,0/10):**
* **Acertos:** Identificou a fragilidade do *prompt* pedindo JSON manualmente e a falta de validação estruturada.
* **Pontos a complementar:** Faltou apontar o risco de `replace("```json", "")` (quebra com variações de Markdown ou texto extra), a ausência de checagem de `finish_reason` / `resp.text` vazio, falta de tratamento isolado para erros de rede/SDK vs. `JSONDecodeError`, e o uso de `response_mime_type` / `response_schema`.

**Reescrita idiomática:**
```python
from pydantic import BaseModel

class ResultadoExtracao(BaseModel):
    campos: dict[str, str]

def extrair(client, texto: str) -> ResultadoExtracao:
    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=f"Extraia os dados solicitados do texto a seguir:\n{texto}",
        config={
            "response_mime_type": "application/json",
            "response_schema": ResultadoExtracao,
        },
    )
    if not resp.text:
        raise ValueError("Resposta vazia do modelo")
    return ResultadoExtracao.model_validate_json(resp.text)
```

---

## Questão 05 — Trade-off de Produção (Schema único vs. Etapas)

**Minha resposta (revisada):**
Eu escolheria a **opção (b)** para manter uma arquitetura mais organizada, segura na identificação de erros e de fácil manutenção pela equipe. Quanto ao aumento de latência, é importante alinhar esse trade-off com todos os setores: embora haja uma perda nesse aspecto, compensa priorizar confiabilidade, manutenção e facilidade de depuração.

**Feedback (Nota de referência: 7,5/10):**
* **Acertos:** Priorizou modularidade, manutenção e isolamento de falhas em vez de um monólito difícil de depurar.
* **Ajuste técnico:** Em SLAs rígidos, não é preciso apenas "aceitar" a latência extra. A opção **(a)** reduz *round-trips*/TTFT, mas aumenta o risco de erro parcial e acopla os *evals*; já a **(b)** isola falhas, permite modelos mais baratos por etapa e facilita *evals*, podendo mitigar a latência com paralelização ou triagem leve.