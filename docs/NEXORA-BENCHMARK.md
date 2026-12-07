# Etapa 06 — Laboratório comparativo de modelos

O objetivo é medir, de maneira reproduzível e retrospectiva, se hipóteses fixas de frequências apresentam diferenças fora da amostra em relação à hipótese uniforme. Um modelo não é considerado superior por desempenho no conjunto de treinamento. O laboratório não gera combinações nem oferece recomendações de apostas.

## Protocolo congelado (frozen-holdout-v1)

- Usa de 200 a 10.000 concursos consecutivos por modalidade; rejeita registros inválidos, duplicatas e lacunas.
- Ordena por concurso, verifica consistência cronológica, reserva os 70% iniciais para treino e os 30% finais para teste.
- Compara referência uniforme, frequência de todo o treino, frequência dos últimos 50 concursos de treino e média de pesos iguais dos dois últimos modelos.
- Aplica suavização em ambos os modelos de frequência: prior uniforme equivalente a 20 concursos.
- Nenhum ajuste utiliza dados reservados. Não há seleção automática de modelos ou otimização de parâmetros.
- Mede Brier e log-loss marginais, ambos menores quando melhores. Diferenças negativas indicam somente menor erro observado naquela amostra. Uma probabilidade marginal não é uma distribuição conjunta nem uma estimativa de chance de premiação.
- Produz somente métricas agregadas, intervalos de concursos, versão do protocolo e hash SHA-256 da sequência canônica. O hash identifica os dados analisados, mas não comprova sua origem.
- As métricas são descritivas: não há teste de significância, intervalo de confiança ou correção por seleção de modelos. Antes de qualquer conclusão científica, definir protocolo independente com inferência apropriada, validação adicional e controle de comparações múltiplas. Não reutilizar o teste para escolher parâmetros.
- Loterias com componentes auxiliares continuam restritas às dezenas.

## Execução

Na raiz, para um CSV canônico validado:

`PYTHONPATH=backend python -m app.analytics.benchmark_cli caminho.csv --source-url https://loterias.caixa.gov.br/ --modality lotofacil`

A URL fornecida pelo usuário é metadado de origem; ela não autentica por si só o conteúdo CSV. Importar somente históricos cuja procedência, integridade e completude tenham sido verificadas.

Para reproduzir os exemplos sintéticos:

`PYTHONPATH=backend python experiments/validate_benchmark.py`

O relatório BENCHMARK-SYNTHETIC.json contém 6 sequências uniformes sintéticas de 300 concursos e uma sequência artificial com repetição constante. A sequência propositalmente enviesada testa a sensibilidade do mecanismo; não corresponde a sorteios reais. Na execução sintética com semente 2026, todos os três modelos não uniformes apresentaram Brier superior ao uniforme na Lotofácil; na sequência artificial, o erro foi menor. Nenhuma vantagem real foi demonstrada.

## Estado de validação

41 testes isolados aprovados, incluindo sete novos testes do benchmark. O teste de isolamento confirma que alterações no conjunto reservado não modificam as probabilidades ajustadas. O laboratório funciona localmente sem conexão a APIs de IA; ainda não foi integrado ao painel, nem validado em base oficial completa. O full stack, banco real e deployment continuam pendentes. A única amostra real disponível, concurso 3846 da Lotofácil, é insuficiente para executar o benchmark.
