# Etapa 08 — NexLoteria Data Sync Engine

## O que foi implementado

Serviço independente de ingestão, com Celery Worker, Celery Beat, Redis (fila e estado operacional) e PostgreSQL. O motor é reutilizado em testes offline sem dependência de Celery, Redis ou PostgreSQL. O overlay compose.sync.yml é opcional e não muda os serviços existentes. O worker usa Python 3.12 e dependências próprias para não modificar o lockfile do backend.

- A cada ciclo, consulta as seis modalidades numéricas, em sequência, com pausas entre fontes.
- Intervalo inicial de 30 minutos; configurável de 5 minutos a 24 horas após confirmar os limites da fonte. Sem calendário oficial integrado nem atualização de 60 segundos nesta etapa.
- Se a base estiver vazia, recebe apenas o último resultado válido; sinaliza lacunas até ele. Não representa uma carga histórica completa.
- Recupera até cinco concursos novos por modalidade e ciclo, sem avançar sobre lacunas incrementais.
- Reparação de lacunas anteriores ao último armazenado é opt-in; ocorre quando não existem concursos novos, em lotes de até cinco posições. Priorize arquivo histórico oficial para carga inicial.
- Inserção transacional, chave primária e comparação de dados existentes; divergências e datas incoerentes fazem o lote ser revertido.
- Worker único, fila dedicada, expiração de tarefas, lease Redis e limite de execução. Manter apenas uma instância Beat. Redis tem persistência AOF e rede interna sem porta publicada.
- HTTP 401/403/429 pausa toda a coleta até revisão e liberação operativa. Outras falhas não apagam dados existentes. Não tentar contornar bloqueios da Caixa.
- Guarda horário da última tentativa e último sucesso por modalidade no Redis e, a partir da etapa 17, uma observação sanitizada no PostgreSQL. O estado indica dados locais ou remotos observados, não garante completude ou atualidade mundial.
- Ativação desabilitada por padrão. Nenhum serviço externo contratado ou iniciado.

## Iniciar em ambiente de desenvolvimento autorizado

1. Configure e execute a infraestrutura existente com Docker Compose. Aplique a migração head (84e89cebb702 na etapa 17) ao banco antes de iniciar o worker. Não use senhas de exemplo em produção.
2. Crie um usuário PostgreSQL dedicado com CONNECT no banco, USAGE no schema e SELECT/INSERT na tabela lottery_draw e SELECT/INSERT/UPDATE na tabela lottery_sync_status; não precisa DELETE nem permissões administrativas. Configure NEX_SYNC_DATABASE_URL utilizando uma DSN PostgreSQL com credenciais adequadas, sem gravar segredos no Git. Exemplo de formato (placeholders): postgresql://nexsync:SENHA@db:5432/app.
3. Valide a composição (inclua compose.override.yml apenas para desenvolvimento, se necessário):

   `docker compose -f compose.yml -f compose.override.yml -f compose.sync.yml config --quiet`

4. Suba somente os componentes de sincronização, por padrão inativos para rede externa:

   `docker compose -f compose.yml -f compose.override.yml -f compose.sync.yml up -d --build sync-redis sync-worker sync-beat`

5. Somente depois de confirmar o endpoint e as permissões/limites da fonte, defina NEX_SYNC_ENABLED=1 no ambiente local e recrie o worker. Não altere a frequência sem revisão. NEX_SYNC_REPAIR_HISTORY=0 é o padrão.
6. Leia logs e estado da fila. Exemplos (usar os mesmos três arquivos Compose):

   `docker compose -f compose.yml -f compose.override.yml -f compose.sync.yml logs -f sync-worker sync-beat`

   `docker compose -f compose.yml -f compose.override.yml -f compose.sync.yml exec sync-redis redis-cli HGETALL nex:sync:status:lotofacil`

   `docker compose -f compose.yml -f compose.override.yml -f compose.sync.yml exec sync-redis redis-cli GET nex:sync:provider_pause`

   Caso exista pausa de acesso, aguarde o prazo informado pela fonte e revise o acesso permitido; só depois remova a chave nex:sync:provider_pause com DEL. Uma pausa não é autorização para repetir tentativas.

## Limites e validação

O adaptador JSON da Caixa não tem garantia de disponibilidade/estabilidade e a carga histórica completa segue pendente. Nenhum acesso adicional de coleta foi efetuado nesta etapa. Não há WebSocket/SSE ainda: a próxima etapa prevê que o painel acompanhe eventos após persistência confirmada e exiba a última atualização e o estado de indisponibilidade.

57 testes offline passaram, incluindo 9 testes do motor novo (bootstrap, lote limitado, idempotência, reparo, falha e restrição). A sintaxe Python e YAML foi validada. A tentativa de resolver as dependências do worker via pip expirou durante o download do Celery; a instalação completa não foi verificada. Ainda não executados: build Docker, testes reais de Redis/Celery/PostgreSQL, migração em ambiente completo, carga, reconexão e lease distribuído. Antes de produção: validar o serviço com servidor mock, testar persistência e interrupções, revisar segredos, fazer backup do banco e definir alerta de dados desatualizados. A arquitetura não constitui previsão de sorteios.
