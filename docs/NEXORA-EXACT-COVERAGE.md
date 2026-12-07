# Etapa 13 — Cobertura exata e pré-registro local

## Enumeração exata
A rotina offline enumera integralmente as C(25,15) = 3.268.760 combinações possíveis da Lotofácil. Cada uma é confrontada com os mesmos oito grupos de cinco combinações distintas para cada um dos seis métodos da etapa 12. Não há geração aleatória de resultados, nem uso de histórico na enumeração. Hashes dos grupos coincidem com a comparação histórica anterior. Total: 156.900.480 observações grupo–resultado (26.150.080 por método). Cada resultado é equiprovável sob o modelo uniforme.

Os resultados agregados e individuais estão em EXACT-COVERAGE-LOTOFACIL.json. A taxa de alguma faixa corresponde à união de eventos de 11 a 15 acertos dentro de cada grupo, calculada sem dupla contagem. Outras faixas contam resultados que atingem ao menos uma combinação exatamente naquela faixa; podem se sobrepor. Todos os métodos têm a mesma quantidade de eventos combinação–prêmio: 13.845.040, e exatamente 40 observações grupo–resultado de 15 acertos. A distinção na cobertura de faixas menores não aumenta a expectativa de quantidade de combinações premiadas, garante prêmio, demonstra predição ou implica lucro.

A análise é condicional aos grupos fixos; não demonstra solução globalmente ótima para qualquer grupo. Limite de quatro milhões de resultados por execução do enumerador. Dependência de pesquisa NumPy 2.3.5, não exposta em API.

Reprodução:
```bash
python -m pip install -r experiments/requirements-exact.txt
PYTHONPATH=backend python experiments/validate_exact_coverage.py > docs/EXACT-COVERAGE-LOTOFACIL.json
```

## Registro prospectivo local
O endpoint mais recente da Caixa retornou concurso 3846; consulta direta ao concurso 3847 retornou resultado de 06/12/2026 e indicou próximo 3848. Foi preparado um manifesto local para concursos 3848–3897 (50 concursos), com hashes dos seis conjuntos, janela, protocolo e hash da resposta oficial consultada. Ver PROSPECTIVE-LOCAL-3848-3897.json. Não foram efetuadas apostas, nem publicado o compromisso em serviço externo. A hora local informada e o hash por si sós não provam anterioridade; a independência temporal precisa de testemunho externo verificável antes dos concursos. Se essa prova não for obtida a tempo, iniciar uma nova janela futura, nunca retrodatando.

O avaliador exige a janela completa, verifica a integridade do manifesto e dos grupos gerados, valida identificação e estrutura dos resultados e registra hashes de cada arquivo. Não autentica arquivos JSON locais perante a Caixa. CLI:
```bash
PYTHONPATH=backend python experiments/prospective_cli.py prepare ultimo.json > compromisso.json
PYTHONPATH=backend python experiments/prospective_cli.py score compromisso.json diretorio_de_respostas/
```
Para pontuação, diretório contém um JSON original por concurso, nomeado pelo número, obtido oficialmente e preservado. Registro local ainda não é lançamento de estudo confirmatório, nem monitoramento ativo. Resultados futuros ainda indisponíveis.

## Validação
85 testes isolados passaram (cinco novos). Compilação analítica passou. Enumeração completa reproduzível, hashes iguais ao piloto. Não foram feitas alterações no gerador de clientes ou no banco. Frontend, CI, PostgreSQL e integração completa continuam pendentes. A base histórica anterior permanece parcialmente conferida.
