# Relatório de verificação da EKTHETO

**Data:** 7 de dezembro de 2026
**Escopo:** verificação local do código e da resposta HTTP da app; nenhum ficheiro de dados, imagem, áudio, vídeo ou credencial foi alterado ou enviado a fornecedores.

## Resultado resumido

A aplicação arranca, responde à API e serve o frontend. A suíte automatizada passou, mas a instância está em estado **degradado**: a base de dados não está acessível e a análise local de multimédia não está pronta.

## Verificações executadas

| Verificação | Resultado |
| --- | --- |
| Suíte Python (`pytest tests`) | 98 testes aprovados após retirar os seis testes exclusivos do CLIP; 17 avisos de depreciação de `langsmith` |
| JavaScript (`node --check frontend/app.js`) | Aprovado |
| Verificação offline do service worker | Aprovada |
| Compilação Python (`compileall`) | Aprovada |
| `git diff --check` | Aprovado; apenas avisos de conversão LF/CRLF do Git |
| `GET /` via TestClient | HTTP 200; HTML do frontend servido |
| `GET /api/health` via TestClient | HTTP 200, estado `degraded` |

Os testes de endpoint exercitam validação e respostas simuladas; não equivalem a uma classificação real com pesos de modelo.

## Problemas encontrados

1. **Base de dados indisponível.** A configuração indica uma base de dados configurada, mas o health check devolve `database_status: unavailable`. Investigações, feedback e outras funções que dependem da base de dados podem falhar nesta execução. O health check não expõe a causa da ligação; deve ser verificada a disponibilidade do serviço e a configuração de ligação no ambiente, sem colocar credenciais neste relatório.
2. **Runtime local ONNX ausente.** `onnxruntime` não está instalado no Python que executou a app. Por isso, o health check indica detetores locais de imagem e áudio como `missing_dependency`; `local_media_ready` é falso.
3. **Pesos locais não preparados.** Os modelos ONNX não estão em cache. O modelo de áudio está adicionalmente fechado por segurança: `AUDIO_MODEL_SHA256` contém checksums vazios e o código recusa descarregá-lo sem um checksum verificável. Não é seguro ativar esse download até os hashes serem obtidos e verificados por uma fonte confiável.
4. **Dados para um futuro treino.** Contagens observadas, sem editar as pastas: treino `real=200, fake=200`; validação `real=40, fake=40`; teste `real=40, fake=0`. A pasta de teste não permite AUC binária. Esta limitação não bloqueia a verificação de imagem que a app já tinha.
5. **Dependência de análise alternativa.** O health check reporta credenciais Sightengine configuradas, mas esta verificação não enviou media nem validou uma análise externa. A presença da configuração não confirma que a chave esteja válida ou que o fornecedor responda.

## Privacidade e dados

As verificações desta sessão usaram o TestClient local e imagens sintéticas criadas pelos testes. Nenhum conteúdo real do utilizador foi enviado a Google, OpenAI, Sightengine ou outro fornecedor. As pastas `data`, `data_final`, `data_padrao` e `data_v2` foram deixadas intactas.

## Próximas ações para o novo projeto

- Restabelecer a base de dados local e repetir o health check.
- Instalar `onnxruntime` no ambiente da app e preparar modelos com checksums verificados.
- Completar `data/test/fake`, rever a proveniência/licença do conjunto e só então executar treino e avaliação.
- Fornecer um ficheiro TFLite de deteção facial obtido de fonte aprovada, se o recorte facial for desejado.
- Testar o fluxo de upload no navegador e confirmar o consentimento/fornecedor efetivamente escolhido em cada análise.

## Atualização posterior nesta sessão

Por decisão do utilizador, o classificador CLIP experimental, o seu endpoint separado e as dependências/ficheiros de treino associados foram retirados. A rota original de verificação de imagem foi preservada. As secções de áudio e vídeo na interface mostram agora “Atualmente indisponível, abrirá brevemente.” e deixam de oferecer upload no frontend; as rotas de API existentes foram mantidas para não quebrar integrações. A cache PWA passou de `ektheto-v47` para `ektheto-v48` para propagar esta interface a instalações existentes. Após estas alterações, os 98 testes restantes passaram.

Este documento regista o estado observado e a atualização indicada; não altera configurações, pesos, bases de dados ou conteúdo das pastas de dados.
