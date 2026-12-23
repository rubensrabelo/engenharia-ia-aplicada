# Plano de Estudos Nível Graduação: Engenharia de Agentes de IA e Automações em Código (Python & APIs)

**Nota de Adaptação Curricular:** Como o ponto de partida citado foi o *Minicurso de Agentes de IA e Automações da Hashtag* (originalmente focado em fluxo visual *no-code*/*low-code* com n8n) e o seu objetivo é **focar em programação**, esta trilha utiliza os conceitos de negócios e arquitetura do minicurso apenas como **mapa de requisitos**, substituindo imediatamente a camada visual por **engenharia de software real em Python, chamadas diretas de API, tipagem estrita e orquestração via código**.

---

## 1. Arquitetura e Ordem Estratégica da Trilha

### Visão Geral dos Blocos
* **Bloco 1 — Fundamentos de APIs, Structured Outputs e Tool Calling (Módulos 1 e 2):** Substituição dos "nós" visuais por requisições HTTP assíncronas, contratos de dados com Pydantic e execução nativa de funções (*Function Calling*).
* **Bloco 2 — Memória, Estado, RAG e Orquestração de Grafos (Módulos 3 e 4):** Gerenciamento de contexto em banco de dados (Redis/PostgreSQL), recuperação semântica com busca vetorial e controle de fluxo determinístico/cíclico em código (LangGraph / arquitetura de máquinas de estado).
* **Bloco 3 — Produção, Multimodalidade, Observabilidade e Avaliação (Módulos 5 e 6):** Processamento de áudio/webhooks reais, filas assíncronas, telemetria, controle de custos/latência e testes automatizados de agentes (*Evals*).

### Redundâncias e Como Usar o Minicurso da Hashtag
* **O que acelerar / usar apenas como referência conceitual:** Toda a parte de configuração de interface gráfica do n8n, arrastar blocos e *expressions* visuais do minicurso deve ser assistida em velocidade 2x apenas para mapear **quais problemas de negócio** estão sendo resolvidos (ex.: triagem de mensagens, consulta a agenda/planilha, memória por usuário, *buffer* de mensagens).
* **O que traduzir imediatamente para código:** Cada fluxo montado no minicurso será tratado como uma **especificação funcional** que você implementará em Python puro (sem depender de plataformas *low-code* como muleta).

### Lacunas Técnicas que Cobriremos na Prática
Cursos introdutórios de automação costumam omitir pontos críticos de engenharia que exigirão prática deliberada no seu ambiente local:
1. **Determinismo e Validação de Saída:** Como garantir que o LLM retorne JSON válido aderente a um *schema* (Pydantic) sem quebrar o sistema em produção.
2. **Controle de Concorrência e Debounce (Buffer):** Como lidar em código com usuários que enviam 5 mensagens picadas no WhatsApp em 4 segundos sem disparar 5 chamadas simultâneas ao LLM.
3. **Observabilidade e Custos:** Rastreamento de tokens, latência por etapa, *retries* com *exponential backoff* e *rate limits*.
4. **Avaliação (Evals):** Como testar se uma mudança no *system prompt* melhorou ou degradou o agente de forma mensurável.

---

## 2. Cronograma Modular

| Módulo | Tópico Central do Módulo | Cursos / Aulas-Chave (Mapeamento) | Prática Independente (Fora da Plataforma) | Ideia de Post no LinkedIn (Build in Public) |
| :--- | :--- | :--- | :--- | :--- |
| **Módulo 1** | **Fundamentos de LLMs via API e Contratos de Dados** | *Minicurso Hashtag (Aula 1: Conceito de Agentes e Conexão com OpenAI/Gemini)* -> Traduzido para SDKs oficiais Python (`openai` / `google-genai`) e `pydantic`. | Criar um CLI em Python que recebe textos desestruturados (e-mails ou pedidos) e extrai entidades validadas via **Structured Outputs (Pydantic)**, com tratamento de exceções e *retry* automático. | **Comparativo técnico:** Mostrar na prática por que depender de *prompting* ("por favor, responda em JSON") falha em produção versus o uso de *Structured Outputs* com *schemas* tipados em Python. |
| **Módulo 2** | **Tool Calling (Function Calling) e Integrações Reais** | *Minicurso Hashtag (Integração com Planilhas, E-mail e Ações)* -> Traduzido para Python `httpx` (assíncrono), criação de *tools* documentadas e *loop* manual de execução de ferramentas. | Implementar do zero o **loop de agente (ReAct)** sem *frameworks* pesados: o modelo decide chamar funções Python locais (consulta SQLite, envio de e-mail via API, consulta REST) e processa o retorno até concluir a tarefa. | **Engenharia por baixo do capô:** Publicar um diagrama e trechos do *loop* `while` de *Tool Calling* mostrando como um agente realmente funciona por dentro sem a "caixa-preta" de ferramentas *no-code*. |
| **Módulo 3** | **Memória Persistente, Sessões e Controle de Contexto** | *Minicurso Hashtag (Memória com Redis e Janela de Contexto)* -> Traduzido para `redis-py`, serialização de histórico e estratégias de sumarização/recorte de tokens. | Construir um gerenciador de sessões em Python + Redis (via Docker) com TTL expirável, limite estrito de tokens e compressão automática de mensagens antigas (*sliding window* + resumo). | **Trade-off de arquitetura:** Explicar o impacto de enviar o histórico inteiro a cada turno (custo e degradação de atenção do modelo) e como resolver com janela deslizante + Redis. |
| **Módulo 4** | **Orquestração Avançada, Roteamento e RAG em Código** | *Expansão Técnica (Base de Conhecimento e Multi-etapas)* -> Implementação de grafos de estado (ex.: LangGraph ou máquina de estados tipada) e busca vetorial (`pgvector` ou `chromadb`). | Criar um agente roteador que classifica a intenção do usuário, consulta uma base documental vetorizada (RAG com citação de fontes) para dúvidas técnicas ou aciona ferramentas transacionais para pedidos. | **Código vs. No-Code:** Comparar a legibilidade, versionamento no Git e testabilidade de um fluxo condicional complexo escrito em grafo Python contra um emaranhado de nós visuais. |
| **Módulo 5** | **Webhooks Reais, Multimodalidade (Áudio) e Debounce** | *Minicurso Hashtag (WhatsApp, Áudio e Buffer de Mensagens)* -> Traduzido para `FastAPI`, `Evolution API` (ou WhatsApp Cloud API), transcrição via API (Whisper/Gemini) e fila/debounce com Redis. | Subir uma API `FastAPI` que recebe *webhooks* do WhatsApp, transcreve áudios automaticamente e implementa um **mecanismo de debounce (buffer de 5s)** no Redis para agrupar mensagens sequenciais antes de acionar o agente. | **Resolvendo um problema real de produção:** Explicar a arquitetura de *debounce* com Redis para evitar respostas duplicadas quando o usuário manda várias mensagens curtas seguidas no WhatsApp. |
| **Módulo 6** | **Observabilidade, Guardrails e Evals Automatizados** | *Expansão Técnica (Engenharia de Produção)* -> Logs estruturados, rastreamento de custos por requisição, *guardrails* de entrada/saída e suíte de testes com `pytest`. | Criar uma suíte de avaliação automatizada (`pytest`) com 15 cenários de teste (incluindo *prompt injection* e casos de borda) medindo taxa de acerto na escolha de *tools*, latência e custo por sessão. | **Maturidade de engenharia:** Mostrar como aplicar `pytest` e métricas objetivas (*Evals*) para validar alterações de *prompt* antes de subir código para produção. |

---

## 3. Trabalhos Práticos / Projetos Integradores

### Projeto Integrador 1 (Após o Módulo 3): Motor de Triagem e Execução Autônoma via CLI/API
* **Objetivo:** Substituir completamente o protótipo inicial de automação visual por um serviço *backend* puro, testável e sem dependências de plataformas *no-code*.
* **Requisitos Técnicos:**
  * Desenvolvido em Python 3.11+ com tipagem estática (`mypy` ou `pyright`) e validação via `Pydantic`.
  * Implementação explícita do ciclo *Percepção -> Decisão (Tool Call) -> Execução -> Resposta*.
  * Integração com pelo menos 3 ferramentas reais (ex.: banco SQLite/PostgreSQL, API externa via `httpx` e manipulador de arquivos/relatórios).
  * Persistência de estado de conversa utilizando **Redis** em contêiner Docker.
* **Entregáveis no GitHub:** Repositório com `docker-compose.yml`, `README.md` contendo diagrama de arquitetura (Mermaid), instruções de execução e exemplos de *logs* de execução.
* **Critérios de Avaliação:** Ausência de falhas por JSON malformado, tratamento adequado de erros de API externa (o agente deve informar o erro ou tentar alternativa sem travar) e isolamento claro entre lógica de negócio e chamadas ao LLM.

### Projeto Integrador 2 (Após o Módulo 6): Assistente Omnichannel Assíncrono Pronto para Produção
* **Objetivo:** Construir uma arquitetura completa de agente de atendimento/operações capaz de lidar com mensagens reais, áudio, base de conhecimento e testes automatizados.
* **Requisitos Técnicos:**
  * API assíncrona com **FastAPI** recebendo eventos via *webhook* (integrado a WhatsApp via Evolution API ou simulador de *webhook*).
  * Suporte multimodal: transcrição automática de mensagens de voz antes do roteamento.
  * Sistema de **Debounce/Buffer** distribuído em Redis para consolidar mensagens enviadas em rajada pelo mesmo remetente.
  * Arquitetura híbrida: roteamento inteligente entre consulta RAG (documentação/FAQ) e execução de ações transacionais.
  * Camada de telemetria registrando tokens gastos, custo estimado em USD e latência de cada etapa em banco de dados ou arquivo estruturado.
  * Suíte de testes automatizados (`pytest`) cobrindo unitariamente as *tools* e executando pelo menos 10 cenários de avaliação ponta a ponta (*Evals*).
* **Entregáveis no GitHub:** Código modularizado (`src/agent`, `src/tools`, `src/api`, `tests/`), ambiente totalmente reprodutível via Docker, *dashboard* simples ou relatório gerado por script com métricas de custo/latência e documentação técnica completa.
* **Critérios de Avaliação:** Comportamento determinístico sob rajadas de mensagens concorrentes, precisão na recuperação de contexto (sem alucinar dados fora da base RAG) e cobertura de testes automatizados.

---
