# Etapa 07 — Laboratório no painel e controle de qualidade

## Histórico

O portal oficial mantém uma seção de download de resultados, informada também no Manual de Produtos de março de 2026. Endpoints de planilhas divulgados em projetos comunitários foram consultados diretamente em 06/12/2026:
- Lotofácil: HTTP 404, LOTOFACIL.xlsx não encontrado.
- Mega-Sena: HTTP 404, MEGA_SENA.xlsx não encontrado.
- Quina: HTTP 404, QUINA.xlsx não encontrado.

Não foi obtida nenhuma planilha nem iniciada uma coleta em massa. A única amostra real continua em data/reference (um concurso Lotofácil). O importador XLSX/CSV continua disponível. A origem da planilha deve ser conferida no portal oficial antes da importação. Não substitua o histórico por dados simulados ou de origem desconhecida.

Fontes: https://loterias.caixa.gov.br/Paginas/lotofacil.aspx e https://loterias.caixa.gov.br/Paginas/quina.aspx; seção 18.1.3 do Manual de Produtos da Caixa de março de 2026.

## API e painel

GET /api/v1/analytics/laboratory/{modality} exige usuário autenticado e usa somente o histórico armazenado. Não altera o banco. Lê no máximo 10.001 registros para detectar excesso do limite de 10.000, e retorna contagem de linhas lidas, último concurso local e lacunas até esse concurso. Exige dados contínuos desde concurso 1, no mínimo 200 registros, dezenas válidas, datas ordenadas e metadados de origem Caixa (HTTPS, host exato autorizado, sem credenciais, SHA-256 em formato válido). Não prova a autenticidade do arquivo ou se a base está atualizada.

Se qualquer verificação falhar, não executa comparação. Em caso de sucesso, usa o protocolo fixo da etapa 06 e retorna métricas agregadas, sem combinações ou sugestões de apostas. O dashboard consulta o endpoint ao acionar Analisar histórico, mostra o estado da base, intervalos de treino/teste e métricas em tabela responsiva. Ao trocar de modalidade, a consulta anterior é cancelada e seu estado descartado. Não há fallback sintético.

## IA em nuvem — desenho proposto (não implementado)

O motor matemático permanece local e determinístico. Uma futura camada opcional de explicação pode consumir apenas o relatório agregado versionado do laboratório, sem usuário, e-mail, token, números individuais nem credenciais. O provedor deve ser substituível, configurado no backend, com prazo máximo, orçamento, limites de requisições e validação de saída. Falhas do provedor não alteram as métricas nem impedem a visualização local. O texto não deve alegar ganhos, prever resultados ou recomendar aposta. Nenhuma API externa de IA foi chamada, nenhum custo foi gerado; integração depende de escolha de provedor e autorização de configuração.

## Validação

48 testes isolados passaram (7 novos testes de qualidade e origem declarada). Compileall do backend passou. Dois testes de integração API foram acrescentados, mas ainda não executados: ambiente sem SQLModel, SQLAlchemy, Docker e dependências frontend. Build React/TypeScript, PostgreSQL, CI remoto e navegador não foram validados. Antes de produção, executar testes de API, frontend, controle de carga e rate limit, revisar a origem e a atualidade da base. Nenhum repositório público criado nesta etapa.
