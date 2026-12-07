# Etapa 19 — Preparação de staging

Stack separada: PostgreSQL 18, API FastAPI com frontend compilado na mesma
origem, Redis 7, Celery Worker e Beat. A configuração não é uma implantação
em nuvem realizada. A única porta publicada é da API, no loopback do host
por padrão; não disponibiliza Adminer, banco, broker ou painel Docker.
A coleta permanece desativada e os serviços de sincronização têm perfil
opcional. Não há integração de apostas.

## Inicialização autorizada (em host Docker)
1. Gere credenciais inéditas: `python scripts/staging-env.py --email SEU_EMAIL`.
   O arquivo .env.staging é criado exclusivamente (não sobrescreve), modo
   0600, ignorado pelo Git e pelo build. Guarde-o com segurança e não envie
   seu conteúdo. O e-mail é a conta administrativa, não um destinatário de
   mensagens automáticas. Use valores seguros para URL, gerados pelo script.
2. Valide sem imprimir segredos:
   `docker compose --env-file .env.staging -f compose.staging.yml config --quiet`.
3. Suba em modo privado:
   `docker compose --env-file .env.staging -f compose.staging.yml up -d --build --wait`.
   A migração e criação de roles/administrador devem terminar antes da API.
   Verifique o status com `docker compose --env-file .env.staging -f compose.staging.yml ps`.
4. Abra http://127.0.0.1:8088 no host (ou use túnel SSH autorizado).
   Se alterar a porta, configure NEX_STAGING_ORIGIN conforme o endereço real.
   A API responde com readiness/HTTP 503 caso o banco ou as tabelas não
   estejam disponíveis. Para acesso remoto, revise TLS, firewall, privacidade
   e autenticação antes de publicar. Não exponha a porta diretamente à internet.
5. Para testar a infraestrutura de fila sem coleta, acrescente
   `--profile sync` antes de `up`; NEX_SYNC_ENABLED continua 0. Beat mantém
   arquivo de agenda em volume próprio; mantenha somente uma instância.
   Habilitar coleta é uma operação separada, após validação da fonte e das
   permissões. Não altere nem contorne o mecanismo de pausa do provedor.

## Beta (a partir da etapa 20)

Cadastro público e laboratório ficam desativados por padrão em staging;
o gerador de referência permanece habilitado. Consulte [NEXORA-BETA.md](NEXORA-BETA.md).

## Controle de acesso
- nex_owner: somente migração e bootstrap.
- nex_app: CRUD de usuários/itens; leitura de resultados e estado.
- nex_sync: leitura/inserção de concursos, leitura/inserção/atualização de
  estado. Não pode acessar usuários ou apagar concursos.
- Rotas internas de desenvolvimento não são habilitadas; token de staging
  expira em 60 minutos. Não é auditoria completa de segurança.
- Não há integração de SMTP por padrão, nem recuperação de senha por e-mail
  funcional até configurar um serviço autorizado.

## Verificações desta etapa
- YAML analisado e invariantes de isolamento verificados; Docker Engine não
  está disponível neste ambiente, portanto o Compose completo não foi executado.
- PostgreSQL 19.0 descartável (beta): migrações, provisionamento idempotente
  de roles, permissões negadas e permitidas, readiness, login autenticado
  e consulta da API com role restrita aprovados. Falha controlada de banco
  retornou 503 sem detalhes sensíveis. Gerador de credenciais validado com
  permissão 0600 e rejeição de sobrescrita.
- 102 testes analíticos offline aprovados novamente.
- Redis 6.2.14 + Celery 5.6.3: PersistentScheduler entregou tarefa real ao
  broker, worker respondeu disabled; agenda gravada e reaberta, entrega
  repetida confirmada. Intervalo acelerado somente no teste; produção
  continua com 1800 s por padrão e mínimo de 300 s.
- Os testes `experiments/verify_staging.py` e
  `experiments/verify_beat.py` são externos à suíte offline. O primeiro
  requer o banco descartável nex_staging, roles e administrador de teste,
  variáveis DATABASE_URL e NEX_SYNC_DATABASE_URL em localhost; o segundo
  requer Redis descartável (DB 15, URL NEX_SYNC_REDIS_URL em localhost)
  com dependências de backend/sync-requirements.txt instaladas.
- A versão prevista no Compose (PG18, Redis7), TLS, restauração de backup,
  carga e operação prolongada ainda precisam ser aceitas no host real.

Não ativamos coleta oficial, não realizamos apostas, não contratamos
serviços e não publicamos dados. Staging preparado não significa SaaS
publicamente acessível ou vantagem preditiva validada.
