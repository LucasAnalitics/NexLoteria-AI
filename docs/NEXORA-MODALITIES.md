# Etapa 04 — Expansão multimodal

O registro de modalidades distingue as seis análises numéricas implementadas de cinco famílias com modelos ainda pendentes. API GET /api/v1/analytics/modalities e seleção no dashboard atualizadas. A Lotomania usa universo 00–99, inclui a faixa de zero acertos e não usa a fórmula simplificada de prêmio máximo de jogos com mesma quantidade de dezenas escolhidas e sorteadas. Timemania e Dia de Sorte têm análise parcial exclusivamente numérica: Time do Coração e Mês de Sorte ficam explicitamente fora da importação e do cálculo atual.

| Modalidade | Escopo |
|---|---|
| Lotofácil, Mega-Sena, Quina, Lotomania | Dezenas |
| Timemania, Dia de Sorte | Dezenas, sem componente adicional |
| Dupla Sena | Pendente: dois sorteios por concurso |
| Super Sete | Pendente: sete colunas, repetição entre posições |
| +Milionária | Pendente: combinação de dezenas e trevos |
| Federal | Pendente: bilhetes e derivações |
| Loteca | Pendente: resultados de futebol |

Referências oficiais: https://loterias.caixa.gov.br/Paginas/regras-sorteios.aspx, https://loterias.caixa.gov.br/Paginas/Lotomania.aspx, https://loterias.caixa.gov.br/Paginas/Timemania.aspx e https://www.caixa.gov.br/Downloads/loterias-manual-de-produtos/MANUAL_DE_PRODUTOS_v18.pdf.

27 testes unitários aprovados. Simulação sintética com 100 mil sorteios por modalidade numérica, confira NULL-MODEL-EXPANSION.txt. Nenhum resultado oficial foi importado. Não há capacidade preditiva demonstrada. A compilação e integração full-stack ainda não foram validadas e o repositório remoto ainda não está sincronizado.
