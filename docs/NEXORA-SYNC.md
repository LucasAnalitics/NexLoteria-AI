# Etapa 05 — Sincronização com o portal Caixa

O adaptador consulta somente o domínio HTTPS servicebus2.caixa.gov.br, endpoint do Portal de Loterias identificado em documentação comunitária e observado diretamente para Lotofácil em 06/12/2026. Não é API publicamente documentada com garantia de estabilidade. Mantém-se o importador Excel e CSV como alternativa. Não se deve contornar bloqueios nem limitação de taxa.

Uma amostra real de referência (Lotofácil, concurso 3846, 04/12/2026) foi transcrita manualmente dos campos da resposta observada, validada com sucesso em modo sem gravação e incluída em data/reference. As consultas aos endpoints de Mega-Sena, Quina e três concursos específicos ficaram indisponíveis no acesso atual. Nenhum histórico completo foi obtido ou gravado em PostgreSQL.

## Comandos no ambiente autorizado
- `PYTHONPATH=backend python -m app.analytics.sync_caixa --modality lotofacil` valida último resultado, sem gravação.
- Acrescente `--start 1 --end 100` para consultar um intervalo explícito (máximo 100 por lote), com espera entre consultas. Preferir arquivo histórico oficial para a carga inicial.
- Acrescente `--apply` somente com banco configurado e migração aplicada, para persistir atomicamente. Conflitos não sobrescrevem registros.
- Após carga inicial completa e auditada, use `--incremental --apply` no agendador do ambiente de produção. O mecanismo consulta até 100 concursos posteriores ao maior número local e não avança além de um lote. Ele pressupõe histórico inicial sem lacunas; lacunas anteriores ao maior número devem ser reparadas mediante intervalo explícito. Nenhum agendador foi ativado aqui.
- Timemania e Dia de Sorte continuam restritos ao componente numérico; o restante depende de modelagem específica.

O transporte possui timeout, limite de tamanho, rejeição de redirecionamentos, validação de identidade, data e dezenas, hash de bytes e tentativas limitadas em falhas transitórias (sem repetir HTTP 429). Testes de parser e lote simulado são offline. O transporte real, persistência PostgreSQL, build frontend e scheduler não foram executados neste ambiente. 34 testes unitários aprovados. Não há previsões nem apostas realizadas.
