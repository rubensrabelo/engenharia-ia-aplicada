# Módulo 1 — Respostas dos Exercícios e Feedback

## Questão 01 — Contratos (JSON via prompt vs. JSON mode vs. Structured Outputs)

**Minha resposta (revisada):**
O problema de apenas pedir `"responda apenas em JSON"` no *prompt* é que essa abordagem é muito frágil: ela não impõe um modelo fixo para o agente, permitindo que o formato quebre ou que o modelo retorne dados que não fazem sentido para a regra de negócio.

O *JSON mode* ajuda a prevenir que o modelo desobedeça ao comando de responder em JSON (reduzindo erros de sintaxe), mas não garante uma estrutura rígida de campos e tipos, podendo retornar *payloads* inconsistentes dentro da mesma regra de negócio.

Já o *Structured Outputs* impede que o modelo varie a estrutura da resposta, pois impõe um contrato mais rígido. No entanto, ele não previne divergências de modelagem entre diferentes equipes (o que pode prejudicar a integração entre times/serviços).

**Feedback:**
* **Acertos:** Boa intuição de que *prompting* puro é frágil e que *Structured Outputs* oferecem rigidez superior.
* **Ajuste técnico:** Em nível de LLM, o que o *Structured Outputs* realmente **não previne** é a **veracidade/alucinação** e regras semânticas fora do *schema*. A decodificação restrita garante *sintaxe e forma* (ex.: `total: float`), não *verdade de negócio* (ex.: `total` igual a `999999.0` quando o e-mail diz `R$ 120,00`, ou `data_entrega` anterior à `data_pedido`).
* **Exemplos práticos por camada:**
  * *Prompt puro* (`"responda em JSON"`): pode retornar `Aqui está: {"valor": 10,}` (vírgula sobrando, quebra `json.loads`).
  * *JSON mode*: garante JSON válido, mas pode variar chaves (`{"total": 10}` em um turno e `{"valor_total": 10}` no outro).
  * *Structured Outputs*: impõe chaves e tipos (`{"valor_total": 10.0}`), mas ainda aceita `valor_total: -50.0` se não houver restrição de domínio/validação posterior.

```python
from typing import Literal
from pydantic import BaseModel, Field

class FaturaExtraida(BaseModel):
    moeda: Literal["BRL", "USD", "EUR"]
    valor_total: float = Field(gt=0, description="Valor numérico positivo no documento")

```

---

## Questão 02 — Falhas de Rede e Parse

**Minha resposta (revisada):**

* **Retentativa automática — 12 erros `429` e 3 *timeouts* de leitura:** São erros transitórios comuns em chamadas de API. O ideal é aplicar um mecanismo de defesa com aumento progressivo do tempo de espera entre requisições (*backoff* exponencial) e um limite máximo de tentativas.
* **Correção de schema/prompt — 4 falhas de validação Pydantic onde `moeda` veio `"R$"` em vez de `"BRL"`:** Indica desalinhamento no contrato esperado. A solução é restringir o campo no *schema* (usando `Enum` em vez de `str` aberta) para aceitar apenas valores válidos como `BRL`.
* **Quarentena / DLQ:** Quando os erros acima se repetirem além do esperado, vale isolá-los em uma fila de quarentena (DLQ) para investigar a causa raiz.

**Feedback:**

