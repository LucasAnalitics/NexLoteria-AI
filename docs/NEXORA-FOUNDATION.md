# NexLoteria AI — Fundação experimental

- Base: Full Stack FastAPI Template (MIT), upstream a79cf1cd4c4b3884b24a9361844726736ae423fb.
- Escopo inicial: plataforma analítica responsiva, probabilidades teóricas, avaliação científica sem apostas reais.
- Não há integração de IA, pagamentos, mecanismo de previsão ou ingestão de dados reais nesta versão.
- O endpoint GET /api/v1/analytics/probabilities/{modality} suporta lotofacil, megasena e quina.
- A distribuição hipergeométrica é calculada exatamente com Fraction; os valores da API são representações decimais.
- O dashboard consulta a API e apresenta faixas de premiação de uma aposta simples, sem sugerir combinações.

## Validação isolada (Python padrão)

Na raiz: `PYTHONPATH=backend python -m unittest discover -s experiments -v`

## Ambiente completo

Consulte development.md do template. Use versões de Python e Bun exigidas pelo projeto. Substitua todos os segredos de exemplo do .env antes de qualquer implantação; não versione credenciais reais. Verifique os fluxos de autenticação, configuração de e-mail, migrações e CI antes de publicar.

## Próximas frentes em paralelo

1. SaaS: identidade visual, navegação, PWA, gestão de conta, testes de acessibilidade e integração.
2. Pesquisa: importação oficial auditável, testes com dados reservados, simulações sem apostas, comparação com hipótese nula e correção de múltiplos testes.
3. Segurança: revisar dependências, permissões, configuração de implantação e segregação dos dados.

O resultado da pesquisa pode ser nulo. A interface não deve anunciar vantagens ou promessas que não tenham comprovação independente.

## Experimento inicial

`PYTHONPATH=backend python experiments/validate_null_model.py` executa 100 mil sorteios sintéticos por modalidade com uma semente reproduzível. Consulte NULL-MODEL-RESULTS.txt. O objetivo é verificar a hipótese nula, não demonstrar capacidade de previsão.

Sete testes unitários foram executados com sucesso. O build full-stack ainda não foi executado: o ambiente atual não dispõe de Docker, Bun nem Python 3.14, exigidos pela versão upstream.
