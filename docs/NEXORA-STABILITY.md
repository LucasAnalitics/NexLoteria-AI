# Etapa 16 — Replicação de estabilidade matemática

Protocolo lotofacil-fixed-seed-replication-v1: 12 sementes novas consecutivas (16001–16012), sem interseção com as oito sementes das etapas anteriores. Todos os oito métodos incluídos, cinco combinações distintas por grupo, 96 grupos no total. Nenhum grupo excluído e nenhuma seleção a partir de resultados históricos. Universo matemático integral de 3.268.760 resultados por grupo: 313.800.960 observações grupo–resultado. Processamento paralelo limitado a 1–4 processos (padrão 2).

Por método: média, mediana, mínimo, máximo e desvio padrão populacional descritivo, além da diferença pareada por semente em relação à referência uniforme, contagem de sementes acima/abaixo/iguais, e resumo de cada limiar cumulativo. A dispersão entre estes grupos não é intervalo de confiança nem garantia sobre outras sementes. A igualdade da semente é somente convenção para pareamento; não implica independência dos métodos. Todos os resultados de 15 acertos são igualmente cobertos (cinco por grupo) e a soma de eventos combinação–prêmio é idêntica (20.767.560 por método). Não demonstra vantagem preditiva ou lucro.

## Resultados históricos
Comparação adicional no histórico de terceiro já utilizado (1.154 concursos, 2693–3846). SHA-256 do arquivo canônico: c7b84b4c7090f2e39dd6ff815aa23ed486e8683528be2b9aec4f65c634c54f25. Fonte: https://mundodasloterias.com.br/dados/sorteios-lotofacil.csv. O histórico foi conferido amostralmente anteriormente junto à Caixa, não autenticado integralmente. O período foi avaliado antes, portanto novos grupos não tornam este teste independente. Todos os hashes dos grupos coincidem com a enumeração exata. As frequências históricas são exploratórias, não previsão de sorteios.

- Annealing: 49,692% cobertura matemática; 49,726% frequência histórica.
- Híbrido 11+: 49,733% cobertura matemática; 49,639% frequência histórica.
- Híbrido multiobjetivo: 49,733% cobertura matemática; 49,473% frequência histórica.
Os híbridos têm diferenças pequenas e não demonstram superioridade geral. A variação de resultados entre grupos e a escolha de objetivo afetam os resultados. A referência aleatória variou entre 40,812% e 44,855% na enumeração dos novos grupos.

## Reprodução
```bash
PYTHONPATH=backend python experiments/validate_stability.py --workers 2 > frontend/src/data/stability-exact.json
PYTHONPATH=backend python experiments/validate_stability.py --historical arquivo.csv --source URL_HTTPS > docs/STABILITY-HISTORICAL-PILOT.json
```

Painel científico apresenta exclusivamente as contagens agregadas do estudo matemático, rotuladas como tais, sem gerar recomendações nem seleção automática. Nenhum método alterado no gerador público. O protocolo prospectivo 3848–3897 continua intacto, ainda sem testemunho externo independente e sem monitoramento contínuo ativo. Nenhum resultado futuro obtido nesta etapa.

102 testes isolados passaram (cinco novos). Compilação analítica passou. Testes do frontend, API integrada, PostgreSQL, deployment e CI remoto continuam pendentes. Sem apostas ou serviços pagos.