* **Acertos:** Classificação correta dos erros transitórios (`429` e *timeout*) para retentativa e do erro de `"R$"` para ajuste de *schema/prompt*.
* **Ajuste técnico:** A **DLQ/quarentena** não é para tratar `429` como erro fatal de *schema*; ela recebe apenas os itens que **esgotaram** as retentativas ou falharam de forma irrecuperável (ex.: *payload* corrompido ou regra violada após *retry*). Além disso, `Enum` restringe a saída esperada, mas não normaliza sozinho textos de entrada como `"R$"` — você precisa de instrução explícita de mapeamento ou pré/pós-processamento.
* **Exemplos práticos de roteamento:**
* `429` / *read timeout* -> *retry* com *exponential backoff + jitter* (ex.: 3–5 tentativas); se estourar o limite, envia para DLQ.
* `ValidationError` em `moeda="R$"` -> ajusta *prompt*/*schema* e registra amostra para *evals*; se o documento original for ilegível, vai para quarentena humana.



```python
import random
import time
from typing import Callable, TypeVar

T = TypeVar("T")

def chamar_com_retry(fn: Callable[[], T], tentativas: int = 4, base_s: float = 0.5) -> T:
    for i in range(tentativas):
        try:
            return fn()
        except Exception:
            if i == tentativas - 1:
                raise
            sleep_s = base_s * (2**i) + random.uniform(0, 0.25)
            time.sleep(sleep_s)
    raise RuntimeError("Loop de retry encerrado inesperadamente")

```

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

**Feedback:**

* **Acertos:** Separação correta de `ItemPedido` com `sku` (`min_length=1`), `quantidade` (`gt=0`), `preco_unitario` (`ge=0`) e uso de `Enum` para moeda.
* **Pontos a corrigir:**
1. `ExtracaoPedido` precisa herdar de `BaseModel` para ativar validação, coerção e geração de *schema*.
2. `primary_key=True` não existe em `Field` do Pydantic (pertence a ORMs como SQLAlchemy/Django).
3. Faltaram os campos `cupom` e `desconto_percentual`, além da validação cruzada com `@model_validator(mode="after")`.
4. Usar `class MoedaEnum(str, Enum):` (ou `Literal`) facilita serialização JSON e comparação direta com strings.


* **Exemplos de casos inválidos que o modelo deve barrar:**
* `desconto_percentual=15.0` com `cupom=None` -> deve falhar na validação cruzada.
* `itens=[]` ou `quantidade=0` ou `preco_unitario=-1.0` -> deve falhar nas restrições de `Field`.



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
O principal ponto de falha é pedir ao modelo que retorne JSON apenas via *prompt*, sem oferecer um mecanismo mais rígido para garantir a obediência ao formato. Além disso, a ausência de um *schema* explícito permite que a estrutura dos dados varie conforme a entrada recebida.

**Feedback:**

* **Acertos:** Identificou a fragilidade do *prompt* pedindo JSON manualmente e a falta de validação estruturada.
* **Pontos a complementar:** Em revisão de código, vale detalhar os defeitos mecânicos do trecho original:
* `replace("```json", "")` quebra com ````JSON`, blocos aninhados ou texto explicativo antes/depois.
* Não valida `resp.text` vazio/nulo nem `finish_reason` (truncamento por limite de tokens).
* Não separa falhas de rede/SDK de falhas de *parse*/validação.


* **Exemplos de falhas reais no código original:**
* Resposta cortada no meio por `max_output_tokens` -> `json.loads` lança `JSONDecodeError`.
* Resposta com `{"nota": "ver \"R$\" no anexo"}` -> *escapes* manuais podem corromper o *payload*.



**Reescrita idiomática:**

```python
from pydantic import BaseModel, Field

class ResultadoExtracao(BaseModel):
    campos: dict[str, str] = Field(default_factory=dict)

def extrair(client, texto: str) -> ResultadoExtracao:
    if not texto.strip():
        raise ValueError("Texto de entrada vazio")

    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=f"Extraia os dados solicitados do texto a seguir:\n{texto}",
        config={
            "response_mime_type": "application/json",
            "response_schema": ResultadoExtracao,
        },
    )
    if not resp.text:
        raise RuntimeError("Resposta vazia ou bloqueada pelo modelo")
    return ResultadoExtracao.model_validate_json(resp.text)

```

---

## Questão 05 — Trade-off de Produção (Schema único vs. Etapas)

**Minha resposta (revisada):**
Eu escolheria a **opção (b)** para manter uma arquitetura mais organizada, segura na identificação de erros e de fácil manutenção pela equipe. Quanto ao aumento de latência, é importante alinhar esse trade-off com todos os setores: embora haja uma perda nesse aspecto, compensa priorizar confiabilidade, manutenção e facilidade de depuração.

**Feedback:**

* **Acertos:** Priorizou modularidade, manutenção e isolamento de falhas em vez de um monólito difícil de depurar.
* **Ajuste técnico:** Em SLAs rígidos, não basta apenas "aceitar" perda de latência: é preciso explicitar o **mecanismo de mitigação**. A opção **(a)** reduz *round-trips*/TTFT, mas acopla *evals* e amplia o impacto de erro parcial; a **(b)** isola falhas e permite modelos mais baratos por etapa, podendo compensar a latência com **paralelismo** (`asyncio.gather`) em tarefas independentes.
* **Exemplos de composição:**
* Paralelo: classificar `categoria` e `sentimento` ao mesmo tempo em etapas independentes.
* Sequencial condicional: só gerar `resposta_sugerida` se `prioridade` for alta ou exigir rascunho.



```python
import asyncio

async def pipeline_triagem(texto: str):
    categoria, sentimento = await asyncio.gather(
        classificar_categoria(texto),
        analisar_sentimento(texto),
    )
    if categoria == "faturamento":
        return await extrair_dados_cobranca(texto, sentimento)
    return {"categoria": categoria, "sentimento": sentimento}

```