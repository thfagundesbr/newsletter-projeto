# Diretiva: Geração Diária de Newsletter de Tecnologia

**Objetivo:** Buscar notícias relevantes sobre tecnologia, com foco em Inteligência Artificial e Desenvolvimento com IA, traduzir/resumir para Português do Brasil (PT-BR) e enviar um e-mail diário para o usuário.

**Frequência:** Diária.

**Ferramenta a ser executada:** `execution/gerar_newsletter.py`

## Entradas
- Lista de Feeds RSS de tecnologia e IA (ex: TechCrunch, OpenAI blog, Hacker News AI).
- Chave de API de um LLM (ex: Gemini API, OpenAI) para tradução e formatação do texto.
- Credenciais de e-mail (SMTP) ou API de e-mail (ex: Resend) para envio da newsletter.

## Fluxo de Execução
1. **Busca de Dados:** O script lê os feeds RSS e extrai as notícias publicadas nas últimas 24 horas.
2. **Filtragem e Priorização:** Filtra os artigos dando maior peso para termos relacionados a "AI", "Artificial Intelligence", "Machine Learning" e "Desenvolvimento".
3. **Tradução e Sumarização:** Para cada notícia selecionada, chama a API do LLM solicitando um resumo curto e objetivo traduzido para Português (PT-BR).
4. **Geração do HTML:** Monta um documento HTML atrativo contendo as notícias, resumos e links para as fontes originais.
5. **Envio do E-mail:** Usa as credenciais configuradas para disparar o e-mail ao destinatário alvo.

## Saídas
- Um e-mail entregue na caixa de entrada do usuário.

## Casos de Borda e Tratamento de Erros
- **Falha na API do LLM:** Implementar tentativas (retries) com backoff exponencial. Caso falhe de vez, usar o título original e o link e sinalizar "Erro na tradução".
- **Feed RSS Offline:** Ignorar e continuar a busca nos próximos feeds.
- **Falha no Envio de E-mail:** Registrar o erro e salvar um arquivo HTML em `.tmp/` como backup da newsletter não enviada.
