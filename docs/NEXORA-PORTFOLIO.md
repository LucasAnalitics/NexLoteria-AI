# Etapa 10 — Comparação de estratégias por faixa de acertos

O laboratório agora compara os dois geradores existentes (uniforme e diversidade de pares), usando o mesmo orçamento **em número de combinações**. Não há alteração no gerador nem seleção automática de estratégias com base no histórico.

## Protocolo fixo
- Identificador: fixed-portfolio-holdout-v1.
- Mesmo período reservado do benchmark marginal: últimos 30% do histórico após o controle de qualidade (200 a 10.000 concursos).
- Grupos fixos, definidos independentemente dos resultados: 8 grupos de 5 combinações para cada método; sementes 8001 a 8008.
- Cada grupo é confrontado com cada concurso reservado, para ambos os métodos.
- Por faixa numérica: quantidade de grupos com ao menos uma combinação exatamente naquela faixa; quantidade de combinações naquela faixa.
- Total de grupos com e sem qualquer premiação numérica e total de combinações premiadas.
- SHA-256 dos grupos de cada método, para auditoria. O relatório não divulga as dezenas utilizadas.
- Lotomania inclui a faixa de zero acertos; Timemania e Dia de Sorte não incluem os componentes auxiliares.
- A mesma observação de sorteio é reutilizada entre os grupos. Os resultados grupo–concurso não são amostras independentes. As contagens por faixa podem se sobrepor; não as some para obter a frequência de algum prêmio.

## API e interface
O resultado fica em report.portfolio_comparison no endpoint autenticado de laboratório existente. O painel mostra os dois métodos lado a lado e o denominador do estudo. Sem base aprovada no controle de qualidade, não retorna estudo. A origem Caixa é declarada, não verificada criptograficamente junto ao provedor. Não faz consulta externa, aposta, pagamento, cálculo de lucro ou previsão.

## Interpretação
Diferenças entre contagens podem decorrer da variabilidade dos sorteios e da estrutura dos grupos. Cobrir mais pares não implica necessariamente cobrir mais resultados premiáveis. Não há evidência de vantagem preditiva; nenhum prêmio é garantido. Não selecionar o melhor método retrospectivo e depois anunciar os mesmos resultados como avaliação independente. Qualquer hipótese nova exige protocolo e amostra futura reservada.

## Validação
67 testes isolados, incluindo seis novos testes de contagem, faixas numéricas, modalidades, igualdade de quantidade, integridade da reserva e independência dos grupos dos resultados. Dados de teste exclusivamente sintéticos. A validação com histórico oficial completo depende de importação. Build frontend, integração HTTP/PostgreSQL e navegador continuam pendentes por falta das dependências/serviços neste ambiente. Sem chamada a IA paga.

Teste de carga isolado: 3.000 concursos sintéticos por modalidade, 24.000 comparações grupo–concurso por método; execução concluída nas seis modalidades. Compilação Python dos módulos analíticos passou. O backend completo requer Python 3.14 (Dockerfile e pyproject); a compilação integral no Python 3.12 disponível encontra sintaxe já existente que é exclusiva de Python 3.14 em api/deps.py. Não foi alterada a versão do projeto.
