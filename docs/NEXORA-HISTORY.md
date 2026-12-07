# NexLoteria AI — Etapa 2: histórico de concursos

O banco de produção permanece PostgreSQL. A migração Alembic `4ad8c209bf01` cria a tabela de histórico, com chave composta (modalidade, concurso), data, dezenas e procedência (URL declarada e SHA-256 do CSV original). O hash identifica os bytes importados; não comprova sozinho sua autenticidade. Ainda não foram obtidos/importados dados reais. O responsável pela importação deve verificar a fonte e converter o arquivo oficial para o formato canônico.

## Importação manual

CSV UTF-8, cabeçalho `modalidade,concurso,data,dezenas`; modalidades `lotofacil`, `megasena`, `quina`; data ISO; dezenas separadas por espaços. O carregador ordena dezenas, valida quantidade, intervalo, data, identificação e duplicatas; rejeita divergências. Validação por padrão não escreve no banco. A gravação exige `--apply` e utiliza uma transação única, sem sobrescrever concursos existentes.

1. Verificar a fonte e preparar o CSV.
2. Executar a migração `alembic upgrade head` no ambiente backend configurado.
3. Na raiz, validar com `PYTHONPATH=backend python -m app.analytics.import_history arquivo.csv --source-url URL_HTTPS`.
4. No ambiente backend configurado, adicionar `--apply` somente depois da validação da fonte e do arquivo.

A API `GET /api/v1/analytics/history/{modality}?offset=0&limit=25` oferece leitura paginada; a interface consulta os cinco concursos mais recentes e indica claramente se não houver dados.

## Validação

13 testes unitários passaram (7 de probabilidade, 6 de importação). Não foi possível rodar a migração real, os testes de integração FastAPI/PostgreSQL ou o build React neste ambiente por falta das dependências e ferramentas exigidas. Não há dados simulados apresentados como reais, previsão de sorteios ou apostas.
