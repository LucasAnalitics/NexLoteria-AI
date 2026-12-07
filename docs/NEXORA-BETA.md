# NexLoteria AI 0.1.0-beta.1 — Etapa 20

Primeira versão beta local, não uma publicação em produção. Data:
06/12/2026. O produto identifica versão e módulos por meio da API
`GET /api/v1/analytics/release` com Cache-Control: no-store; o OpenAPI
e o dashboard também informam a versão do servidor.

## Escopo
- Seis modalidades numéricas, consulta de probabilidades, histórico
  armazenado e estado da última sincronização.
- Gerador limitado a duas estratégias de referência (uniform e diversity)
  e de 1 a 10 combinações válidas; não usa previsões nem realiza apostas.
- Pesquisa retrospectiva e simulada em seção separada, carregada sob
  demanda. Resultados experimentais não liberam novos métodos no gerador.
- A API aplica controles de liberação; a interface não apresenta um
  gerador ou cadastro como liberado quando não consegue confirmar o estado.

## Staging privado
Siga [NEXORA-STAGING.md](NEXORA-STAGING.md). Defaults de compose.staging.yml:
- NEX_PUBLIC_SIGNUP_ENABLED=false
- NEX_BETA_RESEARCH_ENABLED=false
- NEX_BETA_GENERATOR_ENABLED=true
- NEX_SYNC_ENABLED=0

Cadastro público fechado: usuários podem ser provisionados pelo
administrador autenticado. Os flags são carregados na inicialização da
API; recrie o serviço ao alterá-los. Bloqueio também no endpoint (403
para cadastro, 503 para módulos desabilitados). Em desenvolvimento, os
três flags de módulos/cadastro permanecem verdadeiros por compatibilidade.
Os arquivos estáticos de pesquisa não são dados confidenciais.

## Validação executada
- Python 3.12: 102 testes analíticos offline passaram.
- Python 3.14 / PostgreSQL 19.0 descartável (distribuição beta):
  23 testes de API passaram, incluindo 12 testes de validade de
  combinações (6 modalidades x 2 estratégias), validação de limites,
  rejeição de métodos não liberados, autenticação e flags.
- Build TypeScript/Vite aprovado. Existe aviso de tamanho do bundle
  principal (aprox. 527 kB minificado), item de otimização futuro.
- Chromium 158 / Playwright: duas execuções de 5 verificações cada,
  ambas aprovadas. Uma com cadastro/pesquisa desativados (staging),
  a outra com ambos ativos no ambiente descartável. Fluxos cobertos:
  login real, troca de modalidade, atualização automática em viewport
  390x844, versão e gerador, abertura/fechamento da pesquisa no modo
  autorizado e estado do cadastro. API rodou com role nex_app.
- Redis, Celery e Beat: verificações das etapas 18 e 19 permanecem
  registradas; não foram reexecutadas nesta etapa.

## Critérios ainda pendentes
Docker Compose completo com PG18 e Redis7, implantação em host autorizado,
carga oficial integral e auditoria de origem, restauração de backup,
monitoramento e testes de carga, revisão de segurança e privacidade,
e validação prospectiva. Não há vantagem preditiva comprovada, nenhum
dinheiro coletado/apostado, nenhum domínio público ou serviço contratado.
O protocolo prospectivo congelado de 3848–3897 foi preservado.
