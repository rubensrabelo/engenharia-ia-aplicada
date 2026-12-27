# Extrator Estruturado de Chamados (CLI + Gemini + Pydantic)

Ferramenta de linha de comando (CLI) desenvolvida em Python para extrair dados estruturados a partir de e-mails e chamados de suporte desestruturados (via arquivo `.txt` ou `stdin`), aplicando validação estrita de contrato, política de *retry* resiliente, fila de falhas (`dead_letter.jsonl`) e telemetria de execução.

## Arquitetura e Decisões Técnicas

* **Contratos Estritos (`src/schemas.py`):** Uso de `Enum` (`str, Enum`) para categorias e níveis de urgência fechados, além de separação entre o esquema enviado à API (`TicketExtractionSchema`) e o contrato validado localmente (`TicketExtraction` com `extra="forbid"` e limites de tamanho).
* **Resiliência (`src/extractor.py`):** Implementação de *retry* com *backoff* exponencial e *jitter* (`tenacity`) restrito a erros transitórios (`408`, `429`, `5xx` e falhas de rede).
* **Dead Letter Queue (`src/cli.py`):** Erros de validação do Pydantic ou falhas irrecuperáveis da API não silenciam nem corrompem o pipeline; são persistidos em `dead_letter.jsonl` com *timestamp* UTC, tipo de erro, detalhes e entrada original.
* **Observabilidade e Pipes Unix:** O JSON validado é impresso exclusivamente no `stdout`, enquanto o resumo de telemetria (modelo, latência em ms e contagem de tokens) vai para o `stderr`, permitindo encadeamento com ferramentas como `jq`.

## Estrutura do Projeto

```bash
tp-v01-extrator/
├── .env.example        # Modelo de variáveis de ambiente
├── pyproject.toml      # Dependências e entrypoint do CLI (gerenciado via uv)
├── sample_ticket.txt   # Exemplo de chamado desestruturado para testes
└── src/
    ├── __init__.py     # Documentação do pacote
    ├── schemas.py      # Enums e modelos Pydantic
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

### 3. Exemplo de Saída e Telemetria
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
```text
--- Telemetry Summary ---
Model: gemini-3.5-flash-lite
Latency: 4011.19 ms
Tokens (prompt/completion/total): 147 / 141 / 288
```

## Códigos de Saída do CLI

* `0`: Extração e validação concluídas com sucesso.
* `1`: Erro de entrada (arquivo inexistente ou texto vazio).
* `2`: Falha de validação do contrato Pydantic (registrado em `dead_letter.jsonl`).
* `3`: Erro irrecuperável na execução ou na API (registrado em `dead_letter.jsonl`).
