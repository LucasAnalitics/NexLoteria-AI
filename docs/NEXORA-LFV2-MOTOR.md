# Motor LF V2 0.3 — fonte auditável e cobertura exata

A edição Windows LFV2 0.3 usa um motor JavaScript independente do backend FastAPI. O arquivo `experiments/lfv2_motor.mjs` reúne o núcleo da edição offline (stream, referência LF-v1, aprendiz, seletor e diagnóstico), preservando as combinações determinísticas e os critérios existentes. Não é um novo modelo ou uma mudança do gerador da API.

## Alterações

- Validação antes do cálculo: mínimo de 50 concursos consecutivos a partir do primeiro, datas ISO válidas e não decrescentes, exatamente 15 dezenas distintas de 1 a 25, janela inteira não negativa.
- `coverageAudit`: para os três métodos com interseção máxima de 10 dezenas, contabiliza concursos com pelo menos 13, 14 ou 15 acertos e calcula a expectativa nula, sem confundir eventos de bilhete e concurso.
- Compatibilidade com registros antigos de quatro e atuais de oito combinações. Rejeita sobreposição, contagens impossíveis e registros repetidos ou fora de ordem.
- Não consulta API externa. Não incorpora dados pessoais nem o histórico local nesta fonte. Não modifica a lógica de seleção, os pesos ou o protocolo prospectivo.

Para dois bilhetes atingirem pelo menos 13 simultaneamente, é necessária uma interseção de pelo menos 11 dezenas. Assim, para grupos que respeitam o limite de dez, a união dos eventos para 13+, 14+ ou 15 é disjunta. Cada bilhete cobre respectivamente 4.876, 151 ou 1 dos 3.268.760 resultados equiprováveis. Isso mede cobertura sob hipótese uniforme e independente, não poder preditivo.

## Verificação

Execute `node --test experiments/test_lfv2_motor.mjs` (Node 22+).

Teste local com a base da edição Windows até 3852, últimos 500 concursos (3353–3852), oito simulações por método:
- Seletor: 4 concursos com 13+, nenhum com 14+ ou 15; expectativa nula 5,967 / 0,185 / 0,00122.
- Erro de Brier médio (histórico completo após aquecimento): 0,24002786091274894, referência 0,24.
- Log da razão de evidência: -5,664039685406568; pesos aprendidos ativados em 0 concursos.
- A comparação estrutural entre o resultado anterior e o motor auditado, excluída a nova propriedade coverage, verificou identidade de todos os demais campos. Nenhuma vantagem preditiva demonstrada.
- Os dados históricos são da edição existente, sem verificação independente de origem neste teste.

O módulo não faz deploy, não modifica o aplicativo já instalado e não envia apostas.

## Validação prequential por blocos fixos — atualização do mesmo LFV2 0.3

Além da cobertura, `evaluate()` retorna `validation`: a comparação das probabilidades marginais já existentes com as marginais calculadas exatamente para a distribuição auxiliar usada na razão de evidência. O cálculo usa polinômios simétricos elementares em logaritmos, com prefixos e sufixos; não enumera todas as combinações.

O motor avalia o resultado de cada concurso somente **depois** de calcular as probabilidades a partir dos anteriores; o aprendizado permanece igual. Os blocos de 100 são consecutivos e disjuntos, ancorados no concurso 51, e não dependem da janela de apresentação dos jogos. Um último bloco incompleto é mostrado separadamente e não conta no indicador de estabilidade. As previsões compartilham treinamento acumulado: os blocos não devem ser interpretados como amostras estatisticamente independentes. Nenhuma alteração no seletor ou nas combinações foi aplicada.

As métricas Brier e log loss são perdas (menor é melhor). A referência uniforme tem erro Brier 0,24 e log loss 0,673011667. O modelo condicional exato representa o modelo auxiliar de evidência, não a distribuição de geração dos jogos.

### Reexecução da base interna (concursos 1–3852)

Aquecimento: 50. Avaliação: 51–3852 (3.802 concursos), 38 blocos completos mais 2 concursos.

| Método | Brier médio | Log loss marginal | Blocos completos melhores em ambas as perdas |
|---|---:|---:|---:|
| Uniforme | 0,240000000 | 0,673011667 | Referência |
| LFV2 existente | 0,240027861 | 0,673069784 | 8 / 38 |
| Condicional exato | 0,240029754 | 0,673073737 | 8 / 38 |

A razão de evidência acumulada (log) permaneceu -5,664039685406568. Pesos ativos em 0 concursos. A superioridade preditiva não foi demonstrada; os números são descritivos e retrospectivos.

Regressão: todos os campos do resultado anterior permaneceram idênticos, salvo a adição de `validation`. Nove testes locais passaram, incluindo enumeração exata em universo pequeno, normalização, invariância a deslocamento comum dos log-pesos, janelas fixas, bloqueio de vazamento temporal, validação de escores e preservação das combinações via hash da fixture.

A mudança não promove a distribuição auxiliar a modelo de geração e não modifica registros já feitos. A avaliação prospectiva com protocolo congelado antes de novos concursos permanece necessária.
