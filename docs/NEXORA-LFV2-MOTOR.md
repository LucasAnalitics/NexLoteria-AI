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
