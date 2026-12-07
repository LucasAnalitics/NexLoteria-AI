# Etapa 12 — Laboratório de otimização combinatória

Pesquisa offline restrita à Lotofácil, sem alterar o gerador de produção. Os quatro novos métodos usam exclusivamente a estrutura combinatória de 25 dezenas, sorteio e jogo de 15, e grupos fixos de cinco combinações distintas. Nenhuma escolha de dezenas usa resultados históricos.

## Método

Com duas combinações A e B, a população se divide em A∩B, A\B, B\A e exterior. O número de resultados em que ambas alcançam ao menos 11 acertos é calculado exatamente por soma de produtos de coeficientes binomiais sobre as quatro classes. O objetivo soma esse número para os dez pares do grupo. Minimizá-lo maximiza o limite inferior de Bonferroni da cobertura (truncado em zero); não necessariamente maximiza a cobertura exata da união. A expectativa de quantidade de combinações premiadas permanece igual para todos os grupos de cinco sob sorteios uniformes. Nenhuma premiação garantida.

- Fechamento cíclico experimental: permutação das 25 dezenas, cinco janelas de tamanho 15 deslocadas de cinco em cinco. Não é fechamento com garantia de prêmio.
- Busca gulosa: 64 candidatos por inclusão, minimiza acréscimo da sobreposição de eventos premiáveis.
- Genético: população inicial de oito grupos gulosos, 40 gerações, quatro elites e oito filhos em cada geração, cruzamento e uma mutação de troca de dezena, preserva unicidade.
- Simulated annealing: 600 propostas de mutação, resfriamento geométrico, mantém melhor solução visitada.
- Referências: uniforme e diversidade de pares originais, sem alteração.

## Dados históricos e resultados
Recorte idêntico ao piloto anterior (3.846 concursos 1–3846), CSV de terceiro Mundo das Loterias: https://mundodasloterias.com.br/dados/sorteios-lotofacil.csv. SHA-256 bruto 9aa76855835d09a7f15cf7ca3301417379c1391f2f22cb9d31fe0360d212189c; SHA-256 do CSV canônico c7b84b4c7090f2e39dd6ff815aa23ed486e8683528be2b9aec4f65c634c54f25. Conferência anterior de três concursos na Caixa (1, 2693, 3846); não autenticados integralmente. Não importado no banco. Data da análise: 06/12/2026.

O período 2693–3846 (1.154 concursos) já foi estudado; portanto, comparação exploratória e não teste confirmatório independente. Oito grupos de cinco por estratégia, sementes 8001–8008, 9.232 comparações grupo–concurso por estratégia. Relatório agregado em OPTIMIZATION-HISTORICAL-PILOT.json. Não houve apostas, ajuste ao período histórico ou promoção de algoritmo.

Reproduzir com CSV canônico:
```bash
PYTHONPATH=backend python experiments/validate_optimization.py arquivo.csv --source URL_HTTPS
```
A CLI não autentica a origem: registra a URL e o hash e exige histórico contínuo de 200–10.000 concursos da Lotofácil. A base original não é redistribuída neste pacote.

## Próximos marcos
Autenticação integral do histórico, protocolo prospectivo congelado antes de novos concursos, comparação com cobertura teórica exata e revisão dos objetivos por faixa. Nenhum resultado autoriza prever sorteios ou prometer lucro.

80 testes isolados passaram. Compilação dos módulos analíticos aprovada. O backend completo (Python 3.14), frontend, CI e integração de produção permanecem pendentes. Nenhum serviço pago utilizado. Repositório local, sem publicação.
