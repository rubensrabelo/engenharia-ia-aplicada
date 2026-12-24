# Módulo 01 - Fundamentos de LLMs via API e Contratos de Dados

## Aula 01

### Visão Geral

Introdução às automações de processos, integração de sistemas e criação de "funcionários digitais" (Agentes de IA). Embora a aula utilize ferramentas visuais (*no-code* como n8n, Make, Zapier e Power Automate), os conceitos arquiteturais e os fluxos apresentados servem como base direta para implementação via código e consumo de APIs.


### IAs Tradicionais vs. Agentes de IA

| Característica | IAs Tradicionais (ChatGPT, Gemini, Copilot, Claude) | Agentes de IA |
| :--- | :--- | :--- |
| **Papel principal** | Assistente passivo: responde dúvidas, gera textos e analisa dados sob demanda. | Executor autônomo: realiza tarefas completas de ponta a ponta. |
| **Interação** | Exige prompts e supervisão constante a cada etapa. | Recebe instruções uma vez e opera de forma contínua (24/7). |
| **Capacidade de ação** | Restrita à interface de chat. | Integrada a sistemas externos (envia e-mails, lê bancos de dados, agenda eventos, conduz atendimentos). |

### Casos de Uso e Arquiteturas Apresentadas

* **Gestão de Estoque:** Monitoramento de base de dados $\rightarrow$ detecção de estoque crítico $\rightarrow$ disparo de cotações para fornecedores $\rightarrow$ comparação de preços $\rightarrow$ envio automático de ordem de compra.
* **Onboarding de Funcionários:** Disparo de e-mail de boas-vindas, envio de documentação, provisionamento de contas/acessos e agendamento de treinamentos.
* **Processo de Vendas (SDR Digital):** Enriquecimento de dados do lead na web $\rightarrow$ classificação com IA $\rightarrow$ cadastro no CRM $\rightarrow$ envio de proposta personalizada $\rightarrow$ *follow-up* automático.
* **Conciliação Financeira:** Cruzamento automático de boletos/PIX com o sistema interno, baixa automática e emissão de alertas em caso de divergência.
* **Relatórios de Marketing:** Extração de métricas (Google Ads, Meta Ads) $\rightarrow$ cruzamento com CRM $\rightarrow$ geração de gráficos/insights via IA $\rightarrow$ montagem de apresentação e envio por e-mail.


### Anatomia dos Fluxos Práticos (Mapeamento para Código)

1. **Registro de Faturas via Telegram (`RegistroFaturasnoTelegram`):**
   * **Gatilho/Entrada:** Recebimento de arquivo via mensagem no Telegram (*Webhook/Polling*).
   * **Processamento:** Download do arquivo $\rightarrow$ requisição `POST` para API de OCR (`api.ocr.space`) para extração de texto.
   * **Transformação e Persistência:** Tratamento/parseamento dos dados via script (`Code`) $\rightarrow$ inserção em planilha (Google Sheets) e backup do arquivo no Google Drive.

2. **Agendamento de Consultas (`AgendamentoConsultas`):**
   * **Arquitetura do Agente:** Núcleo de decisão (`AI Agent`) conectado a um LLM (`OpenAI Chat Model`), gerenciamento de contexto (`Simple Memory`) e ferramentas (*Tool Calling*).
   * **Ferramentas (Tools):** Integração com Google Calendar para criar (`create: event`), listar (`getAll: event`) e remover (`delete: event`) eventos.

3. **Atendimento e Vendas em Produção (Caso Real Hashtag + Crisp):**
   * **Controle de Fluxo:** Recebimento via `Webhook` $\rightarrow$ consulta em banco de dados (PostgreSQL) para verificar se o *transbordo humano* (IA desligada) está ativo antes de acionar o agente.
   * **Otimização:** Uso de *buffer* de espera (`Wait`) e fila de mensagens para agrupar entradas picadas do usuário antes de enviar ao modelo.
   * **Impacto:** Mais de 50 mil atendimentos realizados e economia superior a R$ 300 mil em 6 meses.

4. **Automação de Feedback (`Automação Feedback Agência de Marketing`):**
   * **Execução Agendada:** `Schedule Trigger` (Cron) $\rightarrow$ leitura de registros $\rightarrow$ agregação (`Summarize`) $\rightarrow$ estrutura condicional (`If`) $\rightarrow$ conversão de formato (`Convert to XLSX`) $\rightarrow$ disparo via Gmail.


### Regra de Ouro para Automação
> *"Se você consegue descrever o processo, ele pode ser automatizado, melhorado com IA e escalado para operar 24/7."*

---

## Referência

Hashtag No Code & IA. [Curso Básico Agentes de IA e Automações 2026 - Aula 1](https://www.youtube.com/watch?v=7EKSWjnvMos&list=PLp8AftP4p8FvF_J9b81elW6Lzpvluh4Ly&index=1).