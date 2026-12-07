# Etapa 14 — Motor híbrido experimental

Lotofácil, grupos de cinco combinações, oito sementes fixas 8001–8008. Dois perfis: hybrid11 (pesos [1,0,0,0]) e hybrid_balanced ([4,2,1,1]) nos limiares cumulativos 11+, 12+, 13+, 14+. Penalidades de interseção de eventos calculadas por combinatória exata e normalizadas pela quantidade de resultados que premiariam uma combinação individual no limiar correspondente; soma ponderada dos dez pares. É um objetivo substituto baseado em limites inferiores de Bonferroni, não uma prova de ótimo global.

A inicialização usa três grupos gerados pelos métodos guloso, genético e annealing anteriores. 24 gerações com cruzamento, mutação e elitismo, depois 500 passos de resfriamento; mantém o menor custo visitado. A semente da busca híbrida é semente do grupo + 14000. Não usa sorteios, históricos ou dados de cliente para otimizar. Não altera o gerador de produção.

## Enumeração matemática
3.268.760 resultados possíveis avaliados para cada grupo. 78.450.240 observações grupo–resultado (3 métodos × 8 grupos). A comparação utiliza limiares cumulativos; 11+ significa 11,12,13,14 ou 15. Não somar as linhas. A referência Annealing tem hash idêntico à etapa 13. Os três métodos têm 13.845.040 eventos combinação–prêmio, e 40 observações grupo–resultado de 15 acertos por método. Nenhum aumento de expectativa de quantidade de prêmios ou da cobertura principal.

ProcessPoolExecutor com inicialização de universo por processo, limite de 1–4 trabalhadores, padrão 2. Relatório pré-calculado em frontend/src/data/hybrid-exact.json, com hashes e contagens por grupo. Componente HybridResearch aparece apenas na Lotofácil, não chama trabalho pesado via API.

```bash
PYTHONPATH=backend python experiments/validate_hybrid.py --workers 2 > frontend/src/data/hybrid-exact.json
```

## Histórico piloto
Base de terceiro: https://mundodasloterias.com.br/dados/sorteios-lotofacil.csv, recuperada com mesmo SHA-256 bruto 9aa76855835d09a7f15cf7ca3301417379c1391f2f22cb9d31fe0360d212189c e CSV canônico c7b84b4c7090f2e39dd6ff815aa23ed486e8683528be2b9aec4f65c634c54f25. Período 2693–3846, 1.154 concursos, 9.232 observações grupo–concurso por método, mesmas regras da etapa 12. Conferência oficial amostral anterior (1, 2693, 3846) ainda não equivale a autenticação integral. Relatório docs/HYBRID-HISTORICAL-PILOT.json. Não é avaliação independente; este período já foi estudado. Nenhuma aposta real. Os hashes coincidem entre relatório histórico e cobertura exata. Histórico não publicado no painel como dado oficial.

O perfil hybrid11 obteve cobertura matemática de 49,6977% contra 49,6542% do Annealing (+0,0436 p.p.), mas frequência histórica de 49,5126% contra 49,6642%. O perfil multiobjetivo obteve 49,6775% de cobertura matemática e 49,7509% no histórico. Diferenças pequenas, não evidência de capacidade de prever resultados.

## Prospectivo e validação de software
Manifesto da etapa 13 permanece inalterado e ainda sem testemunho externo de anterioridade; os dois novos perfis NÃO são adicionados ao protocolo já congelado. Nenhum resultado futuro avaliado, nenhuma atividade de monitoramento iniciada. Um novo estudo prospectivo precisa de nova janela e registro independente prévio.

90 testes Python isolados aprovados; compilação analítica aprovada. Build frontend, banco, CI remoto e integração completa ainda não validados, dependências/infraestrutura indisponíveis. Sem serviços pagos. Nenhum método promovido para produção.
