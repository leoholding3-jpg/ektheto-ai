# Plano de estrutura EKTHETO

## Etapa 1 — Dados e API (fundação existente)

- PostgreSQL é a opção de produção; SQLite serve para desenvolvimento.
- SQLAlchemy organiza investigações, evidências, revisões, versões de modelo e clientes API.
- Os campos de texto de investigações, evidências e revisões usam cifragem Fernet na aplicação.
- Rotas de parceiros em `/api/v1` exigem chave e scopes; conteúdos de investigação são isolados por integração.
- A chave de dados e a chave de API são segredos separados. Faça backup da base antes de cifrar registos legados.

## Etapa 2 — Centro visual e inteligência de notícias (implementado nesta etapa)

- **Not?cias:** o feed agrega RSS p?blico da Euronews, BBC News, ONU News em portugu?s, Africanews, Le Monde ?frica, NPR e Google News. N?o precisa de chaves API; cada fonte conserva a liga??o original e falhas isoladas n?o bloqueiam a pesquisa.
- **Alertas:** temas guardados e consultas recentes existem apenas na sessão do navegador. Não há push, conta nem monitorização em segundo plano.
- **Vídeos:** a pessoa pode organizar links públicos na sessão. Isto não descarrega, analisa ou verifica o vídeo.
- **EKTHETO Intelligence:** por ação explícita, Gemini sintetiza títulos/fontes/datas e mostra sinais e perguntas ainda por verificar. A síntese não é fact-check, não lê os artigos completos e não altera nem treina os pesos do modelo.
- **EKTHETO Pro:** ecrã de apresentação com subscrição profissional, API por uso e licenças institucionais. É uma proposta; pagamentos, preços e limites ainda não estão ligados.
- **Tutorial:** depois do onboarding, o primeiro uso mostra um guia com foco luminoso, cartão 3D e opção para ignorar.
- O centro informa quando um fornecedor não está configurado ou falha. A EKTHETO não inventa resultados para preencher a interface.

## Etapa 3 — Ingestão agendada, persistência e escala (por fazer)

O feed atual consulta quando o utilizador abre a área; não executa um robô diário. Para um briefing diário às 06:00 de Luanda (05:00 UTC), adicionar um scheduler gerido e um worker separado que escreva um snapshot curto na base. Antes de guardar alertas no servidor, implementar autenticação, tabelas com `tenant_id` e proprietário, consentimento, retenção e eliminação. Depois podem ser adicionados deduplicação de eventos e entrega push com opt-in. A API deve limitar cada utilizador e organização.

### Migração progressiva para Django (fundamento criado)

- Django 6.1.3 é o ponto de entrada ASGI, oferece `/admin/` e as rotas `/api/intelligence/v1/`; as rotas FastAPI existentes continuam encaminhadas durante a migração dos módulos.
- Os modelos Django organizam fontes, factos de mercado, briefings e ligações entre factos e briefings. Título, resumo, URL e justificação usam a chave `DATA_ENCRYPTION_KEY`; a URL também tem hash para deduplicar sem pesquisa textual.
- A deduplicação inicial é exata; não há Qdrant configurado nem se afirma que existe RAG ativo. O campo `embedding_ref` permite ligar um índice sem guardar vetor na tabela relacional.
- Factos têm expiração padrão de 60 dias e resumos limitados a 150 palavras. Agendar `python manage.py purge_expired_intelligence` diariamente no serviço de cloud.
- `python manage.py build_daily_brief` está deliberadamente bloqueado: falta estabelecer acesso autorizado ao conteúdo completo e configurar a ingestão/credenciais. A análise de títulos da app não comprova factos nem deve ser promovida a briefing validado.
- Configurar `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DATABASE_URL`, `API_KEY_SALT` e `DATA_ENCRYPTION_KEY` no alojamento. No Render atual não existe base PostgreSQL configurada; `DATABASE_URL` precisa apontar para uma instância persistente.
- O texto de análise deve publicar factos, fontes, critérios aplicados, grau de confiança e limitações. Cadeia de pensamento privada do modelo não é guardada nem exposta.

O modelo recomendado é PostgreSQL como registo transacional; Redis apenas para cache/fila quando necessário; Qdrant como índice semântico opcional quando volume real justifique RAG. Manter conteúdo bruto efémero, guardar URL, fornecedor, datas, hash, resumo fundamentado e referências, com TTL de 60–90 dias. Um vetor database usa armazenamento persistente na nuvem: “sem disco local” não quer dizer “sem armazenamento ou custo”. O nível gratuito do Qdrant Cloud é só para protótipo e tem recursos/SLA limitados; dimensionar e calcular antes de migrar.

## Etapa 4 — Vídeo e confiança das fontes (por fazer)

Definir limites de upload e retenção antes de aceitar vídeo; preservar hash e cadeia de custódia; extrair frames localmente; avaliar C2PA e proveniência; comparar cópias publicadas em fontes independentes. Uma imagem-chave isolada não verifica um vídeo completo.

## Endpoints existentes relevantes

- `POST /api/news/search` e parceiro `POST /api/v1/news/search` (`news:read`)
- `POST /api/investigation/sources` e parceiro `POST /api/v1/investigation/sources` (`sources:read`)
- API de investigações, evidências, revisões e modelos em `/api/v1`; ver [guia de integração](api-integracao.md).

## Critérios antes de lançar em produção

Configurar PostgreSQL persistente e migrações, chave Fernet e chave de API em gestor de segredos, autenticação e isolamento, backups testados, limites por parceiro, política de retenção, registos de auditoria sem conteúdo sensível, observabilidade, revisão de segurança e avaliação dos fornecedores externos.

## Receita e adoção

Testar três ofertas antes de fixar preços: subscrição de equipa (alertas e relatórios), API por volume (com quotas/custo visível) e licença institucional. Não vender destaque, ranking ou vereditos; cobrar por monitorização, integrações, histórico de evidências e exportação. Medir custo por consulta, retenção, conversão de piloto e precisão antes de prometer margem, SLA ou cobertura.

## Pesquisa técnica consultada (30 nov. 2026)

- Os feeds RSS p?blicos substituem o GDELT e as APIs que exigiam chaves nesta etapa; fontes e links originais ficam vis?veis. A disponibilidade ? monitorizada separadamente para cada feed.
- [Qdrant Cloud](https://qdrant.tech/documentation/cloud/) lista o nível gratuito para protótipos: nó único, 1 GB RAM/4 GB de disco, sem SLA. [Dimensionamento e início](https://qdrant.tech/documentation/cloud/getting-started/) descrevem limites de inatividade e mostram que embeddings também consomem armazenamento e memória.
- [n8n Cloud](https://n8n.io/pricing/) pode executar tarefas agendadas, mas tem limites de execuções, retenção e concorrência por plano. Para esta etapa, automação fixa é preferível a um agente autónomo com acesso irrestrito.
- [Jina Reader](https://jina.ai/reader/) pode extrair texto de URLs no servidor; é uma integração futura, sujeita a direitos, termos dos sites, quotas e tratamento dos dados.

Fontes avaliadas não substituem análise jurídica, acordos de dados, cálculo dos custos reais nem um teste de carga com tráfego EKTHETO.
