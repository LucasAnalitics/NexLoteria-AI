# Etapa 11 — Simulador de Monte Carlo

Estudo computacional offline, independente do histórico real e sem alteração do gerador do cliente. Compara os mesmos grupos fixos dos métodos uniforme e diversidade de pares da etapa 10, usando sorteios uniformes independentes virtuais e a mesma sequência de sorteios para ambos os métodos.

## Protocolo
- paired-uniform-monte-carlo-v1; semente de sorteios 27012026, separada das sementes dos grupos (8001–8008).
- 8 grupos fixos de 5 combinações para cada estratégia; quantidade igual, distinta dentro do grupo.
- 200.000 sorteios por modalidade, 1.200.000 no total das seis modalidades; 1.600.000 comparações grupo–sorteio por estratégia e modalidade.
- Bitmasks e bit_count para interseções. Inclui zero acertos da Lotomania e não inclui componentes auxiliares de Timemania e Dia de Sorte.
- Por faixa: contagem de grupos com ao menos uma combinação exatamente naquela faixa e proporção sobre o denominador. Alguma faixa é contabilizada uma vez por grupo; faixas não são mutuamente exclusivas.
- Média simulada de combinações premiadas por grupo e média teórica comum por linearidade da esperança (soma das probabilidades hipergeométricas individuais).
- Intervalo aproximado bilateral de 95% da diferença de cobertura entre os métodos; variância amostral da diferença pareada de proporções por sorteio, não das observações grupo–sorteio dependentes. Intervalo nulo quando há menos de 30 diferenças não nulas ou variância zero. Não é teste confirmatório, não corrige multiplicidade e é condicional aos grupos fixos.
- Hash SHA-256 dos grupos, sementes e protocolo no relatório. Reprodução executada em Python 3.12.16; versões de Python podem alterar implementações da amostragem. Não expõe dezenas fixas.

## Execução
Na raiz do projeto:
```bash
PYTHONPATH=backend python experiments/validate_monte_carlo.py --draws 200000 > frontend/src/data/monte-carlo.json
```
Use --modality lotofacil (ou outra modalidade) para estudo separado; para atualizar o painel, gere o relatório completo. Limite de 1 milhão de sorteios por modalidade por execução. Nenhum serviço externo consultado.

## Resultados e interface
O JSON completo versionado alimenta o painel Monte Carlo, sem disparar trabalho pesado via API. Dados explicitamente virtuais, sem fallback sintético no laboratório histórico. Não há mudança na geração de combinações, ajuste de estratégias ou promoção automática. Resultados não demonstram previsão de sorteios, não são médias sobre todos os grupos que o gerador pode produzir e não implicam maior lucro. Faixas raras não observadas não têm necessariamente probabilidade zero.

## Validação
74 testes Python isolados passaram, incluindo sete novos. Compilação dos módulos analíticos passou. O relatório completo foi gerado localmente nas seis modalidades; nenhum sorteio real foi importado ou apostado. Frontend e integração com o ambiente completo ainda não validados por ausência das dependências e serviços (backend alvo Python 3.14, ambiente atual 3.12). O repositório permanece local.
