# Calibração do laboratório — frozen-brier-null-calibration-v1

Protocolo de pesquisa separado do gerador e do compromisso prospectivo existente.
Não modifica produção, banco, sincronização ou estratégias disponíveis ao cliente.

- Reutiliza o benchmark congelado: 70% inicial para ajuste, 30% final reservado.
- Compara três modelos de frequência predefinidos com a referência uniforme por Brier marginal.
- Condicionado ao treino fixo, simula 399 históricos reservados de sorteios uniformes independentes, de tamanho idêntico ao real, com semente 20261207.
- Cada sorteio sintético é sem reposição; todos os modelos são avaliados nos mesmos sorteios.
- Relata diferença observada, média e intervalo central de 95% da distribuição nula (não é intervalo de confiança do efeito), p unilateral inferior de Monte Carlo com correção +1 e Bonferroni para três comparações dentro de uma modalidade.
- A correção não cobre comparações entre modalidades, experimentos repetidos ou modelos adicionais. O histórico retrospectivo já explorado não é confirmação independente.
- Não calcula retorno financeiro, não fornece dezenas, não seleciona modelos e não altera a pesquisa prospectiva de 3848–3897.
- Uma planilha oficial validada com pelo menos 200 concursos consecutivos é indispensável para execução histórica. A origem declarada não comprova autenticidade.

## Execução offline

Na raiz do repositório, após validar a integridade e procedência do CSV canônico:

`PYTHONPATH=backend python experiments/calibrate_benchmark.py historico.csv --source-url https://loterias.caixa.gov.br/ --modality lotofacil`

Testes: `PYTHONPATH=backend:experiments python -m unittest discover -s experiments -p 'test_calibration.py' -v`.

## Ensaio sintético

Em 300 sorteios uniformes gerados pela fixture existente (210 treino, 90 teste), os três modelos tiveram Brier maior do que a referência uniforme; os p ajustados foram 0,36, 1,00 e 0,6825. Não há evidência de vantagem nessa amostra sintética. O teste com repetição constante artificial detecta sinal deliberadamente inserido; não representa resultados reais.

Validação local: cinco testes novos e sete regressões do benchmark passaram. A interface, integração com banco, execução em base oficial e CI remoto ainda não foram verificados nesta etapa. Não houve aposta ou gasto.
