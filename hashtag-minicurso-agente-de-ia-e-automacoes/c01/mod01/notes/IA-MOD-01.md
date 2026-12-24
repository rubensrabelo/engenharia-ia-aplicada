## Módulo 1 — Fundamentos de LLMs via API e Contratos de Dados

### 1. Síntese Técnica e Aprofundamento

Em engenharia de software, um agente de IA não começa com *prompts* criativos — começa com **fronteiras de dados verificáveis**. Quando você abandona a camada visual do n8n e passa a consumir LLMs via API em Python, o modelo deixa de ser um "chat" e passa a ser uma função estocástica remota sujeita a latência, *rate limits*, truncamento e deriva semântica.

Os pilares técnicos deste módulo são:

* **Cliente HTTP e SDKs Oficiais (`openai` / `google-genai`):** O SDK encapsula autenticação, serialização de *payloads*, *streaming* (SSE) e, em muitos casos, políticas básicas de *retry*. Ainda assim, o contrato de rede continua sendo assíncrono/síncrono sobre TLS: você precisa distinguir erros transitórios (`429`, `503`, *timeouts* de conexão) de erros determinísticos (`400`, `401`, `403`, *schema* inválido).
* **Separação de Papéis no Contexto:** Instruções de sistema/desenvolvedor definem invariantes e política; mensagens de usuário carregam dados não confiáveis (entrada externa); o histórico mantém o estado da conversa. Misturar dados externos no *system prompt* abre superfície para *prompt injection*.
* **Structured Outputs vs. JSON Mode Clássico:**
* *JSON mode* legado apenas aumenta a probabilidade de o *parser* sintático não falhar, mas **não garante** aderência a campos obrigatórios, tipos ou restrições de domínio.
* *Structured Outputs* baseados em *JSON Schema* estrito (acoplados a modelos **Pydantic** em Python) restringem a decodificação no nível do vocabulário/gramática ou validam o objeto contra o contrato antes de devolvê-lo à aplicação.


* **Tipagem na Fronteira (Boundary Validation):** O `BaseModel` do Pydantic atua como firewall entre o mundo probabilístico do LLM e o código determinístico do seu domínio (enums, `Literal`, `Field` constraints, `model_validator` para regras compostas).

---

### 2. Armadilhas Práticas e Mundo Real (Além do Curso)

1. **Achar que `response_format` elimina alucinação factual:** O *schema* garante **forma**, não **verdade**. Um campo `cnpj: str` ou `valor: float` pode vir perfeitamente tipado e ainda assim conter um número inventado ou um sinal trocado se o texto original não tiver o dado (use `Optional` / `None` explícito e instruções de abstenção).
2. **Schemas excessivamente aninhados ou recursivos:** *Structured Outputs* estritos têm limites de complexidade, suporte parcial a certas keywords do JSON Schema e custo de latência no *prefill*/compilação do esquema. Prefira modelos composicionais enxutos e normalização posterior em Python.
3. **Ignorar `finish_reason` / truncamento por `max_output_tokens`:** Se a resposta corta no meio por limite de tokens, o *parse* falha ou o objeto fica incompleto. Sempre inspecione o motivo de término antes de confiar no payload.
4. **Vazar segredos e PII em logs de requisição:** Registrar o *prompt* bruto com CPF, e-mail ou *tokens* em *stdout*/arquivos viola conformidade. Separe telemetria de metadados (`model`, `input_tokens`, `output_tokens`, `latency_ms`, `request_id`) do conteúdo sensível.
5. **Acoplar o domínio ao SDK:** Espalhar `from google import genai` ou tipos do SDK por toda a base de código dificulta troca de provedor, *mocks* e testes. Isole chamadas em um adaptador/porta com entrada e saída em Pydantic.

---

### 3. Lista de Exercícios Progressivos (Estilo Prova)

Resolva sem consultar o código pronto. **(As respostas e correções serão feitas após o seu envio.)**

1. **Conceitual (Contratos):** Explique a diferença prática entre pedir `"responda apenas em JSON"` no *prompt*, usar *JSON mode* e usar *Structured Outputs* com `Pydantic`. Cite um tipo de falha que cada camada previne e um que ela **não** previne.
2. **Análise de Cenário (Falhas de Rede e Parse):** Um *worker* em Python extrai faturas em lote. Em 1.000 chamadas, você observa: 12 erros `429`, 3 *timeouts* de leitura e 4 falhas de validação Pydantic onde `moeda` veio `"R$"` em vez de `"BRL"`. Classifique cada caso em **retentativa automática**, **correção de schema/prompt** ou **quarentena/DLQ**, justificando.
3. **Modelagem Pydantic:** Projete mentalmente (escreva o código em Python) um schema `ExtracaoPedido` para e-mails de compra que exija: `id_cliente` (string não vazia), `itens` (lista com pelo menos 1 item contendo `sku`, `quantidade > 0`, `preco_unitario >= 0`), `moeda` restrita a `"BRL" | "USD" | "EUR"` e uma validação cruzada garantindo que `desconto_percentual` só exista se `cupom` for informado.
4. **Código / Revisão Crítica:** Identifique os problemas de engenharia no trecho abaixo e reescreva-o de forma idiomática e segura:
```python
def extrair(texto: str):
    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=f"Extraia JSON de: {texto}",
    )
    return json.loads(resp.text.replace("```json", "").replace("```", ""))

```


5. **Avançado (Trade-off de Produção):** Em um *pipeline* de triagem de suporte com SLA rigoroso de latência, você precisa decidir entre: (a) um único *schema* gigante que extrai categoria, prioridade, sentimento, resumo e resposta sugerida em uma chamada; ou (b) extração estruturada mínima seguida de etapas condicionais. Analise custo de tokens, *TTFT*/latência, taxa de erro parcial e facilidade de *Evals*.

---

### 4. Desafio Prático do Módulo + Apoio ao Post no LinkedIn

* **Desafio Local (CLI + Pydantic):** Crie um repositório/pasta `modulo-01-extrator/` com `pyproject.toml` (ou `requirements.txt`), `.env.example` e um CLI em Python que:
1. Leia um arquivo `.txt` ou `stdin` com um e-mail/chamado desestruturado.
2. Chame a API oficial configurada via variável de ambiente e valide a saída com um modelo `Pydantic` estrito.
3. Implemente *retry* com *backoff* exponencial + *jitter* para erros transitórios e salve falhas irrecuperáveis em `dead_letter.jsonl`.
4. Imprima um resumo de telemetria (latência e uso de tokens, quando disponível).


* **Apoio ao Post no LinkedIn:** Assim que você concluir o CLI e tiver um exemplo real de falha evitada (ex.: *payload* inválido barrado pelo `Pydantic` vs. `json.loads`), me envie o resultado e montamos o rascunho técnico do post.

Envie suas respostas dos exercícios (1 a 5) quando estiver pronto para a correção passo a passo.