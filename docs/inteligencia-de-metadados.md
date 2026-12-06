# Inteligência de Metadados da Ektheto

## Objetivo

Construir uma ficha de proveniência que apresente factos observáveis sobre um
ficheiro e deixe explícito o alcance de cada verificação. Metadados não são um
veredito de autenticidade nem um detetor de imagens geradas por IA.

## Princípios

- Calcular a impressão digital do ficheiro recebido antes de qualquer conversão.
- Não guardar o ficheiro após a leitura nem enviar a imagem a fornecedores
  externos na ação de inspeção de metadados.
- Nunca apresentar a ausência de metadados como sinal de falsidade ou prova de
  autenticidade.
- Separar EXIF, XMP, IPTC, credenciais C2PA e estimativas visuais.
- Distinguir estados `encontrado`, `não detetado`, `não interpretado` e
  `não verificado`.

## Fases

### Fase 1 — Ficha de proveniência v1

- SHA-256, formato, tamanho e dimensões.
- Campos EXIF selecionados sem revelar coordenadas GPS.
- Campos XMP selecionados.
- Indicação de presença IPTC sem fingir que os campos já foram validados.
- Endpoint do servidor Ektheto, independente da análise Sightengine/Gemini, e painel na página
  de análise.

### Fase 2 — Credenciais C2PA

- Integrar o SDK oficial C2PA para ler manifestos e validar integridade e cadeia
  de confiança.
- Mostrar separadamente manifesto ausente, manifesto inválido, assinatura
  válida e emissor confiável/desconhecido.
- Guardar a versão do validador e do conjunto de certificados usado na
  verificação.

### Fase 3 — Consistência e comparação

- Comparar datas, software e dimensões apenas quando existirem fontes
  independentes suficientes.
- Comparar ficheiros com hashes e, opcionalmente, impressões perceptuais para
  localizar cópias redimensionadas/recomprimidas.
- Explicar a evidência por trás de cada alerta; não converter uma anomalia
  isolada em acusação de manipulação.

### Fase 4 — Avaliação

- Criar exemplos autorizados de originais, recompressões e edições por IA.
- Registar origem, transformações conhecidas, rótulos humanos e incerteza.
- Medir falsos positivos e falsos negativos antes de promover classificadores.

## Estado desta implementação

A Fase 1 está em implementação. A leitura XMP depende dos blocos expostos pelo
descodificador da imagem; IPTC é apenas indicado quando o contentor o expõe.
C2PA permanece `não verificado` até a integração criptográfica da Fase 2.
