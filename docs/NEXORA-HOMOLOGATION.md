# Etapa 18 — Homologação local dos componentes

Em 06/12/2026 foram executadas verificações reais do navegador, banco e fila,
sem acessar a Caixa, sem realizar apostas e sem modificar os experimentos
científicos anteriores.

## Resultado
- Build TypeScript/Vite aprovado. Corrigido o endereço de API do bundle:
  frontend/.env.production usa a mesma origem por padrão, preservando a
  configuração de desenvolvimento e a possibilidade de sobrescrever via variável
  de ambiente de build. Antes, o navegador tentava acessar localhost:8000.
- Chromium headless 158.0.8127.0 + Playwright: 3 verificações aprovadas
  (setup com login real, painel autenticado e troca de modalidade, painel
  em viewport 390×844 com atualização após avançar o relógio do navegador
  65 s e sem rolagem horizontal). API, conta de teste e banco foram reais
  no ambiente local. Não é um teste de dispositivo físico.
- Redis 6.2.14 + Celery 5.6.3 + PostgreSQL 19.0 (distribuição beta):
  teste de integração aprovado. Mensagens passaram pelo broker real, e um
  worker de teste executou quatro tarefas: dois ciclos normais (incluindo
  repetição idempotente), falha HTTP 429 controlada e tentativa novamente
  bloqueada pela pausa global. Seis modalidades gravadas; último sucesso
  preservado no banco e novas consultas interrompidas após a pausa.
  O provedor de teste usa fixtures claramente sintéticas, não sorteios
  oficiais, para validar infraestrutura sem conexão externa.
- 102 verificações analíticas offline e quatro testes autenticados do
  backend aprovados na etapa 17.

## Reproduzir integração do worker
Em uma infraestrutura de teste com os serviços locais descartáveis, migre
o banco vazio de nome nex_test até head. Crie um Redis local vazio, DB 15.
Em ambiente Python 3.12 com backend/sync-requirements.txt instalado:

```bash
NEX_SYNC_DATABASE_URL=postgresql://TEST_USER:TEST_PASSWORD@127.0.0.1:5432/nex_test \
NEX_SYNC_REDIS_URL=redis://127.0.0.1:6379/15 \
PYTHONPATH=backend python experiments/verify_sync_integration.py
```

O teste escreve apenas fixtures no banco isolado e deixa os dados para
inspeção; não use banco ou Redis de produção. Não executa Celery Beat
nem faz requisições de rede externas.

## Limites de homologação
Ainda não foi executado Docker Compose integral (PostgreSQL 18 e Redis 7,
versões previstas), Celery Beat com agendamento persistente, carga ou
teste de longa duração. Também faltam carga histórica oficial integral,
validação prospectiva independente e implantação em staging. Não se
afirma superioridade preditiva nem garantia de prêmio. Nenhuma aposta
real ou serviço em nuvem contratado.
