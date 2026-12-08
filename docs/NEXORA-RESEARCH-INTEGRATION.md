# NXL-001 — Integração da pesquisa científica

Objetivo: disponibilizar resultados agregados reproduzíveis no painel, sem alegar vantagem preditiva ou recomendar apostas.

- Preservar os protocolos congelados e o controle de qualidade de lab_report.
- Executar calibração Monte Carlo fora do caminho de requisição interativa; limitar concorrência e recursos.
- Identificar relatórios por modalidade, hash canônico e versão do protocolo; invalidar quando o histórico mudar.
- Exibir métricas Brier, log-loss, diferenças versus uniforme e p ajustados, com limitações explícitas.
- Não tratar erro marginal como probabilidade de premiação. Não promover modelos por resultados retrospectivos.
- Preservar o protocolo prospectivo existente e separar dados de desenvolvimento de confirmação independente.
- Testar histórico inválido, atualização, isolamento temporal, falhas de processamento, autorização e regressões.

Estado: requisitos registrados; implementação, CI, homologação com dados oficiais e publicação pendentes.
