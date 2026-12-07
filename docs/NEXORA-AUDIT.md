# Etapa 03 — Laboratório de auditoria e conversão XLSX

Fontes oficiais identificadas: https://loterias.caixa.gov.br/Paginas/lotofacil.aspx e https://loterias.caixa.gov.br/Paginas/quina.aspx e https://loterias.caixa.gov.br/Paginas/Mega-Sena.aspx. A seção de resultados históricos é a fonte a ser consultada. Nenhum arquivo oficial foi obtido ou importado neste ambiente. Os testes usam exclusivamente dados sintéticos.

## Conversão

Em ambiente Python isolado instale openpyxl e consulte:
`PYTHONPATH=backend python -m app.analytics.xlsx_history --help`.

Forneça um XLSX revisado e os nomes exatos dos cabeçalhos de concurso, data e cada dezena. Os nomes das colunas devem ser conferidos na planilha real; não são presumidos pelo programa. O conversor rejeita fórmulas nos campos importados, cabeçalhos ausentes, dezenas inválidas e arquivos fora dos limites. O arquivo CSV de saída não pode existir anteriormente. Preserve o arquivo XLSX original e ambos os hashes exibidos. Depois use o importador da etapa 02.

## Auditoria

`PYTHONPATH=backend python -m app.analytics.audit_cli --help`.

O programa analisa 20 a 10.000 concursos consecutivos, compara a dispersão agregada das frequências e o desvio médio de interseção entre sorteios adjacentes com simulações uniformes independentes sem reposição. Os valores-p empíricos usam a correção +1 e Bonferroni para os dois testes em cada modalidade. Se várias modalidades forem investigadas em conjunto, é necessária uma correção adicional pré-especificada. O número de simulações é limitado a 99–1999. A semente padrão é 2026.

Pequenos valores-p sinalizam discrepâncias a investigar, não comprovam fraude nem capacidade preditiva. Valores grandes não comprovam aleatoriedade. Lacunas cronológicas são rejeitadas. Não são produzidos rankings de dezenas nem recomendações de apostas.

## Testes

22 testes unitários aprovados neste ambiente. Incluem planilhas sintéticas, detecção de fórmulas e inconsistências, reprodutibilidade e uma sequência deliberadamente artificial. O serviço full stack e a migração PostgreSQL continuam sem validação de integração. O GitHub ainda não está sincronizado.
