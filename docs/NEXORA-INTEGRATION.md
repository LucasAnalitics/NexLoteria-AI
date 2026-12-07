# Etapa 17 — Integração do dashboard com o estado da ingestão

O cliente autenticado consulta GET /api/v1/analytics/data-status/{modality}.
A resposta contém contagem e maior concurso efetivamente armazenados, lacunas
até esse concurso, última tentativa e último sucesso do worker, e último
concurso observado na fonte. Nenhuma dessas informações garante atualidade.
O frontend consulta o histórico e o estado local a cada 60 s após concluir a
consulta anterior, com timeout de 15 s, cancelamento ao trocar de modalidade
ou sair da tela e estados explícitos de falha. A frequência não altera o ciclo
de consulta ao provedor (30 minutos por padrão). Nenhuma chamada da interface
ao provedor externo.

A migração 84e89cebb702 cria lottery_sync_status; aplicar antes de ativar
o worker. Conceder ao usuário dedicado SELECT/INSERT/UPDATE nessa tabela,
além de SELECT/INSERT em lottery_draw. O worker preserva o último sucesso
quando uma tentativa falha e impede regressão temporal. Estados e metadados
são sanitizados; Redis continua privado. A pausa global por 401/403/429 é
gravada antes de outras operações de status. O painel descreve a última
observação por modalidade, não a saúde global em tempo real; um estado antigo
pode permanecer após a interrupção do worker ou falha de persistência.

## Validação
- 102 testes offline de análise: aprovados (Python 3.12).
- Dependências backend e frontend instaladas com os lockfiles congelados.
- Build TypeScript/Vite: aprovado.
- Migrações completas e quatro testes de API autenticada com PostgreSQL
  descartável 19.0 (distribuição beta; produção projetada para PostgreSQL 18):
  aprovados. Os dados de estado inseridos nos testes são fixtures de teste,
  não resultados oficiais nem evidência de desempenho.
- Teste Playwright de login e troca de modalidade incluído; execução depende
  de navegador funcional. O primeiro teste local foi bloqueado porque o
  executável real do Chromium não existia; o download oficial retornou HTTP 403. O teste de navegação continua pendente.
- CI offline corrige instalação do NumPy fixado para os testes de pesquisa.

## Próximos critérios de aceitação
Executar Playwright e Compose completos (PostgreSQL 18 e Redis/Celery),
validar ciclo de coleta com fonte controlada e permissões mínimas, depois
rodar em staging com dados históricos verificados e configurar monitoramento
de atraso/erros. Não ativar coleta automática ou realizar apostas nesta etapa.
Os métodos experimentais e o compromisso prospectivo anterior não foram
alterados. Não garantir prêmio nem liberar estratégia como superior.
