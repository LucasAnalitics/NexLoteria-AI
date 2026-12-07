# Etapa 09A — Gerador de combinações para o cliente

Funcionalidade do SaaS, sob demanda, sem realizar apostas, pagamentos ou integrações de compra. O cliente escolhe a modalidade e a estratégia de composição. A API autenticada retorna de 1 a 10 combinações numéricas distintas por solicitação, validadas pelas regras numéricas do catálogo.

- Uniforme: seleção aleatória sem reposição, com rejeição de combinações repetidas.
- Diversidade: seleção gulosa entre até 48 candidatos por combinação, buscando novos pares de dezenas em relação às combinações já produzidas. A função-objetivo é cobertura de pares, não probabilidade de premiação nem retorno financeiro. Não garante encontrar o máximo global.
- Limites: seis modalidades numéricas; Timemania e Dia de Sorte não incluem componentes auxiliares. Não são bilhetes completos nessas modalidades.
- Os modelos históricos permanecem no laboratório, separados do gerador, porque ainda não demonstraram superioridade em validação fora da amostra.
- Nenhuma estratégia tem acerto comprovado superior ao acaso; todas as combinações simples válidas de uma mesma modalidade têm igual probabilidade individual sob sorteio uniforme.
- Interface responsiva com avisos de escopo, custo e ausência de garantia; sem seleção de quantias monetárias, compra ou envio de apostas.

## Validação
61 testes offline aprovados, incluindo 4 novos testes do gerador. A sintaxe Python foi validada. Build React/TypeScript, autenticação de ponta a ponta, banco, Docker e a API integrada continuam pendentes por ausência de dependências no ambiente. Não foi realizada aposta. O histórico oficial completo ainda está pendente.

A etapa originalmente prevista de atualização em tempo real permanece pendente; esta etapa 09A responde à solicitação de montar as dezenas pelo software.
