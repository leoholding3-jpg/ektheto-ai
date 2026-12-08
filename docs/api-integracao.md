# API de parceiros EKTHETO

Base URL: `https://ektheto-api.onrender.com`. A API pública para integrações usa o prefixo `/api/v1`. A interface EKTHETO continua usando as rotas `/api` existentes.

## Criar uma chave

Uma pessoa administradora cria uma credencial no ambiente da API, com acesso apenas às funções que o parceiro precisa. Execute na raiz do repositório, com `DATABASE_URL` apontando para a base correta:

```powershell
python scripts/create_api_key.py "Nome da startup" --scopes "analysis:write,metadata:read"
```

A chave aparece uma única vez. Guarde-a no gestor de segredos do parceiro. Não a coloque em aplicações de navegador, código público, tickets ou repositórios. Para revogar uma chave, defina `active=false` no registo correspondente `api_clients` na base de dados.

As chaves têm o formato `ekt_...`; a EKTHETO guarda apenas um hash com sal. Os parceiros enviam a credencial no cabeçalho `X-API-Key` (ou `Authorization: Bearer ...`). Os endpoints de `/api/v1` exigem chave em qualquer ambiente.

O backend Django serve também `/admin/` e as rotas de inteligência `/api/intelligence/v1/`; as rotas FastAPI existentes são mantidas durante a migração. Antes de abrir o admin, crie um utilizador Django com `python manage.py createsuperuser`.

## Permissões

| Scope | Acesso |
| --- | --- |
| `analysis:write` | Analise de imagem e video, e analise de imagem por ligacao HTTPS direta |
| `metadata:read` | Inspeção de metadados e proveniência de imagem |
| `audio:write` | Detecao de voz sintetica; transcricao OpenAI opcional com consentimento separado |
| `investigations:read` | Consultar apenas investigações da própria integração |
| `investigations:write` | Criar investigações e adicionar evidências próprias |
| `reviews:write` | Enviar avaliações para evidências da própria integração |
| `reviews:verify` | Verificar uma avaliação e permitir a sua inclusão em treino (reservado a operadores confiáveis) |
| `models:read` | Consultar versões de modelo publicadas |
| `models:approve` | Aprovar uma versão candidata (reservado a operadores confiáveis) |
| `sources:read` | Pesquisar fontes de imagem e notícias relacionadas |
| `news:read` | Pesquisar notícias e consultar ferramentas de pesquisa |
| `market:read` | Consultar briefings diários e factos de mercado guardados |
| `market:write` | Operações de escrita da API de inteligência |

## Endpoints

| Método | Caminho | Scope | Pedido |
| --- | --- | --- | --- |
| `POST` | `/api/v1/analyze` | `analysis:write` | multipart: `file`, opcional `use_gemini`, `language` |
| `POST` | `/api/v1/metadata/inspect` | `metadata:read` | multipart: `file` |
| `POST` | `/api/v1/analyze-audio` | `audio:write` | multipart: `file`, `consent=true`, opcional `include_transcription=true`, `language` |
| `POST` | `/api/v1/analyze-video` | `analysis:write` | multipart: `file`, `consent=true`; MP4, MOV ou WEBM curtos, ate 25 MB |
| `POST` | `/api/v1/analyze-image-url` | `analysis:write` | multipart: `url` HTTPS de imagem direta, `consent=true` |
| `POST` | `/api/v1/news/search` | `news:read` | JSON `{ "tema": "...", "pais": "ao", "limite": 5 }` |
| `POST` | `/api/v1/news/insights` | `news:read` | JSON com `tema` e até 15 títulos/fontes; síntese Gemini opcional |
| `GET` | `/api/v1/news/tools` | `news:read` | — |
| `GET` | `/api/intelligence/v1/briefs/latest` | `market:read` | — |
| `GET` | `/api/intelligence/v1/facts` | `market:read` | Factos dos últimos 30 dias, até 200 |
| `POST` | `/api/intelligence/v1/briefs/generate` | `market:write` | Indisponível até configurar ingestão fundamentada |
| `POST` | `/api/v1/investigation/sources` | `sources:read` | JSON `{ "query": "...", "pais": "ao", "limite": 3 }` |
| `POST` | `/api/v1/investigations` | `investigations:write` | JSON com `title` e campos opcionais |
| `GET` | `/api/v1/investigations` | `investigations:read` | `limit` opcional |
| `GET` | `/api/v1/investigations/{id}` | `investigations:read` | — |
| `POST` | `/api/v1/investigations/{id}/evidence` | `investigations:write` | JSON com `kind`, `value` e campos opcionais |
| `POST` | `/api/v1/evidence/{id}/reviews` | `reviews:write` | JSON com `verdict`, `rationale`, `reviewer` |
| `POST` | `/api/v1/reviews/{id}/verify` | `reviews:verify` | Sem corpo; regista a integração autenticada como verificadora |
| `GET` | `/api/v1/models` | `models:read` | — |
| `POST` | `/api/v1/models/{id}/approve` | `models:approve` | JSON com `approved_by`, `evaluation_dataset_id`, `evaluation_examples`, `false_positive_rate` e `false_negative_rate` |

