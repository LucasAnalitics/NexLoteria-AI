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

## Protocolo prospectivo LFV2 0.3 — 50 concursos inéditos

`experiments/lfv2_prospective.mjs` implementa uma sequência de 50 concursos consecutivos a partir do último resultado manual importado. Usa o mesmo motor congelado, com atualização sequencial dos pesos conforme as regras existentes (sem calibrar novamente as regras), e uma rota `forecastNext` de diagnóstico que não gera combinações. O hash da fonte do motor, o hash do protocolo e a versão do Node ficam fixos no estudo. Não altera a série anterior da edição Windows nem a converte retroativamente.

A ordem é obrigatória: comprometer o próximo concurso com o histórico anterior, preservar o hash e **somente depois** importar um novo resultado, conferir e preparar o próximo. O estudo rejeita lacunas, duplicidade, mudanças no histórico, código divergente, alterações nos escores ou na configuração. O relatório verifica hashes e pode reproduzir os compromissos com o motor congelado. Um hash isolado **não prova anterioridade**: é preciso preservar o compromisso em registro externo confiável antes do sorteio; a ferramenta não verifica tal testemunho nem autentica a fonte dos resultados. Datas oficiais são interpretadas no fuso America/Sao_Paulo.

O critério primário fixo é log da razão de evidência conjunta >= ln(20), exclusivamente no encerramento da janela, no modelo condicional auxiliar. Os escores Brier e log loss marginais são métricas secundárias. A comparação é com o modelo uniforme; contagens de simulações e valores financeiros não são avaliados neste protocolo. Mesmo que os critérios sejam atingidos, o resultado somente sinaliza revisão, nunca habilita automaticamente novos pesos ou garante previsão. O teste de 50 concursos sintéticos é de funcionamento, não eficácia.

### Uso local (Node 24)

O histórico pode ser o backup completo JSON da edição Windows (campo `rows`), um vetor JSON de linhas canônicas ou CSV com cabeçalho `modalidade,concurso,data,dezenas`, modalidade lotofacil, datas ISO e dezenas separadas por espaço. Use uma cópia de histórico **atualizada com todos os últimos resultados oficiais** antes de começar; não use uma base antiga para apresentar resultados já conhecidos como inéditos.

    node experiments/lfv2_prospective_cli.mjs start historico.json estudo.json
    node experiments/lfv2_prospective_cli.mjs report estudo.json

O primeiro comando cria o estudo e registra o compromisso para o próximo concurso; não sobrescreve um estudo existente. Depois de cada sorteio, adicione precisamente seu resultado oficial ao histórico manual:

    node experiments/lfv2_prospective_cli.mjs resolve historico.json estudo.json
    node experiments/lfv2_prospective_cli.mjs prepare historico.json estudo.json
    node experiments/lfv2_prospective_cli.mjs audit historico.json estudo.json

Repita somente enquanto houver concursos restantes. No último, use `resolve` e `report`, sem `prepare`. Não use duas instâncias; a CLI usa arquivo de bloqueio e escrita local atômica. Preserve cópias e os hashes originais.

Testes: `node --test experiments/test_lfv2_motor.mjs experiments/test_lfv2_prospective.mjs`. A suíte cobre 50 concursos sintéticos com reprodução de todos os compromissos, limite da janela, adulterações, histórico alterado, CLI e impossibilidade de sobrescrever estudos. A regressão local sobre a base interna de 3852 concursos preservou exatamente as combinações e os relatórios anteriores. A série real **não foi criada** porque a base interna termina no concurso 3852; é necessário alimentar os resultados oficiais mais recentes. O módulo é executável em Node; a integração à edição instalada e a testemunha temporal externa permanecem pendentes.
