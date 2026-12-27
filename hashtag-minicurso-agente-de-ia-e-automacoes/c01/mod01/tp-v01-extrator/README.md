# Extrator Estruturado de Chamados (CLI + Gemini + Pydantic)

Ferramenta de linha de comando (CLI) desenvolvida em Python para extrair dados estruturados a partir de e-mails e chamados de suporte desestruturados (via arquivo `.txt` ou `stdin`), aplicando **pré-validação determinística na entrada**, **validação estrita de contrato na saída**, política de *retry* resiliente, fila de falhas (`dead_letter.jsonl`) e telemetria de execução.

## Arquitetura e Decisões Técnicas

* **Barreira Determinística de Entrada (`src/validator.py`):** Antes de acionar a API do LLM, o texto bruto passa pelo modelo `RawTicketInput`, que exige tamanho mínimo e ao menos um endereço de e-mail sintaticamente válido via `EmailStr` (`TypeAdapter(EmailStr)` do Pydantic). Entradas sem remetente identificável são barradas localmente em menos de 1 ms com **custo zero de tokens e latência**.
* **Contratos Estritos na Saída (`src/schemas.py`):** Uso de `Enum` (`str, Enum`) para categorias e níveis de urgência fechados, além de separação entre o esquema enviado à API (`TicketExtractionSchema`, sem `additionalProperties` para compatibilidade com o parser do Gemini) e o contrato validado localmente (`TicketExtraction` com `extra="forbid"`, `EmailStr` e limites de tamanho).
* **Resiliência (`src/extractor.py`):** Implementação de *retry* com *backoff* exponencial e *jitter* (`tenacity`) restrito a erros transitórios (`408`, `429`, `5xx` e falhas de rede).
* **Dead Letter Queue (`src/cli.py`):** Rejeições da barreira de entrada, violações de contrato do Pydantic na saída ou falhas irrecuperáveis da API não silenciam nem corrompem o pipeline; são persistidas em `dead_letter.jsonl` com *timestamp* UTC, tipo de erro, detalhes e entrada original.
* **Observabilidade e Pipes Unix:** O JSON validado é impresso exclusivamente no `stdout`, enquanto o resumo de telemetria (modelo, latência em ms e contagem de tokens) vai para o `stderr`, permitindo encadeamento direto com ferramentas como `jq`.

## Lições Aprendidas na Prática

1. **Não gaste tokens com entradas estruturalmente inválidas:** Sem uma pré-validação determinística, textos vagos ou sem remetente (ex.: `"Oi, tudo bem? Só testando."`) consomem cota da API e ainda forçam o LLM a alucinar valores genéricos (como `"Usuário Desconhecido"`) para satisfazer campos obrigatórios. Validar a presença de um `EmailStr` válido na entrada elimina esse desperdício na borda.
2. **Desacople o schema da API do contrato local:** O parser de `response_schema` do Gemini rejeita `"additionalProperties": false` (gerado por `extra="forbid"`). Manter um schema base limpo para a requisição e aplicar o modelo estrito (`extra="forbid"` + `EmailStr`) na validação da resposta garante compatibilidade com o provedor sem abrir mão da segurança de tipos no Python.
3. **`json.loads()` não é contrato:** Um JSON sintaticamente válido ainda pode carregar campos curtos, domínios inválidos ou chaves extras. A combinação de `ValidationError` + `dead_letter.jsonl` isola falhas para auditoria sem derrubar o fluxo.

## Estrutura do Projeto

```text
tp-v01-extrator/
├── .env.example        # Modelo de variáveis de ambiente
├── pyproject.toml      # Dependências (incluindo pydantic[email]) e entrypoint CLI via uv
├── sample_ticket.txt   # Exemplo de chamado desestruturado para testes
└── src/
    ├── __init__.py     # Documentação do pacote
    ├── validator.py    # Barreira de pré-validação de entrada (EmailStr)
    ├── schemas.py      # Enums e modelos Pydantic (API schema vs. contrato estrito)
    ├── extractor.py    # Integração com Gemini, retry/jitter e telemetria
    ├── cli.py          # Interface Typer, leitura de entradas e dead-letter
    └── main.py         # Ponto de entrada alternativo
```

## Configuração e Instalação

1. **Instale as dependências com o `uv`:**
   ```bash
   uv sync
   ```

2. **Configure as variáveis de ambiente:**
   Copie o arquivo `.env.example` para `.env` e preencha sua chave do Google AI Studio:
   ```bash
   cp .env.example .env
   ```
   ```env
   GEMINI_API_KEY="sua_chave_aqui"
   GEMINI_MODEL="gemini-3.5-flash-lite"
   ```

## Como Usar

### 1. Lendo a partir de um arquivo `.txt`
```bash
uv run extrator --file sample_ticket.txt
```

### 2. Lendo via `stdin` (pipe)
```bash
cat sample_ticket.txt | uv run extrator
```

### 3. Testando a barreira de entrada (custo zero de tokens)
```bash
echo "From: a | Preciso de ajuda com x." | uv run extrator
# Saída: Validation failed. Event logged to dead_letter.jsonl. (Exit code 2, sem chamada à API)
```

### 4. Exemplo de Saída Válida e Telemetria
```json
{
  "sender": "carlos.mendes@empresa.com.br",
  "category": "billing",
  "urgency": "critical",
  "summary": "O sistema apresenta erro HTTP 502 no endpoint de faturas desde ontem, impedindo a geração de boletos.",
  "action_items": [
    "Verificar a integridade e os logs do endpoint /v2/invoices",
    "Investigar a causa do erro HTTP 502 relatado",
    "Auxiliar o cliente na geração do lote de boletos pendentes antes do fechamento bancário"
  ]
}
```
```bash
--- Telemetry Summary ---
Model: gemini-3.5-flash-lite
Latency: 4011.19 ms
Tokens (prompt/completion/total): 147 / 141 / 288
```

## Códigos de Saída do CLI

* `0`: Extração e validação concluídas com sucesso.
* `1`: Erro de entrada (arquivo inexistente ou texto vazio).
* `2`: Falha de validação do contrato Pydantic na entrada ou na saída (registrado em `dead_letter.jsonl`).
* `3`: Erro irrecuperável na execução ou na API (registrado em `dead_letter.jsonl`).