## Exemplos

Análise de uma imagem:

```bash
curl -X POST "https://ektheto-api.onrender.com/api/v1/analyze" \
  -H "X-API-Key: $EKTHETO_API_KEY" \
  -F "file=@imagem.jpg" \
  -F "use_gemini=false" \
  -F "language=pt"
```

Criar uma investigação:

```bash
curl -X POST "https://ektheto-api.onrender.com/api/v1/investigations" \
  -H "X-API-Key: $EKTHETO_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"title":"Verificação de imagem","summary":"Caso recebido pela redação","jurisdiction":"AO"}'
```

O schema interativo fica em `/api/docs` e o OpenAPI JSON em `/api/openapi.json`.

## Limites e tratamento

Uploads de imagem: ate 100 MB e 50 megapixels; video: MP4/MOV/WEBM ate 25 MB e 60 segundos; audio: ate 14 MB. `LOCAL_MEDIA_MODE=local` ou `auto` executa detetores experimentais no servidor EKTHETO e devolve indisponibilidade se faltarem runtime ou pesos verificados; nao ha fallback silencioso. Os pesos visuais/de voz atualmente sao de terceiros, nao treinados pela EKTHETO. Sightengine requer `LOCAL_MEDIA_MODE=sightengine`, credenciais e suporte do plano. A transcricao OpenAI so recebe audio quando `include_transcription=true`. Respostas sao estimativas, nao certificam autenticidade.

Erros comuns: `401 api_key_required` ou `invalid_api_key`, `403 insufficient_scope`, `413` ficheiro demasiado grande, `415 audio_format`, `429` limite do fornecedor e `503` fornecedor não configurado. Envie `X-Request-ID` para correlacionar suporte; a EKTHETO também retorna um identificador nas respostas de validação.

## Estado de produção

Antes de oferecer credenciais a parceiros, configure URL estável, base de dados persistente, `API_KEY_SALT` aleatório e permanente, backups, limites por parceiro, monitorização, política de retenção e faturação/quotas dos fornecedores externos. O deploy atual usa o plano gratuito do Render e ainda não implementa rate limiting nem quotas de parceiro. Não anuncie SLA ou disponibilidade comercial até essas medidas estarem operacionais.

Dados de investigações, evidências e revisões são cifrados na base de dados com Fernet. Configure `DATA_ENCRYPTION_KEY` antes de usar esses endpoints. Gere a chave com `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` e guarde-a num gestor de segredos independente da base de dados. Sem essa chave, os endpoints de investigação respondem `503 encrypted_storage_not_configured`. Faça backup e migre dados antigos com `python scripts/encrypt_existing_data.py` (pré-visualização) e depois `--apply`. Perder a chave torna os dados cifrados irrecuperáveis. O ciframento da base de dados não altera o tratamento de imagens/áudios enviados aos fornecedores externos.

Uma avaliação enviada com `reviews:write` nunca fica verificada por declaração do cliente. Uma chave independente com `reviews:verify` é necessária para que um operador confiável a aprove e permita a sua inclusão em treino; a mesma integração que submeteu a avaliação não pode verificá-la.
