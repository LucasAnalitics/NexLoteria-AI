# NexLoteria AI — Etapa 21: beta na nuvem
Preparação para implantação, não implantação concluída. A etapa 20 original permanece preservada.

## Arquitetura
Render (serviço Docker gratuito, 1 worker; frontend compilado servido pela API na mesma origem) + Neon PostgreSQL (plano gratuito). GitHub privado para código. Sem Playwright, Traefik, Adminer, Mailpit ou Redis no servidor de demonstração. Sem construção local.

## Publicação
1. Criar repositório **privado** no GitHub e importar o conteúdo desta pasta, incluindo .github e render.yaml, sem credenciais. Não publicar a etapa 20 original com .env.
2. Criar projeto PostgreSQL gratuito em https://console.neon.tech/ e copiar a URL de conexão direta (não pooled), com TLS (sslmode=require). Usar banco exclusivo de teste.
3. Em https://dashboard.render.com/ criar Blueprint apontando para o repositório privado. Confirmar exclusivamente plano free, sem add-ons.
4. Preencher DATABASE_URL no painel, FIRST_SUPERUSER (email válido do administrador), FIRST_SUPERUSER_PASSWORD (senha forte e única, pelo menos 16 caracteres), FRONTEND_HOST (URL HTTPS atribuída ao serviço, sem barra final). SECRET_KEY é gerada pelo Blueprint. Nunca enviar segredos por chat ou commit.
5. Acompanhar build e logs. O script atualiza migrações e cria usuário inicial se não existir. O health check verifica as tabelas necessárias.
6. Abrir /api/v1/utils/readiness/ e esperar {"status":"ready"}; abrir /login e testar acesso. Verificar cadastro público bloqueado, histórico e funcionalidades beta. Nenhum dado histórico completo foi importado automaticamente.
7. Acessar pelo navegador ou criar atalho no Windows/Android. PWA instalável e APK ainda não implementados.

## Limites
Plano gratuito serve para demonstração; pode suspender por inatividade, ter inicialização lenta e limites de RAM/CPU. Não executar simulações pesadas sem medir recursos. O modo pesquisa e cadastro público começam desativados; sincronização automática não configurada. Não há garantia de capacidade, disponibilidade ou vantagem preditiva. O smoke test remoto e a validação com PostgreSQL real ainda precisam ocorrer. Se RAM insuficiente, parar e revisar antes de contratar.
Workflows antigos preservados em docs/legacy-workflows para impedir publicação acidental; workflow de build remoto manual/PR incluído. Nenhum serviço pago autorizado.
