# Ektheto Vision — protocolo inicial de dados

> Este documento define como preparar um conjunto de dados para avaliar um
> futuro classificador de imagens. Não afirma que já existe um modelo visual.

## Primeiro objetivo

Avaliar separadamente duas perguntas:

1. A imagem foi criada por uma câmara e não tem uma edição generativa conhecida?
2. A imagem foi criada ou alterada com geração por IA?

Uma pontuação não decide se uma alegação retratada na imagem é verdadeira.

## Rótulos

Cada ficheiro recebe exatamente um rótulo principal:

- `camera_original`: origem fotográfica conhecida, sem edição generativa
  conhecida. Retoque comum, redimensionamento ou compressão devem ser anotados
  como transformações, não escondidos.
- `ai_generated`: a imagem inteira ou a maior parte da cena foi sintetizada.
- `ai_edited`: uma imagem fotográfica foi alterada ou expandida com geração por
  IA.
- `uncertain`: origem ou transformação não pode ser confirmada. Este rótulo não
  entra no treino supervisionado; pode ser usado numa avaliação de cobertura.

Não juntar `ai_generated` e `ai_edited` no conjunto de rótulos original. Uma
versão futura pode comparar os dois se houver volume e desempenho suficientes.

## Registo de cada exemplo

Registar metadados da anotação num manifesto JSONL que segue o
[esquema de registo](ektheto-vision-record.schema.json), sem inserir a imagem no Git:

- ID aleatório e SHA-256 do ficheiro exato;
- rótulo principal e confiança do anotador;
- proveniência conhecida, fonte e autorização de uso para investigação;
- ferramenta/transformação conhecida (por exemplo, `Meta AI`, exportação ou
  compressão WhatsApp);
- `source_group_id` partilhado pela fotografia de origem e por todas as suas
  versões derivadas;
- anotadores, data e evidência que fundamenta o rótulo.

Nunca registar credenciais, coordenadas GPS ou dados pessoais que não sejam
necessários para a avaliação.

## Regras de separação e avaliação

- Separar treino, validação e teste pelo `source_group_id`, nunca por ficheiro.
  Assim, uma versão editada da mesma foto não pode aparecer no treino e no teste.
- Reservar um conjunto de teste intocado, com imagens de ferramentas, câmaras,
  plataformas e fontes diferentes das usadas no treino.
- Reportar matriz de confusão, falsos positivos em `camera_original`, falsos
  negativos em `ai_generated` e `ai_edited`, desempenho por origem e resultados
  inconclusivos.
- Não apresentar uma percentagem como probabilidade de autenticidade sem
  calibração demonstrada numa amostra representativa.
- Não promover o modelo até que um revisor aprove os resultados da avaliação
  independente.

## Privacidade e armazenamento

- As imagens de treino ficam num armazenamento de investigação privado, fora
  do Git e com autorização documentada.
- O manifesto pode guardar o hash e o caminho relativo ao armazenamento privado;
  não guardar cópias em `tests/`, `frontend/` ou documentação.
- Não enviar exemplos a Sightengine, Gemini ou outro fornecedor sem autorização
  específica para essa transmissão.

## Primeiro piloto

As duas imagens partilhadas pelo utilizador podem iniciar o fluxo de anotação
com os rótulos que ele declarou: a imagem de costas como `ai_generated` e a
imagem de frente como `camera_original`. São apenas dois exemplos e não
constituem um par de edição confirmado nem um conjunto suficiente para treino.
Antes de as copiar para armazenamento de treino, obter autorização para essa
retenção e registar a origem/transformação conhecida.

## Critério para iniciar o treino

Primeiro fechar o protocolo, reunir exemplos autorizados e verificar os rótulos.
Só depois comparar um modelo visual de referência com uma solução própria. O
objetivo inicial é medir o desempenho; não anunciar que o modelo deteta todas as
imagens geradas por IA.

## Ferramenta de registo

Criar um grupo partilhado por uma imagem e os seus derivados:

```powershell
python scripts/vision_dataset.py new-group
```

Registar um exemplo autorizado. O comando lê e valida a imagem, calcula o hash
e escreve apenas um registo em `data/vision-dataset/manifest.jsonl`; não copia
nem envia o ficheiro. Usar o mesmo `--group-id` apenas quando os exemplos têm
uma relação de origem/derivação conhecida:

```powershell
python scripts/vision_dataset.py register .\imagem.jpg `
  --label ai_edited `
  --source-type user_submitted `
  --reviewer-id reviewer-01 `
  --group-id src_COLE_O_ID_AQUI `
  --transformation ai_edit=Meta-AI `
  --transformation messaging_export=WhatsApp `
  --consent-reference consent-reference-01 `
  --authorized-for-training
```

Validar o manifesto antes de qualquer treino:

```powershell
python scripts/vision_dataset.py validate
```

O comando exige `--authorized-for-training`. Para imagens submetidas pelo
utilizador, também exige uma referência de autorização que não contenha dados
pessoais. Não registar as duas imagens de demonstração até haver autorização
explícita para as conservar como dados de treino.
