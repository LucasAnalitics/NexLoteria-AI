# Etapa 15 — Coletor de validação prospectiva

A rotina de coleta usa o manifesto local da etapa 13, inalterado, janela 3848–3897, seis métodos congelados, sem apostas e sem alteração do gerador. Os perfis híbridos da etapa 14 não integram esta janela. Para validar novos métodos será necessário outro protocolo registrado antes dos sorteios.

## Coleta e integridade
- Adaptador HTTPS Caixa retorna bytes JSON originais, valida identidade, data, dezenas, tipo de jogo, tamanho e formato. Não segue redirecionamentos; usa timeout e tentativas limitadas para erros transitórios.
- Consulta última publicação e coleta no máximo cinco concursos já publicados por ciclo, com intervalo de um segundo entre requisições de concursos. Nunca consulta o futuro nem excede a janela.
- Se publicação mais recente for anterior ao registro, interrompe o ciclo e sinaliza atraso; não assume que o concurso não ocorreu.
- Arquivos locais separados por hash do compromisso. Cada envelope registra bytes originais em base64, SHA-256, origem e hora local. Validação da identidade e do hash antes de reutilizar. Bloqueio exclusivo Linux e escrita atômica. Não sobrescreve concursos já existentes em operações normais. Arquivos locais e hashes não são prova independente de autenticidade.
- Erros de acesso 401, 403, 429 persistem pausa em provider-pause.json e exigem revisão do operador. Não apagar marcador sem revisão da autorização e limites do provedor. Não executar junto a outros coletores sem coordenação de requisições.
- Durante a janela, apresenta somente progresso (coletados, restantes, status). Não libera acertos parciais para evitar ajuste ao experimento. Após os 50 resultados válidos, grava final-report.json com contagens por faixa, sem recomendação de aposta, sem previsão ou retorno financeiro.

## Execução
Na raiz, um ciclo:
```bash
PYTHONPATH=backend python experiments/prospective_monitor.py docs/PROSPECTIVE-LOCAL-3848-3897.json --directory ./validation-data
```
Para operação contínua explicitamente ativada pelo operador, acrescente `--watch --interval 1800`. Intervalo permitido 300–86400 segundos; consultar limites de uso do provedor antes de ativar. O processo encerra ao completar, encontrar pausa, resposta inválida ou publicação atrasada. Rede indisponível e erros transitórios aguardam o próximo intervalo. O diretório deve ser privado, persistente e com backup; não versionar os arquivos operacionais. Nenhum processo recorrente foi ativado neste ambiente.

## Verificação real
Em 06/12/2026, consulta ao endpoint oficial retornou concurso 3846, inferior ao 3847 anteriormente consultado diretamente. O módulo detectou a defasagem e encerrou sem coletar nenhum resultado da janela futura. Resultado real da consulta registrado em PROSPECTIVE-LIVE-CHECK.json. Não significa que o concurso 3848 não tenha ocorrido; apenas que não havia publicação elegível retornada pelo endpoint no teste. Não houve resultado fictício ou aposta real.

## Limites
Manifesto local não tem testemunho externo independente de anterioridade. O teste permanece observacional, não confirmatório. Não prometer desempenho futuro. Ainda é necessário configurar ambiente persistente e verificar dados e registros temporais por fonte independente. A integração completa SaaS (Python alvo 3.14, frontend, PostgreSQL, CI) não foi executada. 97 testes isolados passaram, incluindo sete novos testes do coletor; compilação analítica passou. O teste de rede não atestou a coleta de concursos futuros, pois o endpoint retornou atraso. Nenhum serviço pago usado.
