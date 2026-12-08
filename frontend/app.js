const IS_LOCAL_HOST = ["localhost", "127.0.0.1"].includes(window.location.hostname);
const API_BASE_URL = typeof window.EKTHETO_API_BASE_URL === "string"
  ? window.EKTHETO_API_BASE_URL.trim().replace(/\/+$/, "")
  : "";
const apiUrl = (path) => `${API_BASE_URL}${path}`;

const cover = document.querySelector("#cover");
const onboarding = document.querySelector("#onboarding");
const appShell = document.querySelector("#app-shell");
const pageContent = document.querySelector("#page-content");
const menu = document.querySelector("#menu");
const menuButton = document.querySelector("#menu-button");

const slides = [
  {
    image: "/assets/zip-slide-investigate.jpg",
    title: "Começa por verificar deepfakes",
    copy: "Analisa imagens para procurar sinais de conteúdo gerado por IA. A verificação de áudio e vídeo abrirá brevemente.",
  },
  {
    image: "/assets/zip-slide-verify.jpg",
    title: "Verifica sites e contexto",
    copy: "Analisa sinais no endereco de um site e consulta noticias relacionadas. A leitura do endereco nao garante que o site seja seguro.",
  },
  {
    image: "/assets/zip-slide-session.jpg",
    title: "O teu hist\u00f3rico, s\u00f3 nesta sess\u00e3o",
    copy: "As tuas verifica\u00e7\u00f5es ficam organizadas apenas nesta sess\u00e3o. Sem login, sem conta e sem guardar fora.",
  },
];

const toolIcons = {
  analisar: '<svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="20" cy="20" r="13"/><path d="m30 30 12 12M25 14a8 8 0 0 1 5 7"/></svg>',
  historico: '<svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="24" cy="24" r="18"/><path d="M24 13v12l8 5"/></svg>',
  radar: '<svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="24" cy="24" r="14"/><circle cx="24" cy="24" r="6"/><path d="M24 5v6m0 26v6M5 24h6m26 0h6M10 10l5 5m18 18 5 5m0-28-5 5m-18 18-5 5"/></svg>',
  noticias: '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M9 8h24a3 3 0 0 1 3 3v27H12a3 3 0 0 1-3-3z"/><path d="M15 16h15M15 22h15M15 28h9m12 10h3a3 3 0 0 0 3-3V14"/></svg>',
  negocio: '<svg viewBox="0 0 48 48" aria-hidden="true"><rect x="6" y="12" width="36" height="27" rx="4"/><path d="M6 20h36M14 12V8h20v4m-18 15h8"/><circle cx="34" cy="30" r="3"/></svg>',
  ajuda: '<svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="24" cy="24" r="18"/><path d="M19 18a5 5 0 1 1 8 4c-3 2-3 3-3 6m0 6h.1"/></svg>',
  sobre: '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M24 43a19 19 0 1 0-9-2L7 44l3-9"/><path d="M24 21v12m0-19h.1"/></svg>',
  tutorial: '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M8 9h22a6 6 0 0 1 6 6v25H14a6 6 0 0 1-6-6z"/><path d="M14 16h15M14 22h15M14 28h11m11 12V15a6 6 0 0 1 6-6"/></svg>',
  definicoes: '<svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="24" cy="24" r="7"/><path d="m20 4-1 5-4 2-4-2-5 6 3 4v5l-4 3 3 7 5-1 4 3 1 5h8l1-5 4-3 5 1 3-7-4-3v-5l3-4-5-6-4 2-4-2-1-5z"/></svg>',
};

const tools = [
  ["analisar", "Detetar Deepfake"],
  ["noticias", "Not\u00edcias"],
  ["historico", "Histórico"],
  ["radar", "Mapa"],
  ["negocio", "EKTHETO Pro"],
  ["ajuda", "Ajuda"],
  ["sobre", "Sobre"],
  ["tutorial", "Tutorial"],
  ["definicoes", "Definições"],
];

const translations = {
  English: {
    Continuar: "Continue",
    Seguinte: "Next",
    Começar: "Start",
    "Verifica qualquer imagem": "Check any image",
    "Guarda a foto suspeita que recebeste e faz upload aqui. A Ektheto mostra-te se tem sinais de IA.": "Upload the suspicious photo you received. Ektheto shows signs that may indicate AI.",
    "Investiga cada detalhe": "Investigate every detail",
    "A estimativa ajuda a identificar sinais possíveis. Consulta os metadados e fontes relacionadas, mas não trates o resultado como prova.": "The estimate may help identify possible signals. Check metadata and related sources, but do not treat the result as proof.",
    "O teu histórico, só na tua sessão": "Your history, only in this session",
    "As tuas verificações ficam organizadas e só nesta sessão. Sem login, sem conta, sem guardar fora.": "Your checks stay organized in this session only. No login, no account, nothing stored outside it.",
    "Investigar com cuidado. Verificar com fontes.": "Investigate carefully. Verify with sources.",
    "Analisar imagem": "Analyze image",    "Escolhe uma imagem para verificar se tem sinais de IA.": "Choose an image to check for AI signals.",
    "Analisa imagem, video, audio ou uma ligacao direta. O modo local procura sinais de geração por IA e voz sintetica; não confirma manipulação facial.": "Analyze an image, video, audio, or direct link. Local mode looks for AI image-generation and synthetic-voice signals; it does not confirm facial manipulation.",
    "O detetor local está desativado porque ainda não tem hashes verificados para os pesos de áudio.": "The local detector is disabled because verified checksums for the audio weights are not configured.",
    "O servidor não consegue ler os ficheiros do detetor local.": "The server cannot read the local detector files.",
    "Analisa imagens, vídeos e áudio. O modo local procura sinais de geração por IA e voz sintética; não confirma manipulação facial.": "Analyze images, video, and audio. Local mode looks for AI image-generation and synthetic-voice signals; it does not confirm facial manipulation.",
    "Analisa imagens para procurar sinais de conteúdo gerado por IA. A verificação de áudio e vídeo abrirá brevemente.": "Check images for signs of AI-generated content. Audio and video checks are coming soon.",
    "Detetar sinais de IA em imagens e verificar o contexto com fontes. Áudio e vídeo abrirão brevemente.": "Check images for signs of AI and verify context with sources. Audio and video checks are coming soon.",
    "Analisa imagens ou uma ligação direta. A verificação de áudio e vídeo abrirá brevemente. As pontuações são sinais, não provas.": "Check images or a direct link. Audio and video checks are coming soon. Scores are signals, not proof.",
    "Verificação de imagem": "Image check",
    "Escolhe uma imagem ou ligação. As pontuações são sinais, não provas. Áudio e vídeo abrirão brevemente.": "Choose an image or link. Scores are signals, not proof. Audio and video checks are coming soon.",
    "A página inicial da EKTHETO procura sinais de conteúdo gerado por IA em imagens. A verificação de áudio e vídeo abrirá brevemente.": "EKTHETO checks images for signs of AI-generated content. Audio and video checks are coming soon.",
    "Verificador de imagens": "Image checker",
    "1 · Verificador de imagens": "1 · Image checker",
    "Este é o ponto de partida da EKTHETO. A verificação de imagem procura sinais de conteúdo gerado por IA. Áudio e vídeo abrirão brevemente.": "This is EKTHETO's starting point. Image checks look for signs of AI-generated content. Audio and video checks are coming soon.",
    "Deteccao local experimental por amostragem de frames": "Experimental local detection by frame sampling",
    "Analisa alguns frames no servidor EKTHETO para procurar sinais visuais de geração por IA. Não deteta manipulação facial nem analisa áudio.": "Analyzes a few frames on EKTHETO's server for visual signs of AI generation. It does not detect facial manipulation or analyze audio.",
    "O modo local procura sinais experimentais de geração por IA; não deteta manipulação facial. A imagem é enviada ao servidor EKTHETO para esta verificação.": "Local mode looks for experimental signs of AI generation; it does not detect facial manipulation. The image is sent to EKTHETO's server for this check.",
    "Aqui escolhes a imagem para analisar. Termina primeiro este guia; depois seleciona o ficheiro para procurar sinais experimentais de geração por IA. O modo local não deteta manipulação facial.": "Choose an image here. Finish this guide first, then select a file to look for experimental signs of AI generation. Local mode does not detect facial manipulation.",
    "A EKTHETO analisa frames amostrados para procurar sinais de imagem gerada por IA. Não deteta manipulação facial nem áudio; alterações breves podem passar despercebidas.": "EKTHETO analyzes sampled frames for signs of AI-generated imagery. It does not detect facial manipulation or audio; brief alterations may be missed.",
    "Indicador do modelo": "Model indicator",
    "Sinais de geração por IA": "AI generation signals",
    "Sinais de manipulação facial": "Facial manipulation signals",
    "Como interpretar": "How to read this",
    "O indicador estima padrões associados a imagens geradas por IA; não é uma probabilidade de a imagem ser falsa.": "This indicator estimates patterns associated with AI-generated images; it is not the probability that the image is fake.",
    "O modelo não encontrou sinais fortes. Isso não confirma que a imagem seja autêntica.": "The model found no strong signals. This does not confirm the image is authentic.",
    "O resultado não é conclusivo. Confirma a imagem com fontes independentes.": "The result is inconclusive. Verify the image with independent sources.",
    "O modelo encontrou sinais que justificam verificação adicional.": "The model found signals that warrant further checking.",
    "Indicadores de geradores": "Generator indicators",
    "Sem pontuação disponível": "No score available",
    "Analisar áudio": "Analyze audio",
    "Verificar áudio": "Check audio",
    "Verificar vídeo": "Check video",
    "Em breve": "Coming soon",
    "Atualmente indisponível, abrirá brevemente.": "Currently unavailable. Coming soon.",
    "A transcrição ajuda a verificar o que foi dito; não deteta voz sintética.": "Transcription helps check what was said; it does not detect synthetic voice.",
    "Análise de voz sintética indisponível": "Synthetic voice analysis unavailable",
    "O que este resultado significa": "What this result means",
    "Escolhe uma imagem para verificar se tem sinais de IA.": "Choose an image to check for signs of AI.",
    "Arrasta a imagem ou toca para escolher": "Drop an image or tap to choose",
    "Escolher imagem da galeria": "Choose an image from your gallery",
    "Arrasta a imagem para aqui ou toca para abrir a galeria.": "Drop an image here or tap to open your gallery.",
    "Análise complementar com Gemini (opcional)": "Additional Gemini analysis (optional)",
    "Se selecionares, a imagem também será enviada ao Google para análise complementar.": "If selected, the image will also be sent to Google for additional analysis.",
    "Análise complementar do Gemini": "Gemini additional analysis",
    "Modo escuro": "Dark mode",
    "Modo claro": "Light mode",
    "Ver tutorial": "View tutorial",
    "Tema": "Theme",
    "Escolhe entre preto e branco.": "Choose between black and white.",
    "Branco": "White",
    "Preto": "Black",
    "Tema da aplicação": "Application theme",
    "Descrição visual": "Visual description",
    "Texto visível": "Visible text",
    "Pistas observadas": "Observed clues",
    "Hipóteses para verificar": "Hypotheses to check",
    "Verificações sugeridas": "Suggested checks",
    Limitações: "Limitations",
    "A análise do Gemini pode conter erros e não confirma autenticidade.": "Gemini analysis may be wrong and does not establish authenticity.",
    "Gemini não configurado. Adiciona a chave no servidor.": "Gemini is not configured. Add the key on the server.",
    "Credenciais Gemini inválidas.": "Gemini credentials are invalid.",
    "Limite Gemini atingido. Tenta novamente mais tarde.": "Gemini rate limit reached. Try again later.",
    "Modelo Gemini não disponível.": "Gemini model is unavailable.",
    "Gemini demorou demasiado a responder.": "Gemini took too long to respond.",
    "Gemini temporariamente indisponível.": "Gemini is temporarily unavailable.",
    "Gemini devolveu uma resposta inválida.": "Gemini returned an invalid response.",
    "Não foi possível concluir a análise complementar.": "The additional analysis could not be completed.",
    "JPG, JPEG, PNG, WEBP ou BMP · Até 100 MB · 50 MP": "JPG, JPEG, PNG, WEBP or BMP · Up to 100 MB · 50 MP",
    "A análise principal usa um modelo local quando disponível. Sightengine só recebe a imagem se esse modo for selecionado; Gemini é sempre opcional.": "Local mode uses an experimental image-generation detector and reports an error when unavailable. It does not detect facial manipulation. Sightengine receives the image only if that mode is selected; Gemini is always optional.",
    "Deteção local experimental: o servidor precisa do runtime e de pesos com integridade verificada.": "Experimental local detection: the server needs the runtime and integrity-verified model weights.",
    "Passo": "Step",
    "de": "of",
    "Recuar": "Back",
    "Voltar": "Back",
    "Seguir": "Next",
    "Pular tutorial": "Skip tutorial",
    "Concluir": "Finish",
    "Exemplo visual — não é uma análise real.": "Illustrative example — not a real analysis.",
    "Mapa": "Map",
    "Mapa de investigação": "Investigation map",
    "Mapa manual para organizar visualmente uma investigação. Não rastreia links, partilhas ou pessoas.": "A manual map for organizing an investigation. It does not track links, shares, or people.",
        "Escreve palavras-chave ou aceita a descrição do Gemini. Só o texto será enviado para a pesquisa; a imagem não será partilhada.": "Enter keywords or use Gemini's description. Only text is sent to search; the image is not shared.",
    "Pesquisar imagens e notícias relacionadas": "Search related images and news",
    "A escrever pelo menos 2 caracteres.": "Enter at least 2 characters.",
    "A pesquisar fontes...": "Searching sources...",
    "Não foi possível pesquisar as fontes. Tenta novamente.": "Could not search sources. Try again.",
    "Imagens relacionadas": "Related images",
    "Notícias relacionadas": "Related news",
    "Sem imagens relacionadas encontradas.": "No related images found.",
    "Sem notícias encontradas.": "No news found.",
    "Pesquisa textual: estes resultados não confirmam correspondência visual.": "Text search: these results do not confirm visual matches.",
    "A pesquisa de imagens está temporariamente indisponível.": "Image search is temporarily unavailable.",
    Licença: "License",
    "Licença:": "License:",
    Criador: "Creator",
    "Criador:": "Creator:",
    Consulta: "Search query",
    "Ver fonte": "View source",
    "Metadados da imagem": "Image metadata",
    Fabricante: "Make",
    Modelo: "Model",
    Software: "Software",
    "Data de captura": "Capture date",
    "A imagem inclui dados de GPS; as coordenadas não são apresentadas.": "The image contains GPS data; coordinates are not shown.",
    "Os metadados podem ser removidos ou alterados; não são prova de origem.": "Metadata can be removed or changed; it is not proof of origin.",
    "A pesquisa envia apenas o texto da consulta; a imagem não é enviada.": "Only the search text is sent; the image is not sent.",
    "Fontes opcionais sem chave:": "Optional sources without keys:",
    "Algumas fontes falharam:": "Some sources failed:",
    "Mapa manual": "Manual map",
    "Clica num país para o colorir. O mapa não mostra a origem nem a circulação de imagens.": "Click a country to color it. The map does not show image origins or circulation.",
    Analisar: "Analyze",
    Histórico: "History",
    Ajuda: "Help",
    Sobre: "About",
    Definições: "Settings",
    "Voltar para a pesquisa": "Back to search",
    "Voltar para o histórico": "Back to history",
    "Voltar para Definições": "Back to Settings",
    "Voltar para Ajuda": "Back to Help",
    "Voltar para o resultado": "Back to results",
    "Limpar histórico": "Clear history",
    "Limpar histórico?": "Clear history?",
    "Queres apagar todo o histórico desta sessão?": "Do you want to delete all history from this session?",
    "O que vai apagar": "What will be deleted",
    "As verificações e os resultados guardados nesta sessão.": "Checks and results saved in this session.",
    "O que não apaga": "What will not be deleted",
    "As imagens originais não são guardadas pela Ektheto.": "Ektheto does not save the original images.",
    Cancelar: "Cancel",
    "Sim, limpar histórico": "Yes, clear history",
    "Como foi feita a pesquisa": "How the check was done",
    "O que a Ektheto viu": "What Ektheto found",
    "Porque isto acontece": "Why this happens",
    "O que isto não prova": "What this does not prove",
    "Toca em Voltar para ver os outros itens.": "Tap Back to see the other items.",
    "É uma estimativa, não uma prova. Confirma sempre com a fonte original.": "It is an estimate, not proof. Always check the original source.",
    "Este resultado já não está disponível nesta sessão.": "This result is no longer available in this session.",
    "Portugal · Partilha": "Portugal · Shared",
    "Angola · Origem": "Angola · Source",
    "Brasil · Distribuidor": "Brazil · Distributor",
    Idioma: "Language",
    "Como analisar uma imagem?": "How do I check an image?",
    "O que significa Ektheto?": "What does Ektheto mean?",
    "O meu histórico fica guardado?": "Is my history saved?",
    "Não. O histórico fica só nesta sessão e desaparece quando fechas o separador.": "No. History stays in this session and disappears when you close the tab.",
    "Continuar tutorial": "Continue tutorial",
    Tutorial: "Tutorial",
    "Passo 1 · Escolher imagem": "Step 1 · Choose an image",
    "Passo 2 · Analisar": "Step 2 · Analyze",
    "Passo 3 · Perceber o resultado": "Step 3 · Understand the result",
    "Começar tutorial": "Start tutorial",
    "Ainda não fizeste nenhuma pesquisa nesta sessão.": "You have not run a check in this session yet.",
    Selecionado: "Selected",
    "Sinais elevados de geração por IA": "High signs of AI generation",
    "Poucos sinais de geração por IA": "Few signs of AI generation",
    "Sinais inconclusivos": "Inconclusive signs",
    "Histórico da sessão": "Session history",
    "Português · Escolhe o idioma": "Portuguese · Choose a language",
    "English · Escolhe o idioma": "English · Choose a language",
    "Español · Escolhe o idioma": "Spanish · Choose a language",
    "Expor o que é falso. Revelar o que é real.": "Expose what is false. Reveal what is real.",
    "Ferramentas": "Tools",
    Menu: "Menu",
    "Passos de apresentação": "Introduction steps",
    "Passos do tutorial": "Tutorial steps",
    "Pré-visualização da imagem escolhida": "Preview of the selected image",
    "Voltar para Analisar imagem": "Back to Analyze image",
    "Abrir menu": "Open menu",
    "Fechar menu": "Close menu",
    "As verificações feitas nesta sessão.": "Checks completed in this session.",
    "Resultado da pesquisa": "Analysis result",
    "Resultado": "Result",
    "sinais de geração por IA": "signs of AI generation",
    "geração por IA": "AI generation",
    "sinais de manipulação facial": "signs of facial manipulation",
    "Manipulação facial": "Facial manipulation",
    "manipulação facial": "facial manipulation",
    "de confiança do modelo.": "model confidence.",
    "Ver ou limpar o histórico": "View or clear history",
    "O que vimos na imagem antes de dar o resultado.": "What we observed in the image before returning the result.",
    "Seleciona uma imagem e faz a análise para ver os resultados.": "Select an image and run the analysis to see the results.",
    "Um sinal sozinho pode enganar. O resultado é uma estimativa do modelo e deve ser interpretado com cuidado.": "A single signal can be misleading. The result is a model estimate and should be interpreted with care.",
    "Não é uma prova. Pode haver falsos positivos. Confirma sempre com a fonte original.": "This is not proof. False positives are possible. Always check the original source.",
    "Teste - Porquê?": "Test - Why?",
    "Pele - Porquê?": "Skin - Why?",
    "Luz - Porquê?": "Lighting - Why?",
    "Fundo - Porquê?": "Background - Why?",
    "Porque o teste completo cruza vários sinais antes de dar o resultado.": "The full check combines several signals before returning a result.",
    "O resultado combina os indicadores fornecidos pelo modelo de análise.": "The result combines indicators provided by the analysis model.",
    "Um sinal sozinho pode enganar. Em conjunto, os indicadores ajudam a avaliar padrões da imagem.": "A single signal can be misleading. Together, the indicators help assess image patterns.",
    "A pele pode mostrar padrões que ajudam a interpretar uma imagem.": "Skin can show patterns that help interpret an image.",
    "O modelo devolve uma estimativa geral; não mede a pele de forma isolada.": "The model returns an overall estimate; it does not assess skin in isolation.",
    "Textura, contornos e pequenos detalhes podem parecer diferentes em imagens sintetizadas ou comprimidas.": "Texture, edges, and small details can look different in synthetic or compressed images.",
    "A luz ajuda a perceber como os elementos da imagem se relacionam.": "Lighting helps show how elements in an image relate to one another.",
    "A análise não fornece uma medição isolada da luz.": "The analysis does not provide a separate lighting measurement.",
    "Sombras e reflexos podem dar contexto, mas também mudam com edição, câmara e compressão.": "Shadows and reflections can provide context, but they also change with editing, cameras, and compression.",
    "O fundo também pode conter pistas importantes.": "The background may also contain useful clues.",
    "A análise não fornece uma pontuação isolada para o fundo.": "The analysis does not provide a separate background score.",
    "Padrões e objetos ao fundo podem parecer inconsistentes, mas isso não confirma por si só que uma imagem foi gerada por IA.": "Background patterns and objects may look inconsistent, but that alone does not confirm that an image was AI-generated.",
    "Analisar uma imagem": "Analyze an image",
    "Controlos do mapa": "Map controls",
    "Cor do país": "Country color",
    "Cor para pintar um país": "Color to fill a country",
    "Cor do oceano": "Ocean color",
    "Limpar mapa": "Reset map",
    "Exportar SVG": "Export SVG",
    "Mapa-múndi interativo. Clica ou toca num país para o colorir; usa a roda do rato para ampliar.": "Interactive world map. Click or tap a country to color it; use the mouse wheel to zoom.",
    "A carregar mapa...": "Loading map...",
    "Cores originais restauradas.": "Original colors restored.",
    "Mapa exportado em SVG.": "Map exported as SVG.",
    "Não foi possível exportar o mapa. Tenta novamente.": "Could not export the map. Try again.",
    "Não foi possível carregar o mapa. Atualiza a página e tenta novamente.": "Could not load the map. Refresh the page and try again.",
    "Escolhe uma imagem e toca em Analisar. A imagem é enviada apenas para fazer a verificação.": "Choose an image and tap Analyze. The image is sent only to run the check.",
    "A Ektheto procura sinais na imagem e ajuda-te a investigar cada detalhe.": "Ektheto looks for signals in the image and helps you investigate the details.",
    "1 · Escolher uma imagem": "1 · Choose an image",
    "2 · Pedir a análise": "2 · Run the analysis",
    "3 · Ler o resultado": "3 · Read the result",
    "Na página Analisar imagem, toca na caixa da galeria ou arrasta a fotografia para lá. A pré-visualização mostra a imagem escolhida.": "On the Analyze image page, tap the gallery box or drag a photo into it. The preview shows the selected image.",
    "Confirma que escolheste a imagem certa e toca em Analisar. A imagem é enviada ao serviço de análise apenas para esta verificação.": "Confirm that you selected the right image and tap Analyze. The image is sent to the analysis service only for this check.",
    "Consulta a estimativa e abre Como foi feita a pesquisa para ver a explicação. Uma pontuação ajuda a investigar, mas não prova se a imagem é verdadeira ou falsa.": "Review the estimate and open How the check was done for an explanation. A score can help with an investigation, but it does not prove whether an image is real or fake.",
    "Escolher da galeria": "Choose from gallery",
    "Escolhe o idioma da Ektheto.": "Choose Ektheto's language.",
    "A Ektheto ajuda a investigar sinais numa imagem. O resultado é uma estimativa e não prova autenticidade.": "Ektheto helps investigate signals in an image. The result is an estimate, not proof of authenticity.",
    "Formato não suportado. Escolhe JPG, JPEG, PNG, WEBP ou BMP.": "Unsupported format. Choose JPG, JPEG, PNG, WEBP, or BMP.",
    "A imagem excede o limite de 100 MB.": "The image exceeds the 100 MB limit.",
    "A analisar…": "Analyzing…",
    "A imagem está a ser analisada.": "The image is being analyzed.",
    "O resultado é uma estimativa e não prova a autenticidade da imagem.": "The result is an estimate and does not prove the image's authenticity.",
    "O resultado é uma estimativa do modelo e não prova autenticidade.": "The result is a model estimate and does not prove authenticity.",
    "O serviço de análise ainda não está ligado. O backend Render precisa de ser publicado e configurado.": "The analysis service is not connected yet. The Render backend must be deployed and configured.",
    "O servidor de análise não respondeu corretamente. Verifica se o backend Render está ativo.": "The analysis server returned an unexpected response. Check that the Render backend is running.",
    "Não foi possível concluir. Tenta novamente.": "Could not complete this request. Try again.",
    "A análise ainda não está configurada neste servidor.": "Image analysis is not configured on this server yet.",
    "O serviço de análise rejeitou as credenciais.": "The analysis service rejected its credentials.",
    "O serviço de análise rejeitou o pedido.": "The analysis service rejected the request.",
    "A resposta do serviço de análise não é válida.": "The analysis service returned an invalid response.",
    "O limite de análises foi atingido. Tenta novamente mais tarde.": "The analysis limit was reached. Try again later.",
    "O serviço está temporariamente indisponível.": "The service is temporarily unavailable.",
    "A análise demorou demasiado. Tenta novamente.": "The analysis took too long. Try again.",
    "Escolhe uma imagem antes de continuar.": "Choose an image before continuing.",
    "A imagem excede a resolução máxima de 50 megapixels.": "The image exceeds the maximum resolution of 50 megapixels.",
    "Este formato de imagem não é suportado.": "This image format is not supported.",
    "Não foi possível validar a imagem. Experimenta outro ficheiro.": "Could not validate the image. Try another file.",
    "Não foi possível concluir a análise. Tenta novamente.": "Could not complete the analysis. Try again.",
    "Explorar sem a apresenta\u00e7\u00e3o": "Explore without the introduction",
    "Saltar e abrir a app": "Skip and open the app",
    "\u00daltimas": "Latest",
    "\u00daltimas not\u00edcias": "Latest news",
    "Not\u00edcias, alertas e v\u00eddeos": "News, alerts, and videos",
    "Pesquisar not\u00edcias": "Search news",
    "Pesquisar": "Search",
    "Pa\u00eds": "Country",
    "Internacional": "International",
    "\u00c1frica": "Africa",
    "Not\u00edcias UE": "EU news",
    "Ciberseguran\u00e7a": "Cybersecurity",
    "Fraudes e deepfakes": "Scams and deepfakes",
    "Desinforma\u00e7\u00e3o": "Disinformation",
    "Neg\u00f3cios": "Business",
    "Tecnologia e IA": "Technology and AI",
    "Radar de seguran\u00e7a digital": "Digital security radar",
    "NOT\u00cdCIA / ": "NEWS / ",
    "Not\u00edcias atuais de fontes p\u00fablicas. Abre a fonte original para confirmar cada informa\u00e7\u00e3o.": "Current headlines from public sources. Open the original source to confirm each item.",
    "A aguardar fontes": "Waiting for sources",
    "Mais recentes": "Latest",
    "Tecnologia qu\u00e2ntica": "Quantum technology",
    "Hackathons": "Hackathons",
    "A carregar not\u00edcias de fontes p\u00fablicas...": "Loading headlines from public sources...",
    "Sem manchetes correspondentes nas fontes consultadas. Experimenta outra categoria ou pesquisa.": "No matching headlines in the sources checked. Try another category or search.",
    "Este radar n\u00e3o declara alertas verificados pela EKTHETO. S\u00e3o manchetes de terceiros; avalia a fonte, a data e o contexto antes de agir.": "This radar does not present alerts as verified by Ektheto. These are third-party headlines; check the source, date, and context before acting.",
    "Abrir fonte original": "Open original source",
    "Sa\u00fade": "Health",
    "Cultura": "Culture",
    "Ambiente": "Environment",
    "Mais": "More",
    "Atividade": "Activity",
    "V\u00eddeos": "Videos",
    "Verificar uma imagem": "Check an image",
    "Tutorial EKTHETO": "Ektheto tutorial",
    "Tutorial": "Tutorial",
    "Brasil": "Brazil",
    "Atualizar": "Refresh",
    "Detetar deepfakes em imagens, v\u00eddeo e \u00e1udio. Verificar o contexto com fontes.": "Check images, video, and audio for deepfake signals. Verify context with sources.",
    "Aprende a utilizar as ferramentas da EKTHETO no tutorial guiado.": "Learn how to use Ektheto's tools in the guided tutorial.",
    "Explorar sem tutorial": "Explore without the tutorial",
    "Antes de partilhares, verifica.": "Before you share, check.",
    "Descobre como a EKTHETO ajuda a analisar imagens, videos, audios e noticias suspeitas.": "See how Ektheto helps assess suspicious images, videos, audio, and news.",
    "Conhecer a EKTHETO e ver o tutorial": "Discover Ektheto and watch the tutorial",
    "Análise concluída": "Analysis complete",
  },
  Español: {
    Continuar: "Continuar",
    Seguinte: "Siguiente",
    Começar: "Empezar",
    "Verifica qualquer imagem": "Verifica cualquier imagen",
    "Guarda a foto suspeita que recebeste e faz upload aqui. A Ektheto mostra-te se tem sinais de IA.": "Sube aquí la foto sospechosa que recibiste. Ektheto muestra señales que podrían indicar IA.",
    "Investiga cada detalhe": "Investiga cada detalle",
    "A estimativa ajuda a identificar sinais possíveis. Consulta os metadados e fontes relacionadas, mas não trates o resultado como prova.": "La estimación puede ayudar a identificar indicios. Consulta los metadatos y fuentes relacionadas, pero no la consideres una prueba.",
    "O teu histórico, só na tua sessão": "Tu historial, solo en esta sesión",
    "As tuas verificações ficam organizadas e só nesta sessão. Sem login, sem conta, sem guardar fora.": "Tus verificaciones quedan organizadas solo en esta sesión. Sin iniciar sesión, sin cuenta y sin guardar fuera.",
    "Investigar com cuidado. Verificar com fontes.": "Investigar con cuidado. Verificar con fuentes.",
    "Analisar imagem": "Analizar imagen",
    "Analisa imagem, video, audio ou uma ligacao direta. O modo local procura sinais de geração por IA e voz sintetica; não confirma manipulação facial.": "Analiza imágenes, vídeo, audio o un enlace directo. El modo local busca señales de generación de imágenes por IA y voz sintética; no confirma manipulación facial.",
    "O detetor local está desativado porque ainda não tem hashes verificados para os pesos de áudio.": "El detector local está desactivado porque aún no se han configurado hashes verificados para los pesos de audio.",
    "O servidor não consegue ler os ficheiros do detetor local.": "El servidor no puede leer los archivos del detector local.",
    "Analisa imagens, vídeos e áudio. O modo local procura sinais de geração por IA e voz sintética; não confirma manipulação facial.": "Analiza imágenes, vídeos y audio. El modo local busca señales de generación por IA y voz sintética; no confirma manipulación facial.",
    "Analisa imagens para procurar sinais de conteúdo gerado por IA. A verificação de áudio e vídeo abrirá brevemente.": "Comprueba imágenes para buscar señales de contenido generado por IA. La verificación de audio y vídeo estará disponible próximamente.",
    "Detetar sinais de IA em imagens e verificar o contexto com fontes. Áudio e vídeo abrirão brevemente.": "Busca señales de IA en imágenes y comprueba el contexto con fuentes. La verificación de audio y vídeo estará disponible próximamente.",
    "Analisa imagens ou uma ligação direta. A verificação de áudio e vídeo abrirá brevemente. As pontuações são sinais, não provas.": "Comprueba imágenes o un enlace directo. La verificación de audio y vídeo estará disponible próximamente. Las puntuaciones son señales, no pruebas.",
    "Verificação de imagem": "Verificación de imágenes",
    "Escolhe uma imagem ou ligação. As pontuações são sinais, não provas. Áudio e vídeo abrirão brevemente.": "Elige una imagen o un enlace. Las puntuaciones son señales, no pruebas. La verificación de audio y vídeo estará disponible próximamente.",
    "A página inicial da EKTHETO procura sinais de conteúdo gerado por IA em imagens. A verificação de áudio e vídeo abrirá brevemente.": "EKTHETO busca señales de contenido generado por IA en imágenes. La verificación de audio y vídeo estará disponible próximamente.",
    "Verificador de imagens": "Verificador de imágenes",
    "1 · Verificador de imagens": "1 · Verificador de imágenes",
    "Este é o ponto de partida da EKTHETO. A verificação de imagem procura sinais de conteúdo gerado por IA. Áudio e vídeo abrirão brevemente.": "Este es el punto de partida de EKTHETO. La verificación de imágenes busca señales de contenido generado por IA. La verificación de audio y vídeo estará disponible próximamente.",
    "Deteccao local experimental por amostragem de frames": "Detección local experimental mediante muestreo de fotogramas",
    "Analisa alguns frames no servidor EKTHETO para procurar sinais visuais de geração por IA. Não deteta manipulação facial nem analisa áudio.": "Analiza algunos fotogramas en el servidor de EKTHETO para buscar señales visuales de generación por IA. No detecta manipulación facial ni analiza audio.",
    "O modo local procura sinais experimentais de geração por IA; não deteta manipulação facial. A imagem é enviada ao servidor EKTHETO para esta verificação.": "El modo local busca señales experimentales de generación por IA; no detecta manipulación facial. La imagen se envía al servidor de EKTHETO para esta comprobación.",
    "Aqui escolhes a imagem para analisar. Termina primeiro este guia; depois seleciona o ficheiro para procurar sinais experimentais de geração por IA. O modo local não deteta manipulação facial.": "Aquí eliges la imagen. Termina primero esta guía y luego selecciona el archivo para buscar señales experimentales de generación por IA. El modo local no detecta manipulación facial.",
    "A EKTHETO analisa frames amostrados para procurar sinais de imagem gerada por IA. Não deteta manipulação facial nem áudio; alterações breves podem passar despercebidas.": "EKTHETO analiza fotogramas de muestra para buscar señales de imágenes generadas por IA. No detecta manipulación facial ni audio; los cambios breves pueden pasar desapercibidos.",
    "Escolhe uma imagem para verificar se tem sinais de IA.": "Elige una imagen para comprobar si tiene señales de IA.",
    "Arrasta a imagem ou toca para escolher": "Arrastra una imagen o toca para elegir",
    "Escolher imagem da galeria": "Elegir una imagen de la galería",
    "Arrasta a imagem para aqui ou toca para abrir a galeria.": "Arrastra la imagen aquí o toca para abrir la galería.",
    "Análise complementar com Gemini (opcional)": "Análisis adicional con Gemini (opcional)",
    "Se selecionares, a imagem também será enviada ao Google para análise complementar.": "Si la seleccionas, la imagen también se enviará a Google para un análisis adicional.",
    "Análise complementar do Gemini": "Análisis adicional de Gemini",
    "Descrição visual": "Descripción visual",
    "Texto visível": "Texto visible",
    "Pistas observadas": "Indicios observados",
    "Hipóteses para verificar": "Hipótesis por comprobar",
    "Verificações sugeridas": "Comprobaciones sugeridas",
    Limitações: "Limitaciones",
    "A análise do Gemini pode conter erros e não confirma autenticidade.": "El análisis de Gemini puede equivocarse y no confirma la autenticidad.",
    "Gemini não configurado. Adiciona a chave no servidor.": "Gemini no está configurado. Añade la clave en el servidor.",
    "Credenciais Gemini inválidas.": "Las credenciales de Gemini no son válidas.",
    "Limite Gemini atingido. Tenta novamente mais tarde.": "Se alcanzó el límite de Gemini. Inténtalo más tarde.",
    "Modelo Gemini não disponível.": "El modelo Gemini no está disponible.",
    "Gemini demorou demasiado a responder.": "Gemini tardó demasiado en responder.",
    "Gemini temporariamente indisponível.": "Gemini no está disponible temporalmente.",
    "Gemini devolveu uma resposta inválida.": "Gemini devolvió una respuesta no válida.",
    "Não foi possível concluir a análise complementar.": "No se pudo completar el análisis adicional.",
    "JPG, JPEG, PNG, WEBP ou BMP · Até 100 MB · 50 MP": "JPG, JPEG, PNG, WEBP o BMP · Hasta 100 MB · 50 MP",
    "A análise principal usa um modelo local quando disponível. Sightengine só recebe a imagem se esse modo for selecionado; Gemini é sempre opcional.": "El modo local usa un detector experimental de imágenes generadas por IA y muestra un error si no está disponible. No detecta manipulación facial. Sightengine solo recibe la imagen si se selecciona ese modo; Gemini siempre es opcional.",
    "Deteção local experimental: o servidor precisa do runtime e de pesos com integridade verificada.": "Detección local experimental: el servidor necesita el entorno y pesos con integridad verificada.",
    "Passo": "Paso",
    "de": "de",
    "Recuar": "Atrás",
    "Voltar": "Volver",
    "Seguir": "Siguiente",
    "Pular tutorial": "Saltar tutorial",
    "Concluir": "Terminar",
    "Exemplo visual — não é uma análise real.": "Ejemplo visual: no es un análisis real.",
    "Mapa": "Mapa",
    "Mapa de investigação": "Mapa de investigación",
    "Mapa manual para organizar visualmente uma investigação. Não rastreia links, partilhas ou pessoas.": "Mapa manual para organizar visualmente una investigación. No rastrea enlaces, publicaciones ni personas.",
        "Escreve palavras-chave ou aceita a descrição do Gemini. Só o texto será enviado para a pesquisa; a imagem não será partilhada.": "Escribe palabras clave o usa la descripción de Gemini. Solo se envía texto a la búsqueda; la imagen no se comparte.",
    "Pesquisar imagens e notícias relacionadas": "Buscar imágenes y noticias relacionadas",
    "A escrever pelo menos 2 caracteres.": "Escribe al menos 2 caracteres.",
    "A pesquisar fontes...": "Buscando fuentes...",
    "Não foi possível pesquisar as fontes. Tenta novamente.": "No se pudieron buscar las fuentes. Inténtalo de nuevo.",
    "Imagens relacionadas": "Imágenes relacionadas",
    "Notícias relacionadas": "Noticias relacionadas",
    "Sem imagens relacionadas encontradas.": "No se encontraron imágenes relacionadas.",
    "Sem notícias encontradas.": "No se encontraron noticias.",
    "Pesquisa textual: estes resultados não confirmam correspondência visual.": "Búsqueda textual: estos resultados no confirman coincidencias visuales.",
    "A pesquisa de imagens está temporariamente indisponível.": "La búsqueda de imágenes no está disponible temporalmente.",
    Licença: "Licencia",
    "Licença:": "Licencia:",
    Criador: "Creador",
    "Criador:": "Creador:",
    Consulta: "Consulta de búsqueda",
    "Ver fonte": "Ver fuente",
    "Metadados da imagem": "Metadatos de la imagen",
    Fabricante: "Fabricante",
    Modelo: "Modelo",
    Software: "Software",
    "Data de captura": "Fecha de captura",
    "A imagem inclui dados de GPS; as coordenadas não são apresentadas.": "La imagen contiene datos GPS; no se muestran las coordenadas.",
    "Os metadados podem ser removidos ou alterados; não são prova de origem.": "Los metadatos pueden eliminarse o alterarse; no son prueba del origen.",
    "A pesquisa envia apenas o texto da consulta; a imagem não é enviada.": "Solo se envía el texto de búsqueda; no se envía la imagen.",
    "Fontes opcionais sem chave:": "Fuentes opcionales sin clave:",
    "Algumas fontes falharam:": "Algunas fuentes fallaron:",
    "Mapa manual": "Mapa manual",
    "Clica num país para o colorir. O mapa não mostra a origem nem a circulação de imagens.": "Haz clic en un país para colorearlo. El mapa no muestra el origen ni la circulación de imágenes.",
    Analisar: "Analizar",
    Histórico: "Historial",
    Ajuda: "Ayuda",
    Sobre: "Acerca de",
    Definições: "Ajustes",
    "Voltar para a pesquisa": "Volver a la búsqueda",
    "Voltar para o histórico": "Volver al historial",
    "Voltar para Definições": "Volver a Ajustes",
    "Voltar para Ajuda": "Volver a Ayuda",
    "Voltar para o resultado": "Volver al resultado",
    "Limpar histórico": "Borrar historial",
    "Limpar histórico?": "¿Borrar el historial?",
    "Queres apagar todo o histórico desta sessão?": "¿Quieres borrar todo el historial de esta sesión?",
    "O que vai apagar": "Qué se borrará",
    "As verificações e os resultados guardados nesta sessão.": "Las verificaciones y resultados guardados en esta sesión.",
    "O que não apaga": "Qué no se borrará",
    "As imagens originais não são guardadas pela Ektheto.": "Ektheto no guarda las imágenes originales.",
    Cancelar: "Cancelar",
    "Sim, limpar histórico": "Sí, borrar historial",
    "Como foi feita a pesquisa": "Cómo se hizo la verificación",
    "O que a Ektheto viu": "Qué detectó Ektheto",
    "Porque isto acontece": "Por qué ocurre",
    "O que isto não prova": "Qué no demuestra",
    "Toca em Voltar para ver os outros itens.": "Toca en Volver para ver los demás elementos.",
    "É uma estimativa, não uma prova. Confirma sempre com a fonte original.": "Es una estimación, no una prueba. Confirma siempre con la fuente original.",
    "Este resultado já não está disponível nesta sessão.": "Este resultado ya no está disponible en esta sesión.",
    "Portugal · Partilha": "Portugal · Compartido",
    "Angola · Origem": "Angola · Origen",
    "Brasil · Distribuidor": "Brasil · Distribuidor",
    "Escolhe o idioma": "Elige el idioma",
    Idioma: "Idioma",
    "Como analisar uma imagem?": "¿Cómo analizar una imagen?",
    "O que significa Ektheto?": "¿Qué significa Ektheto?",
    "O meu histórico fica guardado?": "¿Se guarda mi historial?",
    "Não. O histórico fica só nesta sessão e desaparece quando fechas o separador.": "No. El historial permanece solo en esta sesión y desaparece al cerrar la pestaña.",
    "Continuar tutorial": "Continuar tutorial",
    Tutorial: "Tutorial",
    "Passo 1 · Escolher imagem": "Paso 1 · Elegir imagen",
    "Passo 2 · Analisar": "Paso 2 · Analizar",
    "Passo 3 · Perceber o resultado": "Paso 3 · Entender el resultado",
    "Começar tutorial": "Empezar tutorial",
    "Ainda não fizeste nenhuma pesquisa nesta sessão.": "Aún no has hecho ninguna verificación en esta sesión.",
    Selecionado: "Seleccionado",
    "Sinais elevados de geração por IA": "Señales altas de generación por IA",
    "Poucos sinais de geração por IA": "Pocas señales de generación por IA",
    "Sinais inconclusivos": "Señales no concluyentes",
    "Histórico da sessão": "Historial de la sesión",
    "Português · Escolhe o idioma": "Portugués · Elige el idioma",
    "English · Escolhe o idioma": "English · Elige el idioma",
    "Español · Escolhe o idioma": "Español · Elige el idioma",
    "Expor o que é falso. Revelar o que é real.": "Exponer lo falso. Revelar lo real.",
    "Ferramentas": "Herramientas",
    Menu: "Menú",
    "Passos de apresentação": "Pasos de presentación",
    "Passos do tutorial": "Pasos del tutorial",
    "Pré-visualização da imagem escolhida": "Vista previa de la imagen seleccionada",
    "Voltar para Analisar imagem": "Volver a Analizar imagen",
    "Abrir menu": "Abrir menú",
    "Fechar menu": "Cerrar menú",
    "As verificações feitas nesta sessão.": "Comprobaciones realizadas en esta sesión.",
    "Resultado da pesquisa": "Resultado del análisis",
    "Resultado": "Resultado",
    "sinais de geração por IA": "señales de generación por IA",
    "geração por IA": "generación por IA",
    "sinais de manipulação facial": "señales de manipulación facial",
    "Manipulação facial": "Manipulación facial",
    "manipulação facial": "manipulación facial",
    "de confiança do modelo.": "de confianza del modelo.",
    "Ver ou limpar o histórico": "Ver o borrar el historial",
    "O que vimos na imagem antes de dar o resultado.": "Lo que observamos en la imagen antes de dar el resultado.",
    "Seleciona uma imagem e faz a análise para ver os resultados.": "Selecciona una imagen y analiza para ver los resultados.",
    "Um sinal sozinho pode enganar. O resultado é uma estimativa do modelo e deve ser interpretado com cuidado.": "Una señal por sí sola puede engañar. El resultado es una estimación del modelo y debe interpretarse con cuidado.",
    "Não é uma prova. Pode haver falsos positivos. Confirma sempre com a fonte original.": "No es una prueba. Puede haber falsos positivos. Confirma siempre con la fuente original.",
    "Teste - Porquê?": "Prueba: ¿por qué?",
    "Pele - Porquê?": "Piel: ¿por qué?",
    "Luz - Porquê?": "Luz: ¿por qué?",
    "Fundo - Porquê?": "Fondo: ¿por qué?",
    "Porque o teste completo cruza vários sinais antes de dar o resultado.": "La comprobación completa combina varias señales antes de dar un resultado.",
    "O resultado combina os indicadores fornecidos pelo modelo de análise.": "El resultado combina los indicadores proporcionados por el modelo de análisis.",
    "Um sinal sozinho pode enganar. Em conjunto, os indicadores ajudam a avaliar padrões da imagem.": "Una señal por sí sola puede engañar. En conjunto, los indicadores ayudan a evaluar patrones de la imagen.",
    "A pele pode mostrar padrões que ajudam a interpretar uma imagem.": "La piel puede mostrar patrones que ayudan a interpretar una imagen.",
    "O modelo devolve uma estimativa geral; não mede a pele de forma isolada.": "El modelo devuelve una estimación general; no analiza la piel de forma aislada.",
    "Textura, contornos e pequenos detalhes podem parecer diferentes em imagens sintetizadas ou comprimidas.": "La textura, los contornos y los pequeños detalles pueden verse distintos en imágenes sintéticas o comprimidas.",
    "A luz ajuda a perceber como os elementos da imagem se relacionam.": "La luz ayuda a entender cómo se relacionan los elementos de la imagen.",
    "A análise não fornece uma medição isolada da luz.": "El análisis no ofrece una medición aislada de la luz.",
    "Sombras e reflexos podem dar contexto, mas também mudam com edição, câmara e compressão.": "Las sombras y los reflejos aportan contexto, pero también cambian con la edición, la cámara y la compresión.",
    "O fundo também pode conter pistas importantes.": "El fondo también puede contener pistas importantes.",
    "A análise não fornece uma pontuação isolada para o fundo.": "El análisis no ofrece una puntuación aislada del fondo.",
    "Padrões e objetos ao fundo podem parecer inconsistentes, mas isso não confirma por si só que uma imagem foi gerada por IA.": "Los patrones y objetos del fondo pueden parecer inconsistentes, pero eso no confirma por sí solo que una imagen haya sido generada por IA.",
    "Analisar uma imagem": "Analizar una imagen",    "Escolhe uma imagem para verificar se tem sinais de IA.": "Elige una imagen para comprobar si muestra señales de IA.",
    "Indicador do modelo": "Indicador del modelo",
    "Sinais de geração por IA": "Señales de generación por IA",
    "Sinais de manipulação facial": "Señales de manipulación facial",
    "Como interpretar": "Cómo interpretarlo",
    "O indicador estima padrões associados a imagens geradas por IA; não é uma probabilidade de a imagem ser falsa.": "El indicador estima patrones asociados a imágenes generadas por IA; no es la probabilidad de que la imagen sea falsa.",
    "O modelo não encontrou sinais fortes. Isso não confirma que a imagem seja autêntica.": "El modelo no encontró señales fuertes. Esto no confirma que la imagen sea auténtica.",
    "O resultado não é conclusivo. Confirma a imagem com fontes independentes.": "El resultado no es concluyente. Verifica la imagen con fuentes independientes.",
    "O modelo encontrou sinais que justificam verificação adicional.": "El modelo encontró señales que justifican una verificación adicional.",
    "Indicadores de geradores": "Indicadores de generadores",
    "Sem pontuação disponível": "Sin puntuación disponible",
    "Analisar áudio": "Analizar audio",
    "Verificar áudio": "Verificar audio",
    "Verificar vídeo": "Verificar vídeo",
    "Em breve": "Próximamente",
    "Atualmente indisponível, abrirá brevemente.": "Actualmente no disponible. Próximamente.",
    "A transcrição ajuda a verificar o que foi dito; não deteta voz sintética.": "La transcripción ayuda a verificar lo que se dijo; no detecta voz sintética.",
    "Análise de voz sintética indisponível": "Análisis de voz sintética no disponible",
    "O que este resultado significa": "Qué significa este resultado",
    "Controlos do mapa": "Controles del mapa",
    "Cor do país": "Color del país",
    "Cor para pintar um país": "Color para rellenar un país",
    "Cor do oceano": "Color del océano",
    "Limpar mapa": "Restablecer mapa",
    "Exportar SVG": "Exportar SVG",
    "Mapa-múndi interativo. Clica ou toca num país para o colorir; usa a roda do rato para ampliar.": "Mapa mundial interactivo. Haz clic o toca un país para colorearlo; usa la rueda del ratón para ampliar.",
    "A carregar mapa...": "Cargando mapa...",
    "Cores originais restauradas.": "Se restauraron los colores originales.",
    "Mapa exportado em SVG.": "Mapa exportado como SVG.",
    "Não foi possível exportar o mapa. Tenta novamente.": "No se pudo exportar el mapa. Inténtalo de nuevo.",
    "Não foi possível carregar o mapa. Atualiza a página e tenta novamente.": "No se pudo cargar el mapa. Actualiza la página e inténtalo de nuevo.",
    "Escolhe uma imagem e toca em Analisar. A imagem é enviada apenas para fazer a verificação.": "Elige una imagen y toca Analizar. La imagen se envía únicamente para realizar la comprobación.",
    "A Ektheto procura sinais na imagem e ajuda-te a investigar cada detalhe.": "Ektheto busca señales en la imagen y te ayuda a investigar cada detalle.",
    "1 · Escolher uma imagem": "1 · Elegir una imagen",
    "2 · Pedir a análise": "2 · Solicitar el análisis",
    "3 · Ler o resultado": "3 · Leer el resultado",
    "Na página Analisar imagem, toca na caixa da galeria ou arrasta a fotografia para lá. A pré-visualização mostra a imagem escolhida.": "En la página Analizar imagen, toca el cuadro de la galería o arrastra una foto hasta allí. La vista previa muestra la imagen seleccionada.",
    "Confirma que escolheste a imagem certa e toca em Analisar. A imagem é enviada ao serviço de análise apenas para esta verificação.": "Confirma que elegiste la imagen correcta y toca Analizar. La imagen se envía al servicio de análisis solo para esta comprobación.",
    "Consulta a estimativa e abre Como foi feita a pesquisa para ver a explicação. Uma pontuação ajuda a investigar, mas não prova se a imagem é verdadeira ou falsa.": "Consulta la estimación y abre Cómo se hizo la comprobación para ver la explicación. Una puntuación ayuda a investigar, pero no demuestra si la imagen es verdadera o falsa.",
    "Escolher da galeria": "Elegir de la galería",
    "Escolhe o idioma da Ektheto.": "Elige el idioma de Ektheto.",
    "A Ektheto ajuda a investigar sinais numa imagem. O resultado é uma estimativa e não prova autenticidade.": "Ektheto ayuda a investigar señales en una imagen. El resultado es una estimación y no demuestra autenticidad.",
    "Formato não suportado. Escolhe JPG, JPEG, PNG, WEBP ou BMP.": "Formato no compatible. Elige JPG, JPEG, PNG, WEBP o BMP.",
    "A imagem excede o limite de 100 MB.": "La imagen supera el límite de 100 MB.",
    "A analisar…": "Analizando…",
    "A imagem está a ser analisada.": "Se está analizando la imagen.",
    "O resultado é uma estimativa e não prova a autenticidade da imagem.": "El resultado es una estimación y no demuestra la autenticidad de la imagen.",
    "O resultado é uma estimativa do modelo e não prova autenticidade.": "El resultado es una estimación del modelo y no demuestra autenticidad.",
    "O serviço de análise ainda não está ligado. O backend Render precisa de ser publicado e configurado.": "El servicio de análisis aún no está conectado. Hay que publicar y configurar el backend de Render.",
    "O servidor de análise não respondeu corretamente. Verifica se o backend Render está ativo.": "El servidor de análisis devolvió una respuesta inesperada. Comprueba que el backend de Render esté activo.",
    "Não foi possível concluir. Tenta novamente.": "No se pudo completar la solicitud. Inténtalo de nuevo.",
    "A análise ainda não está configurada neste servidor.": "El análisis de imágenes aún no está configurado en este servidor.",
    "O serviço de análise rejeitou as credenciais.": "El servicio de análisis rechazó las credenciales.",
    "O serviço de análise rejeitou o pedido.": "El servicio de análisis rechazó la solicitud.",
    "A resposta do serviço de análise não é válida.": "El servicio de análisis devolvió una respuesta no válida.",
    "O limite de análises foi atingido. Tenta novamente mais tarde.": "Se alcanzó el límite de análisis. Inténtalo más tarde.",
    "O serviço está temporariamente indisponível.": "El servicio no está disponible temporalmente.",
    "A análise demorou demasiado. Tenta novamente.": "El análisis tardó demasiado. Inténtalo de nuevo.",
    "Escolhe uma imagem antes de continuar.": "Elige una imagen antes de continuar.",
    "A imagem excede a resolução máxima de 50 megapixels.": "La imagen supera la resolución máxima de 50 megapíxeles.",
    "Este formato de imagem não é suportado.": "Este formato de imagen no es compatible.",
    "Não foi possível validar a imagem. Experimenta outro ficheiro.": "No se pudo validar la imagen. Prueba con otro archivo.",
    "Não foi possível concluir a análise. Tenta novamente.": "No se pudo completar el análisis. Inténtalo de nuevo.",
    "Explorar sem a apresenta\u00e7\u00e3o": "Explorar sin la presentaci\u00f3n",
    "Saltar e abrir a app": "Saltar y abrir la aplicaci\u00f3n",
    "\u00daltimas": "\u00daltimas",
    "\u00daltimas not\u00edcias": "\u00daltimas noticias",
    "Not\u00edcias, alertas e v\u00eddeos": "Noticias, alertas y v\u00eddeos",
    "Pesquisar not\u00edcias": "Buscar noticias",
    "Pesquisar": "Buscar",
    "Pa\u00eds": "Pa\u00eds",
    "Internacional": "Internacional",
    "\u00c1frica": "\u00c1frica",
    "Not\u00edcias UE": "Noticias de la UE",
    "Ciberseguran\u00e7a": "Ciberseguridad",
    "Fraudes e deepfakes": "Estafas y deepfakes",
    "Desinforma\u00e7\u00e3o": "Desinformaci\u00f3n",
    "Neg\u00f3cios": "Negocios",
    "Tecnologia e IA": "Tecnolog\u00eda e IA",
    "Radar de seguran\u00e7a digital": "Radar de seguridad digital",
    "NOT\u00cdCIA / ": "NOTICIA / ",
    "Not\u00edcias atuais de fontes p\u00fablicas. Abre a fonte original para confirmar cada informa\u00e7\u00e3o.": "Noticias actuales de fuentes p\u00fablicas. Abre la fuente original para confirmar cada dato.",
    "A aguardar fontes": "Esperando fuentes",
    "Mais recentes": "M\u00e1s recientes",
    "Tecnologia qu\u00e2ntica": "Tecnolog\u00eda cu\u00e1ntica",
    "Hackathons": "Hackathons",
    "A carregar not\u00edcias de fontes p\u00fablicas...": "Cargando noticias de fuentes p\u00fablicas...",
    "Sem manchetes correspondentes nas fontes consultadas. Experimenta outra categoria ou pesquisa.": "No hay titulares coincidentes en las fuentes consultadas. Prueba otra categor\u00eda o busca otro tema.",
    "Este radar n\u00e3o declara alertas verificados pela EKTHETO. S\u00e3o manchetes de terceiros; avalia a fonte, a data e o contexto antes de agir.": "Este radar no presenta alertas como verificados por Ektheto. Son titulares de terceros; comprueba la fuente, la fecha y el contexto antes de actuar.",
    "Abrir fonte original": "Abrir fuente original",
    "Sa\u00fade": "Salud",
    "Cultura": "Cultura",
    "Ambiente": "Medio ambiente",
    "Mais": "M\u00e1s",
    "Atividade": "Actividad",
    "V\u00eddeos": "V\u00eddeos",
    "Verificar uma imagem": "Verificar una imagen",
    "Tutorial EKTHETO": "Tutorial de Ektheto",
    "Tutorial": "Tutorial",
    "Brasil": "Brasil",
    "Atualizar": "Actualizar",
    "Detetar deepfakes em imagens, v\u00eddeo e \u00e1udio. Verificar o contexto com fontes.": "Comprueba im\u00e1genes, v\u00eddeos y audios para detectar se\u00f1ales de deepfake. Contrasta el contexto con fuentes.",
    "Aprende a utilizar as ferramentas da EKTHETO no tutorial guiado.": "Aprende a usar las herramientas de Ektheto con el tutorial guiado.",
    "Explorar sem tutorial": "Explorar sin tutorial",
    "Antes de partilhares, verifica.": "Antes de compartir, comprueba.",
    "Descobre como a EKTHETO ajuda a analisar imagens, videos, audios e noticias suspeitas.": "Descubre c\u00f3mo Ektheto ayuda a analizar im\u00e1genes, v\u00eddeos, audios y noticias sospechosas.",
    "Conhecer a EKTHETO e ver o tutorial": "Conocer Ektheto y ver el tutorial",
    "Análise concluída": "Análisis completado",
    "Modo escuro": "Modo oscuro",
    "Modo claro": "Modo claro",
    "Ver tutorial": "Ver tutorial",
    "Tema": "Tema",
    "Escolhe entre preto e branco.": "Elige entre blanco y negro.",
    "Branco": "Blanco",
    "Preto": "Negro",
    "Tema da aplicação": "Tema de la aplicación",
  },
};

let slideIndex = 0;
let currentRoute = "analisar";
let selectedFile = null;
let previewUrl = null;
let tutorialStep = 0;
let latestNewsPayload = null;
let newsSearchVersion = 0;
const newsSearchInFlight = new Map();
const NEWS_CLIENT_CACHE_PREFIX = "ektheto-news-cache-v3:";
const NEWS_CLIENT_CACHE_TTL_MS = 10 * 60 * 1000;
let NEWS_AUTO_REFRESH_MS = 10 * 60 * 1000;
let newsAutoRefreshTimer = null;
const MAX_IMAGE_BYTES = 100 * 1024 * 1024;
const LANGUAGE_KEY = "ektheto-language";
const THEME_KEY = "ektheto-color-theme-v2";
const VIDEO_LINKS_KEY = "ektheto-video-links";
const NEWS_NOTIFICATIONS_KEY = "ektheto-news-notifications";
const NEWS_SEEN_ARTICLES_KEY = "ektheto-news-seen-articles-v1";
const NEWS_ALERTS_ENABLED_KEY = "ektheto-news-alerts-enabled";
const INTERACTIVE_TUTORIAL_KEY = "ektheto-interactive-tutorial-deepfake-v8";
const LANGUAGE_OPTIONS = ["Português", "English", "Español"];
const SEARCH_LANGUAGE_CODES = { Português: "pt", English: "en", Español: "es" };
const NEWS_TOPIC_QUERIES = {
  security: { pt: "ciberseguranca OR phishing OR ransomware OR fraude online OR roubo de identidade OR hackathon", en: "cybersecurity OR phishing OR ransomware OR online fraud OR identity theft OR hackathon", es: "ciberseguridad OR phishing OR ransomware OR fraude en linea OR robo de identidad OR hackathon" },
  onlinefraud: { pt: "fraude online OR burlas pela internet OR roubo de identidade OR phishing", en: "online fraud OR internet scams OR identity theft OR phishing", es: "fraude en linea OR estafas por internet OR robo de identidad OR phishing" },
  angola: { pt: "Angola", en: "Angola", es: "Angola" },
  africa: { pt: "África Angola", en: "Africa Angola", es: "África Angola" },
  eu: { pt: "União Europeia", en: "European Union", es: "Unión Europea" },
  europe: { pt: "Europa", en: "Europe", es: "Europa" },
  cybersecurity: { pt: "cibersegurança OR phishing OR ransomware OR crime cibernético", en: "cybersecurity OR phishing OR ransomware OR cybercrime OR digital security", es: "ciberseguridad OR phishing OR ransomware OR ciberdelito" },
  deepfakes: { pt: "fraudes OR deepfakes OR burlas OR clonagem de voz", en: "fraud OR deepfakes OR scams OR voice cloning", es: "fraudes OR deepfakes OR estafas OR clonación de voz" },
  disinformation: { pt: "desinformação OR notícias falsas OR propaganda OR verificação de factos", en: "disinformation OR misinformation OR propaganda OR fact-checking", es: "desinformación OR noticias falsas OR propaganda OR verificación de datos" },
  business: { pt: "negócios economia Angola", en: "business economy Angola", es: "negocios economía Angola" },
  technology: { pt: "inteligência artificial tecnologia", en: "artificial intelligence technology", es: "inteligencia artificial tecnología" },
  health: { pt: "saúde Angola", en: "health Angola", es: "salud Angola" },
  culture: { pt: "cultura Angola", en: "culture Angola", es: "cultura Angola" },
  quantum: { pt: "tecnologia qu\u00e2ntica computa\u00e7\u00e3o qu\u00e2ntica", en: "quantum technology quantum computing", es: "tecnolog\u00eda cu\u00e1ntica computaci\u00f3n cu\u00e1ntica" },
  hackathons: { pt: "hackathon ciberseguran\u00e7a tecnologia", en: "hackathon cybersecurity technology", es: "hackathon ciberseguridad tecnolog\u00eda" },
  environment: { pt: "ambiente clima África", en: "environment climate Africa", es: "medio ambiente clima África" },
};
const originalText = new WeakMap();
const originalAttributes = new WeakMap();
const translatableAttributes = ["alt", "aria-label", "placeholder", "title"];

function getLanguage() {
  const savedLanguage = safeStorageGet(localStorage, LANGUAGE_KEY)
    || safeStorageGet(sessionStorage, LANGUAGE_KEY);
  if (LANGUAGE_OPTIONS.includes(savedLanguage) && !safeStorageGet(localStorage, LANGUAGE_KEY)) {
    safeStorageSet(localStorage, LANGUAGE_KEY, savedLanguage);
  }
  return LANGUAGE_OPTIONS.includes(savedLanguage) ? savedLanguage : "Português";
}

function safeStorageGet(storage, key) {
  try { return storage.getItem(key); } catch { return null; }
}

function safeStorageSet(storage, key, value) {
  try { storage.setItem(key, value); return true; } catch { return false; }
}

function applyColorTheme(theme = safeStorageGet(localStorage, THEME_KEY) || "light") {
  const selectedTheme = theme === "dark" ? "dark" : "light";
  document.documentElement.dataset.theme = selectedTheme;
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", selectedTheme === "dark" ? "#111111" : "#ffffff");
}

applyColorTheme();

function getDateLocale() {
  return {
    Português: "pt-PT",
    English: "en-GB",
    Español: "es-ES",
  }[getLanguage()];
}

function getHistory() {
  try {
    const value = JSON.parse(safeStorageGet(sessionStorage, "ektheto-history") || "[]");
    return Array.isArray(value) ? value : [];
  } catch {
    return [];
  }
}

function saveHistory(items) {
  safeStorageSet(sessionStorage, "ektheto-history", JSON.stringify(items));
}

function addHistoryActivity(kind, name, summary) {
  const item = {
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    kind,
    name,
    summary,
    createdAt: new Date().toISOString(),
  };
  saveHistory([item, ...getHistory()].slice(0, 30));
}

function readSessionList(key) {
  try {
    const value = JSON.parse(safeStorageGet(sessionStorage, key) || "[]");
    return Array.isArray(value) ? value : [];
  } catch {
    return [];
  }
}

function saveSessionList(key, items) {
  safeStorageSet(sessionStorage, key, JSON.stringify(items.slice(0, 30)));
}

function readPersistentList(key) {
  try {
    const value = JSON.parse(safeStorageGet(localStorage, key) || "[]");
    return Array.isArray(value) ? value : [];
  } catch { return []; }
}

function savePersistentList(key, items) {
  safeStorageSet(localStorage, key, JSON.stringify(items.slice(0, 50)));
}

function notifyNewArticles(articles, query, cacheKey) {
  const seen = new Set(readPersistentList(NEWS_SEEN_ARTICLES_KEY));
  const fresh = articles.filter((article) => article.url && !seen.has(article.url));
  for (const article of articles) if (article.url) seen.add(article.url);
  savePersistentList(NEWS_SEEN_ARTICLES_KEY, [...seen].slice(-500));
  if (!fresh.length) return;
  const notifications = readPersistentList(NEWS_NOTIFICATIONS_KEY);
  const now = new Date().toLocaleString(getDateLocale(), { dateStyle: "short", timeStyle: "short" });
  for (const article of fresh.slice(0, 10)) notifications.unshift({ title: article.titulo || "Nova notícia", source: article.fonte || query, query, cacheKey, url: article.url, time: now });
  savePersistentList(NEWS_NOTIFICATIONS_KEY, notifications);
  if (safeStorageGet(localStorage, NEWS_ALERTS_ENABLED_KEY) === "true" && "Notification" in window && Notification.permission === "granted") {
    const first = fresh[0];
    try {
      const notice = new Notification(fresh.length === 1 ? "Nova notícia" : `${fresh.length} notícias novas`, { body: first.titulo || query, tag: `ektheto-${cacheKey}`, icon: "/assets/icon-192.png" });
      notice.onclick = () => { window.focus(); if (first.url) window.open(first.url, "_blank", "noopener,noreferrer"); notice.close(); };
    } catch { /* Browser can disallow notifications outside a visible page. */ }
  }
}

function showSlide(index) {
  slideIndex = index;
  cover.hidden = true;
  appShell.hidden = true;
  onboarding.hidden = false;
  const slide = slides[index];
  document.querySelector("#onboarding-image").src = slide.image;
  document.querySelector("#onboarding-title").textContent = slide.title;
  document.querySelector("#onboarding-copy").textContent = slide.copy;
  document.querySelectorAll(".page-dots span").forEach((dot, dotIndex) => {
    dot.classList.toggle("active", dotIndex === index);
  });
  document.querySelector("#onboarding-next").textContent = index === slides.length - 1 ? "Come\u00e7ar" : "Seguinte";
  const backButton = document.querySelector("#onboarding-back");
  backButton.disabled = index === 0;
  backButton.hidden = index === 0;
  applyTranslations();
}

function showApp(route = "analisar") {
  cover.hidden = true;
  onboarding.hidden = true;
  appShell.hidden = false;
  renderPage(route);
}

document.querySelector("[data-onboarding='1']").addEventListener("click", () => {
  showSlide(0);
});
document.querySelector("#onboarding-skip").addEventListener("click", () => {
  safeStorageSet(localStorage, INTERACTIVE_TUTORIAL_KEY, "");
  safeStorageSet(sessionStorage, "ektheto-onboarded-deepfake-v7", "true");
  showApp("analisar");
  if (!safeStorageGet(localStorage, INTERACTIVE_TUTORIAL_KEY)) window.setTimeout(startInteractiveTutorial, 500);
});
document.querySelector("#onboarding-next").addEventListener("click", () => {
  if (slideIndex < slides.length - 1) {
    showSlide(slideIndex + 1);
    return;
  }
  safeStorageSet(sessionStorage, "ektheto-onboarded-deepfake-v7", "true");
  showApp("analisar");
  if (!safeStorageGet(localStorage, INTERACTIVE_TUTORIAL_KEY)) window.setTimeout(startInteractiveTutorial, 500);
});
document.querySelector("#onboarding-back").addEventListener("click", () => {
  if (slideIndex > 0) showSlide(slideIndex - 1);
});

function menuMarkup() {
  menu.innerHTML = tools.map(([route, label]) =>
    `<button type="button" data-route="${route}">${label}</button>`).join("") + `<button type="button" data-theme-toggle aria-pressed="${document.documentElement.dataset.theme === "dark"}">${document.documentElement.dataset.theme === "dark" ? "Modo claro" : "Modo escuro"}</button>`;
}
menuMarkup();
menuButton.addEventListener("click", () => {
  const expanded = menuButton.getAttribute("aria-expanded") === "true";
  menuButton.setAttribute("aria-expanded", String(!expanded));
  menu.hidden = expanded;
});
menu.addEventListener("click", (event) => {
  const themeToggle = event.target.closest("[data-theme-toggle]");
  if (themeToggle) {
    const theme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    safeStorageSet(localStorage, THEME_KEY, theme);
    applyColorTheme(theme);
    menuMarkup();
    return;
  }
  const routeButton = event.target.closest("[data-route]");
  if (routeButton) showApp(routeButton.dataset.route);
});
  document.querySelector(".wordmark").addEventListener("click", () => showApp("analisar"));

function pageHeading(title, back = "analisar", backText = "Voltar para a pesquisa") {
  return `<button class="back-link" type="button" data-route="${back}"><span aria-hidden="true">‹</span>&nbsp;<span>${backText}</span></button><h1>${title}</h1>`;
}

function renderTools() {
  return `<nav class="tool-grid" aria-label="Ferramentas">${tools.map(([route, label]) => `
    <button class="tool" type="button" data-route="${route}">
      <span class="tool-icon">${toolIcons[route]}</span><span>${label}</span>
    </button>`).join("")}</nav>`;
}

function scoreInterpretation(verdict) {
  if (verdict === "high") return "O modelo estimou uma probabilidade elevada de a imagem ter sido gerada por IA. Isto nao confirma que seja falsa, enganosa ou manipulada; verifica a origem e o contexto.";
  if (verdict === "low") return "O modelo encontrou poucos sinais de geracao por IA. Um resultado baixo pode ocorrer em imagens editadas ou recomprimidas e nao confirma que a imagem seja original.";
  return "O resultado nao e conclusivo. Confirma a imagem com fontes independentes.";
}

function renderScoreIndicator(label, score, verdict = "inconclusive") {
  if (!Number.isFinite(Number(score))) return "";
  const percent = Math.round(Number(score) * 100);
  const level = verdict === "high" ? "elevated" : verdict === "low" ? "low" : "uncertain";
  return `<div class="analysis-indicator"><div class="analysis-indicator-heading"><strong>${label}</strong><span>${percent}%</span></div><div class="analysis-meter" role="meter" aria-label="${label}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${percent}"><span class="analysis-meter-fill ${level}" style="width:${percent}%"></span></div></div>`;
}

function renderAnalysisSummary(result, compact = false) {
  if (!result) return "";
  const score = Number(result.score);
  const verdict = ["high", "low", "inconclusive"].includes(result.verdict) ? result.verdict : "inconclusive";
  const generators = Array.isArray(result.generatorScores) ? result.generatorScores.filter((entry) => entry && typeof entry.name === "string" && Number.isFinite(Number(entry.score))) : [];
  const generatorHtml = generators.length ? `<div class="generator-indicators"><h3>Indicadores de geradores</h3>${generators.map((entry) => renderScoreIndicator(escapeHtml(entry.name), entry.score)).join("")}</div>` : "";
  const mascotState = verdict === "low" ? "celebrate" : verdict === "high" ? "think" : "study";
  const mascotMessage = verdict === "low" ? "Poucos sinais neste ficheiro. Continua a confirmar a origem." : verdict === "high" ? "O resultado pede verificacao cuidadosa; nao e uma conclusao." : "Resultado inconclusivo. Vamos procurar mais contexto.";
  return `<article class="analysis-summary ${compact ? "analysis-summary-compact" : ""}" aria-live="polite"><div class="analysis-summary-top"><span class="analysis-eyebrow">Detetor de deepfake</span><span class="analysis-status ${verdict}">${escapeHtml(result.verdictText || "Analysis complete")}</span></div><div class="mascot-reaction" data-mascot-state="${mascotState}"><img src="/assets/ektheto-mascot-${mascotState}.png" alt="" loading="lazy"><p>${mascotMessage}</p></div>${result.deepfakeScore == null ? "" : renderScoreIndicator("Sinais de rosto manipulado", result.deepfakeScore)}${renderScoreIndicator("Estimativa de geracao por IA", score, verdict)}<section class="analysis-interpretation"><h3>Como interpretar</h3><p>${scoreInterpretation(verdict)}</p><p class="analysis-caveat">A percentagem e uma estimativa do modelo, nao uma probabilidade verificada nem prova de autenticidade. O resultado refere-se apenas ao ficheiro analisado.</p></section>${generatorHtml}${compact ? `<button class="secondary-button" type="button" data-route="resultado-${result.id}">Ver analise completa</button>` : ""}</article>`;
}
function renderAudioAnalysis() {
  return `<section class="audio-analysis deepfake-tool-card"><div><span class="analysis-eyebrow">Em breve</span><h2>Verificar áudio</h2><p>Atualmente indisponível, abrirá brevemente.</p></div></section>`;
}

function renderVideoAnalysis() {
  return `<section class="video-deepfake-tool deepfake-tool-card"><div><span class="analysis-eyebrow">Em breve</span><h2>Verificar vídeo</h2><p>Atualmente indisponível, abrirá brevemente.</p></div></section>`;
}

function renderImageLinkAnalysis() {
  return `<section class="image-link-tool deepfake-tool-card"><div><span class="analysis-eyebrow">Verificacao de links</span><h2>Analisar site ou ligacao</h2><p>Verifica sinais estruturais que podem merecer cuidado, como dominios codificados, encurtadores e portas incomuns. A EKTHETO nao abre o site nem o declara seguro.</p></div><form id="image-url-form"><label for="image-url-input">Ligacao do site</label><div class="news-search-row"><input id="image-url-input" type="url" inputmode="url" placeholder="https://exemplo.com/pagina" required maxlength="2000" /><button class="primary-button" type="submit">Analisar ligacao</button></div><p class="source-search-note">Apenas o endereco e enviado ao servidor EKTHETO para analise estrutural. Nao e enviado ao Sightengine nem a outros fornecedores.</p><p id="image-url-status" class="audio-status" role="status" aria-live="polite"></p></form><div id="image-url-result"></div></section>`;
}

function renderDeepfakeScore(label, score) {
  if (score == null || !Number.isFinite(Number(score))) return `<p class="analysis-caveat">${escapeHtml(label)}: sem pontuacao disponivel.</p>`;
  const value = Math.round(Number(score) * 100);
  const classification = value >= 50 ? "Sinal elevado; requer revisao" : "Sinal baixo; nao exclui manipulacao";
  return `<div class="analysis-indicator"><div class="analysis-indicator-heading"><strong>${escapeHtml(label)}</strong><span>${value}%</span></div><div class="analysis-meter" role="meter" aria-label="${escapeHtml(label)}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${value}"><span class="analysis-meter-fill ${value >= 50 ? "elevated" : "low"}" style="width:${value}%"></span></div><p class="analysis-caveat">${classification}</p></div>`;
}

function mediaPlaybackNote(mediaValidation) {
  if (!mediaValidation?.valido) return "";
  const mime = mediaValidation.mimeType || "";
  const codec = String(mediaValidation.codecDetetado || "").toLowerCase();
  const codecName = ({ h264: "avc1.42E01E", hevc: "hvc1", vp8: "vp8", vp9: "vp9", opus: "opus", vorbis: "vorbis", aac: "mp4a.40.2", mp3: "mp3", alac: "alac" })[codec];
  const type = codecName ? `${mime}; codecs="${codecName}"` : mime;
  const probe = document.createElement(mediaValidation.tipo === "video" ? "video" : "audio");
  const support = probe.canPlayType(type);
  const supportText = support === "probably" ? "reprodução indicada" : support === "maybe" ? "reprodução possível" : "este navegador não confirma reprodução";
  return `<p class="analysis-caveat">Formato validado: ${escapeHtml(mime)} · codec ${escapeHtml(codec)} · ${supportText} neste navegador.</p>`;
}

function bindAudioPreview() {
  const form = document.querySelector("#audio-form");
  const input = document.querySelector("#audio-input");
  const audio = document.querySelector("#audio-preview");
  const label = document.querySelector("#audio-file-name");
  const consent = document.querySelector("#audio-consent");
  const button = document.querySelector("#audio-analyze-button");
  let audioUrl = null;
  input.addEventListener("change", () => {
    const file = input.files?.[0];
    if (audioUrl) URL.revokeObjectURL(audioUrl);
    audioUrl = null; audio.hidden = true; audio.removeAttribute("src"); consent.checked = false; button.disabled = true;
    document.querySelector("#audio-result").replaceChildren();
    if (!file) { label.textContent = "Nenhum audio selecionado"; return; }
    if (file.size > 14 * 1024 * 1024) { label.textContent = "O audio excede 14 MB."; input.value = ""; return; }
    if (!/\.(wav|mp3|ogg|aac|m4a)$/i.test(file.name)) { label.textContent = "Formato nao suportado. Escolhe WAV, MP3, OGG, AAC ou M4A."; input.value = ""; return; }
    audioUrl = URL.createObjectURL(file); audio.src = audioUrl; audio.hidden = false;
    label.textContent = `${file.name} - ${humanSize(file.size)}`;
  });
  consent.addEventListener("change", () => { button.disabled = !consent.checked || !input.files?.[0]; });
  form.addEventListener("submit", analyzeSelectedAudio);
}

async function analyzeSelectedAudio(event) {
  event.preventDefault();
  const input = document.querySelector("#audio-input");
  const file = input.files?.[0];
  const consent = document.querySelector("#audio-consent");
  const transcriptionConsent = document.querySelector("#audio-transcription-consent");
  const button = document.querySelector("#audio-analyze-button");
  const status = document.querySelector("#audio-status");
  const resultNode = document.querySelector("#audio-result");
  if (!file || !consent.checked) return;
  button.disabled = true; button.textContent = "A verificar audio...";
  status.textContent = "A analisar o audio localmente no servidor EKTHETO...";
  const body = new FormData(); body.append("file", file); body.append("consent", "true");
  body.append("include_transcription", String(transcriptionConsent.checked));
  const locale = getLanguage();
  body.append("language", locale === "English" ? "en" : locale === "Español" ? "es" : "pt");
  try {
    const response = await fetch(apiUrl("/api/analyze-audio"), { method: "POST", body });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(payload.detail || "audio_error");
    const detection = payload.deepfake_detection || {};
    const transcription = payload.transcription || {};
    const assessment = transcription.avaliacao;
    const detectionErrors = { analysis_not_configured: "A detecao de voz ainda nao esta configurada no servidor.", sightengine_credentials_or_plan: "O detector escolhido nao esta configurado neste servidor.", local_model_not_configured: "O detetor local de voz nao esta instalado neste servidor.", local_audio_runtime_missing: "Falta instalar o runtime local de audio no servidor.", local_audio_model_unavailable: "O detetor experimental local de voz nao esta disponivel: faltam pesos verificados.", local_model_checksum_unavailable: "O detetor local está desativado porque ainda não tem hashes verificados para os pesos de áudio.", local_model_cache_unavailable: "O servidor não consegue ler os ficheiros do detetor local.", local_model_download_failed: "Nao foi possivel descarregar o modelo local de voz.", local_model_checksum_mismatch: "A verificacao de integridade do modelo falhou.", local_audio_model_load_failed: "O servidor nao conseguiu carregar o modelo local de voz.", local_audio_decode_failed: "Nao foi possivel descodificar o audio para analise local.", audio_too_short: "O audio e demasiado curto para uma analise local fiavel.", audio_empty: "O ficheiro de audio esta vazio.", audio_format: "Formato de audio nao reconhecido. Escolhe MP3, WAV, FLAC, OGG ou AIFF." };
    const detectionHtml = detection.estado === "ok" && Number.isFinite(Number(detection.ai_speech_score))
      ? renderDeepfakeScore("Sinais de fala sintetica", detection.ai_speech_score)
      : `<p class="analysis-caveat">${escapeHtml(detectionErrors[detection.codigo] || "Deteccao de deepfake indisponivel.")}</p>`;
    const detectionComplete = detection.estado === "ok" && Number.isFinite(Number(detection.ai_speech_score));
    const audioMascot = !detectionComplete ? "think" : Number(detection.ai_speech_score) >= 0.5 ? "think" : "celebrate";
    const transcriptHtml = assessment
      ? `<h3>Resumo</h3><p>${escapeHtml(assessment.resumo)}</p><p><strong>Idioma:</strong> ${escapeHtml(assessment.idioma)}</p><h3>Transcricao</h3><p class="audio-transcript">${escapeHtml(assessment.transcricao)}</p>${assessment.pontos_a_verificar?.length ? `<h3>Alegacoes a verificar</h3><ul>${assessment.pontos_a_verificar.map((claim) => `<li>${escapeHtml(claim)}</li>`).join("")}</ul>` : ""}<h3>Limitacoes</h3><p>${escapeHtml(assessment.limitacoes)}</p>`
      : transcription.estado === "nao_solicitada"
        ? ""
        : `<p class="analysis-caveat">Transcricao indisponivel: ${escapeHtml(transcription.codigo || "servico nao respondeu")}. A deteccao de voz sintetica e independente.</p>`;
    resultNode.innerHTML = `<article class="audio-result-card"><span class="analysis-eyebrow">Resultado de deteção de voz · ${escapeHtml(detection.provider || "EKTHETO")}</span><div class="mascot-reaction" data-mascot-state="${audioMascot}"><img src="/assets/ektheto-mascot-${audioMascot}.png" alt="" loading="lazy"><p>${audioMascot === "think" ? "Este resultado merece uma segunda verificação e contexto." : "A verificação terminou. Confirma sempre a origem do áudio."}</p></div>${mediaPlaybackNote(payload.media_validation)}${detectionHtml}${transcriptHtml}<p class="audio-disclaimer">${escapeHtml(detection.disclaimer || payload.disclaimer || "A pontuação não confirma autenticidade.")}</p></article>`;
    status.textContent = detectionComplete ? "Verificacao de voz sintetica concluida." : "Analise parcial: detecao de voz sintetica indisponivel.";
  } catch (error) {
    const messages = { analysis_not_configured: "A deteccao de audio nao esta configurada no servidor.", local_audio_runtime_missing: "Falta instalar o runtime local de audio no servidor.", local_audio_model_unavailable: "O detetor experimental local de voz nao esta disponivel: faltam pesos verificados.", local_model_checksum_unavailable: "O detetor local está desativado porque ainda não tem hashes verificados para os pesos de áudio.", local_model_cache_unavailable: "O servidor não consegue ler os ficheiros do detetor local.", local_audio_model_load_failed: "O servidor nao conseguiu carregar o modelo local de voz.", local_model_download_failed: "Nao foi possivel descarregar o modelo local.", local_model_checksum_mismatch: "A verificacao de integridade do modelo falhou.", audio_empty: "O ficheiro de audio esta vazio.", audio_too_large: "O audio excede 14 MB.", audio_format: "Formato nao reconhecido. Escolhe WAV, MP3, OGG, AAC ou M4A.", verificador_de_codec_indisponivel: "O servidor nao tem ffprobe instalado para validar o codec deste ficheiro.", tipo_de_media_nao_corresponde: "O conteudo do ficheiro nao corresponde ao tipo de audio escolhido.", ficheiro_corrompido_ou_codec_ilegivel: "O ficheiro esta corrompido ou o codec nao pode ser lido.", codec_nao_suportado: "O codec deste audio nao e suportado pelo servidor.", media_temp_storage_unavailable: "O servidor nao conseguiu criar o ficheiro temporario protegido.", audio_consent_required: "Confirma o consentimento antes de enviar o audio.", sightengine_credentials_or_plan: "As credenciais ou o plano Sightengine nao autorizam esta deteccao.", sightengine_model_unavailable: "O plano Sightengine nao inclui o modelo AI Speech.", sightengine_rejected_media: "O Sightengine nao aceitou o ficheiro. Confirma o formato e se o plano inclui AI Speech.", sightengine_invalid_response: "O Sightengine devolveu uma resposta que a EKTHETO nao conseguiu interpretar.", sightengine_unavailable: "O Sightengine esta temporariamente indisponivel.", sightengine_timeout: "A analise de audio excedeu o tempo limite.", sightengine_rate_limit: "Limite de analises Sightengine atingido.", audio_error: "A API nao reconheceu o pedido de audio. Confirma se a versao atual da API esta ativa." };
    status.textContent = error instanceof TypeError ? "Não foi possível concluir. Tenta novamente." : messages[error.message] || "Nao foi possivel analisar o audio. Tenta novamente.";
  } finally {
    button.textContent = "Verificar audio"; button.disabled = !consent.checked || !input.files?.[0];
  }
}

function bindVideoAnalysis() {
  const input = document.querySelector("#video-input");
  const consent = document.querySelector("#video-consent");
  const button = document.querySelector("#video-analyze-button");
  const name = document.querySelector("#video-file-name");
  const form = document.querySelector("#video-form");
  input.addEventListener("change", () => {
    const file = input.files?.[0];
    name.textContent = file ? `${file.name} - ${humanSize(file.size)}` : "Nenhum video selecionado";
    consent.checked = false;
    button.disabled = true;
    if (file && file.size > 25 * 1024 * 1024) {
      name.textContent = "O video excede o limite de 25 MB.";
      input.value = "";
    }
  });
  consent.addEventListener("change", () => { button.disabled = !consent.checked || !input.files?.[0]; });
  form.addEventListener("submit", analyzeSelectedVideo);
}

async function analyzeSelectedVideo(event) {
  event.preventDefault();
  const input = document.querySelector("#video-input");
  const file = input.files?.[0];
  const consent = document.querySelector("#video-consent");
  const button = document.querySelector("#video-analyze-button");
  const status = document.querySelector("#video-status");
  const resultNode = document.querySelector("#video-result");
  if (!file || !consent.checked) return;
  button.disabled = true;
  button.textContent = "A analisar frames...";
  status.textContent = "A extrair e analisar frames localmente no servidor EKTHETO...";
  const body = new FormData(); body.append("file", file); body.append("consent", "true");
  try {
    const response = await fetch(apiUrl("/api/analyze-video"), { method: "POST", body });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.detail || "video_error");
    const frames = Array.isArray(payload.frames) ? payload.frames : [];
    const videoMascot = Math.max(Number(payload.deepfake_score) || 0, Number(payload.ai_generated_score) || 0) >= 0.5 ? "think" : "celebrate";
    resultNode.innerHTML = `<article class="audio-result-card"><span class="analysis-eyebrow">Triagem visual local · ${escapeHtml(payload.provider || "EKTHETO")}</span><div class="mascot-reaction" data-mascot-state="${videoMascot}"><img src="/assets/ektheto-mascot-${videoMascot}.png" alt="" loading="lazy"><p>${videoMascot === "think" ? "Alguns sinais justificam rever o vídeo e a sua origem." : "Frames verificados. Uma manipulação curta pode não ter sido amostrada."}</p></div>${mediaPlaybackNote(payload.media_validation)}${renderDeepfakeScore("Maior sinal visual de geração por IA", payload.ai_generated_score)}<p>Frames analisados: ${Number(payload.frames_analyzed) || frames.length}.</p>${frames.length ? `<ol class="video-frame-results">${frames.slice(0, 20).map((frame) => `<li>${Number(frame.position_seconds).toFixed(1)}s - geração IA ${frame.ai_generated_score == null ? "n/a" : Math.round(frame.ai_generated_score * 100) + "%"}</li>`).join("")}</ol>` : ""}<p class="audio-disclaimer">${escapeHtml(payload.disclaimer)}</p></article>`;
    status.textContent = "Analise do video concluida.";
  } catch (error) {
    const messages = { analysis_not_configured: "A deteccao ainda nao esta configurada.", local_model_not_configured: "O detetor local nao esta instalado neste servidor.", local_image_runtime_missing: "Falta instalar o runtime local de imagem.", local_image_model_unavailable: "O detetor experimental local de imagem nao esta disponivel: faltam pesos verificados.", local_audio_runtime_missing: "Falta instalar o runtime local de audio.", local_audio_model_unavailable: "O detetor experimental local de voz nao esta disponivel: faltam pesos verificados.", local_model_checksum_unavailable: "O detetor local está desativado porque ainda não tem hashes verificados para os pesos de áudio.", local_model_cache_unavailable: "O servidor não consegue ler os ficheiros do detetor local.", local_model_download_failed: "Nao foi possivel descarregar o modelo local.", local_model_checksum_mismatch: "A verificacao de integridade do modelo falhou.", local_image_model_load_failed: "O servidor nao conseguiu carregar o modelo local.", local_video_ffmpeg_missing: "O servidor precisa do ffmpeg para extrair frames localmente.", local_video_decode_failed: "Nao foi possivel descodificar este video no servidor.", verificador_de_codec_indisponivel: "O servidor nao tem ffprobe instalado para validar o codec deste ficheiro.", tipo_de_media_nao_corresponde: "O conteudo nao corresponde a um video.", ficheiro_corrompido_ou_codec_ilegivel: "O ficheiro esta corrompido ou o codec nao pode ser lido.", codec_nao_suportado: "O codec deste video nao e suportado pelo servidor.", media_temp_storage_unavailable: "O servidor nao conseguiu criar o ficheiro temporario protegido.", sightengine_rate_limit: "Limite de analise atingido. Tenta mais tarde.", sightengine_model_unavailable: "O modelo de video nao esta disponivel.", sightengine_credentials_or_plan: "As credenciais ou o plano nao autorizam esta analise.", sightengine_timeout: "O video demorou demasiado a analisar.", video_format: "Escolhe MP4, MOV, WEBM ou AVI.", formato_nao_suportado: "O conteudo do ficheiro nao corresponde a um formato suportado.", video_too_large: "O video excede 25 MB.", video_too_long: "O video tem de ter menos de 1 minuto.", media_consent_required: "Confirma o consentimento antes do envio." };
    status.textContent = messages[error.message] || "Nao foi possivel analisar o video.";
  } finally {
    button.textContent = "Analisar video";
    button.disabled = !consent.checked || !input.files?.[0];
  }
}

function bindImageLinkAnalysis() {
  const form = document.querySelector("#image-url-form");
  form.addEventListener("submit", analyzeImageUrl);
  form.querySelector("#image-url-input").addEventListener("input", () => {
    form.querySelector("#image-url-result")?.replaceChildren();
    const status = form.querySelector("#image-url-status");
    if (status) status.textContent = "";
  });
}

async function analyzeImageUrl(event) {
  event.preventDefault();
  const input = document.querySelector("#image-url-input");
  const status = document.querySelector("#image-url-status");
  const result = document.querySelector("#image-url-result");
  status.textContent = "A analisar a estrutura da ligacao no servidor EKTHETO...";
  result.replaceChildren();
  const body = new FormData(); body.append("url", input.value.trim());
  try {
    if (!API_BASE_URL && !IS_LOCAL_HOST) throw new Error("api_not_configured");
    const response = await fetch(apiUrl("/api/analyze-site-link"), { method: "POST", body });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(typeof payload.detail === "string" ? payload.detail : `http_${response.status}`);
    const levelText = { caution: "Atenção", attention: "Rever antes de abrir", no_obvious_signals: "Sem sinais estruturais óbvios" }[payload.risk_level] || "Resultado inconclusivo";
    const signals = Array.isArray(payload.signals) && payload.signals.length
      ? `<ul>${payload.signals.map((signal) => `<li><strong>${escapeHtml(signal.level === "caution" ? "Cuidado" : "Nota")}:</strong> ${escapeHtml(signal.message)}</li>`).join("")}</ul>`
      : "<p>Não foram encontrados sinais estruturais óbvios nesta ligação.</p>";
    const linkMascot = payload.risk_level === "caution" ? "think" : "trust";
    result.innerHTML = `<article class="audio-result-card site-link-result"><span class="analysis-eyebrow">Análise estrutural da ligação</span><div class="mascot-reaction" data-mascot-state="${linkMascot}"><img src="/assets/ektheto-mascot-${linkMascot}.png" alt="" loading="lazy"><p>${linkMascot === "think" ? "Pára e confirma o domínio e a fonte antes de continuar." : "Não apareceram sinais óbvios; isto não garante que o site seja seguro."}</p></div><h3>${escapeHtml(levelText)}</h3><dl><div><dt>Domínio</dt><dd>${escapeHtml(payload.domain || "—")}</dd></div><div><dt>Protocolo</dt><dd>${escapeHtml(String(payload.scheme || "—").toUpperCase())}</dd></div></dl>${signals}<p class="audio-disclaimer">${escapeHtml(payload.disclaimer || "A análise não confirma a segurança do site.")}</p></article>`;
    status.textContent = "Análise da ligação concluída.";
    addHistoryActivity("site-link", payload.domain || "Ligação analisada", levelText);
  } catch (error) {
    const messages = { site_link_invalid: "Introduz uma ligação HTTP ou HTTPS válida.", site_link_credentials: "A ligação contém credenciais incorporadas. Remove-as antes de continuar.", site_link_not_public: "Este endereço aponta para uma rede privada e não pode ser verificado.", url_error: "Não foi possível interpretar esta ligação." };
    status.textContent = error instanceof TypeError ? "Não foi possível concluir. Tenta novamente." : messages[error.message] || "Não foi possível analisar esta ligação.";
  }
}

function renderProvenanceReport(report) {
  if (!report || typeof report !== "object") return "";
  const file = report.file || {};
  const fieldLabels = {
    camera_make: "Fabricante da câmara", camera_model: "Modelo da câmara", software: "Software",
    captured_at: "Data de captura", gps_data_present: "Dados GPS presentes",
    created_at: "Data de criação", modified_at: "Data de alteração", metadata_updated_at: "Data dos metadados",
    digital_source_type: "Tipo de origem digital", object_name: "Nome do objeto", keywords: "Palavras-chave",
    date_created: "Data de criação IPTC", time_created: "Hora de criação IPTC", creator: "Criador declarado",
    creator_title: "Título do criador", city: "Cidade", region: "Região", country_code: "Código do país",
    country: "País", headline: "Título", credit: "Crédito", source: "Origem declarada",
    copyright: "Direitos de autor declarados", caption: "Legenda", writer: "Editor dos metadados",
  };
  const sections = ["exif", "xmp", "iptc", "c2pa"].map((kind) => {
    const item = report.metadata?.[kind] || { status: "unknown" };
    const state = {
      found: "Campos lidos",
      absent: kind === "exif" ? "EXIF ausente neste ficheiro" : "Ausente neste ficheiro",
      not_detected: "Nenhum campo reconhecido detetado",
      present_unparsed: "Presente; leitura detalhada pendente",
      not_checked: "Ainda não verificado",
      unknown: "Estado desconhecido",
    }[item.status] || "Estado desconhecido";
    const fields = item.fields && typeof item.fields === "object"
      ? Object.entries(item.fields).map(([key, value]) => `<div><dt>${escapeHtml(fieldLabels[key] || key.replaceAll("_", " "))}</dt><dd>${escapeHtml(Array.isArray(value) ? value.join(", ") : value)}</dd></div>`).join("")
      : "";
    return `<section class="provenance-source"><div class="provenance-source-heading"><h3>${kind.toUpperCase()}</h3><span>${state}</span></div>${fields ? `<dl>${fields}</dl>` : ""}</section>`;
  }).join("");
  const size = Number(file.size_bytes);
  return `<article class="provenance-report"><span class="analysis-eyebrow">Ficha de proveniência · processada no servidor da Ektheto</span><h2>Dados encontrados no ficheiro</h2><dl class="provenance-file"><div><dt>Formato</dt><dd>${escapeHtml(file.format || "—")}</dd></div><div><dt>Dimensões</dt><dd>${escapeHtml(file.width || "—")} × ${escapeHtml(file.height || "—")}</dd></div><div><dt>Tamanho</dt><dd>${Number.isFinite(size) ? humanSize(size) : "—"}</dd></div><div><dt>SHA-256</dt><dd class="provenance-hash">${escapeHtml(file.sha256 || "—")}</dd></div></dl><div class="provenance-sources">${sections}</div><p class="provenance-limit">${escapeHtml(report.interpretation?.sha256 || "")}</p><p class="provenance-limit">${escapeHtml(report.interpretation?.metadata || "")}</p><p class="provenance-limit">${escapeHtml(report.interpretation?.c2pa || "")}</p></article>`;
}
function renderAnalyze() {
  const result = getHistory()[0];
  const resultHtml = result ? renderAnalysisSummary(result, true) : "";
  pageContent.innerHTML = `
    <section class="page analyze-page">
      <span class="analysis-eyebrow">EKTHETO AI | MAIN DEEPFAKE TOOL</span>
      <h1>Detetar deepfakes</h1>
      <p class="page-intro">Analisa imagens ou uma ligação direta. A verificação de áudio e vídeo abrirá brevemente.</p>
      <div class="analysis-mode-note"><strong>Verificação de imagem</strong><span>Escolhe uma imagem ou ligação. As pontuações são sinais, não provas. Áudio e vídeo abrirão brevemente.</span></div>
      <form id="image-form">
        <input id="image-input" class="visually-hidden" type="file" accept="image/jpeg,image/png,image/webp,image/bmp" />
        <label id="upload-zone" class="upload-zone" for="image-input" tabindex="0">
          <img id="preview" alt="Image preview" hidden />
          <span id="upload-placeholder" class="upload-placeholder">
            <svg class="gallery-icon" viewBox="0 0 64 64" aria-hidden="true"><rect x="9" y="15" width="34" height="38" rx="5"/><path d="m13 43 9-10 7 7 5-4 9 10"/><circle cx="21" cy="25" r="3"/><path d="M22 11h29a5 5 0 0 1 5 5v32a5 5 0 0 1-5 5h-3"/></svg>
            <strong class="upload-title">Escolher imagem</strong>
            <span class="upload-copy">Arrasta a imagem para aqui ou seleciona-a no dispositivo.</span>
          </span>
        </label>
        <p id="file-details" class="file-details" aria-live="polite"></p>
        <button id="metadata-button" class="secondary-button metadata-button" type="button" data-action="inspect-metadata" disabled>Ver metadados e proveniencia</button>
        <p class="metadata-privacy-note">A leitura de metadados fica no servidor da Ektheto e nao envia a imagem a fornecedores.</p>
        <div id="metadata-report" aria-live="polite"></div>
        <p class="metadata-privacy-note">A imagem e analisada localmente no servidor EKTHETO. Não é enviada ao Sightengine.</p>
        <label class="gemini-consent"><input id="gemini-consent" type="checkbox" /><span><strong>Analise visual complementar com Gemini (opcional)</strong><small>Se ativares, a imagem tambem sera enviada ao Google.</small></span></label>
        <button id="analyze-button" class="primary-button analyze-button" type="submit" disabled>Detetar deepfake</button>
      </form>
      <div class="upload-notes"><p class="format-note">JPG, JPEG, PNG, WEBP ou BMP | Ate 100 MB | 50 MP</p><p class="privacy-note">A análise principal é local no servidor EKTHETO. A imagem não é enviada ao fornecedor do modelo nem guardada pela EKTHETO.</p></div>
      ${resultHtml}
      ${renderVideoAnalysis()}
      ${renderAudioAnalysis()}
      ${renderImageLinkAnalysis()}
      ${renderTools()}
    </section>`;
  bindUpload();
  bindImageLinkAnalysis();
  document.querySelector("#image-form").addEventListener("submit", analyzeSelectedImage);
}

function renderGeminiAssessment(result) {
  if (!result) return "";
  if (result.estado === "erro") {
    const messages = {
      gemini_not_configured: "Gemini não configurado. Adiciona a chave no servidor.",
      gemini_model_not_configured: "Modelo Gemini não disponível.",
      gemini_credentials_invalid: "Credenciais Gemini inválidas.",
      gemini_rate_limit: "Limite Gemini atingido. Tenta novamente mais tarde.",
      gemini_model_unavailable: "Modelo Gemini não disponível.",
      gemini_timeout: "Gemini demorou demasiado a responder.",
      gemini_unavailable: "Gemini temporariamente indisponível.",
      gemini_upstream_error: "Gemini temporariamente indisponível.",
      gemini_response_blocked: "Gemini devolveu uma resposta inválida.",
      gemini_invalid_response: "Gemini devolveu uma resposta inválida.",
      gemini_invalid_image: "Não foi possível concluir a análise complementar.",
    };
    return `<article class="info-card gemini-assessment"><h2>Análise complementar do Gemini</h2><p>${messages[result.codigo] || "Não foi possível concluir a análise complementar."}</p></article>`;
  }

  const assessment = result.avaliacao;
  if (result.estado !== "ok" || !assessment) return "";
  const renderList = (title, items) => {
    if (!Array.isArray(items) || items.length === 0) return "";
    return `<section class="gemini-list"><h3>${title}</h3><ul>${items.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul></section>`;
  };
  return `
    <article class="info-card gemini-assessment">
      <h2>Análise complementar do Gemini</h2>
      <h3>Descrição visual</h3><p>${escapeHtml(assessment.descricao)}</p>
      ${renderList("Texto visível", assessment.texto_visivel)}
      ${renderList("Pistas observadas", assessment.pistas_visuais)}
      ${renderList("Hipóteses para verificar", assessment.hipoteses)}
      ${renderList("Verificações sugeridas", assessment.verificacoes_sugeridas)}
      <h3>Limitações</h3><p>${escapeHtml(assessment.limitacoes)}</p>
      <p class="gemini-disclaimer">A análise do Gemini pode conter erros e não confirma autenticidade.</p>
    </article>`;
}

function renderImageMetadata(metadata, provenance) {
  if (provenance) return renderProvenanceReport(provenance);
  if (!metadata || typeof metadata !== "object") metadata = {};
  const fields = [
    ["Fabricante", metadata.camera_make],
    ["Modelo", metadata.camera_model],
    ["Software", metadata.software],
    ["Data de captura", metadata.captured_at],
  ].filter(([, value]) => typeof value === "string" && value.trim());
  if (metadata.gps_data_present) {
    fields.push(["GPS", "A imagem inclui dados de GPS; as coordenadas não são apresentadas."]);
  }
  if (!fields.length) {
    return `<article class="info-card image-metadata"><h2>Metadados da imagem</h2><p>Sem metadados EXIF de câmara, data ou GPS neste ficheiro.</p><p>Metadados podem ser removidos ou alterados. A ausência deles não prova que uma imagem foi gerada por IA.</p></article>`;
  }
  return `
    <article class="info-card image-metadata">
      <h2>Metadados da imagem</h2>
      <dl>${fields.map(([label, value]) => `<div><dt>${escapeHtml(label)}</dt><dd>${escapeHtml(value)}</dd></div>`).join("")}</dl>
      <h3>Como avaliar metadados</h3><p>Metadados podem ser removidos ou alterados. A presença deles também não confirma que a imagem seja original.</p>
    </article>`;
}

function renderHistory() {
  const items = getHistory();
  const list = items.length ? items.map((item) => {
    const date = new Date(item.createdAt).toLocaleString(getDateLocale());
    if (item.kind === "site-link" || item.kind === "news-search") {
      const kindLabel = item.kind === "site-link" ? "Ligação analisada" : "Pesquisa de notícias";
      return `<div class="history-item"><span><strong>${escapeHtml(item.name)}</strong><small>${kindLabel} · ${escapeHtml(item.summary || "")}</small><small>${date}</small></span></div>`;
    }
    return `<button class="history-item" type="button" data-route="resultado-${item.id}">
      <span><strong>${escapeHtml(item.name)}</strong><small>${date}</small></span>
      <span class="history-result">${Math.round(item.score * 100)}%</span>
    </button>`;
  }).join("") : '<p class="empty-state">Ainda não fizeste nenhuma pesquisa nesta sessão.</p>';
  pageContent.innerHTML = `
    <section class="page">
      ${pageHeading("Histórico")}
      <p class="page-intro">As verificações feitas nesta sessão.</p>
      <div class="history-list">${list}</div>
      <button class="primary-button page-action" type="button" data-route="limpar-historico">Limpar histórico</button>
      <button class="secondary-button page-action" type="button" data-route="analisar">Voltar para Analisar imagem</button>
    </section>`;
}

function renderDeleteHistory() {
  pageContent.innerHTML = `
    <section class="page">
      ${pageHeading("Limpar histórico?", "historico", "Voltar para o histórico")}
      <p class="page-intro">Queres apagar todo o histórico desta sessão?</p>
      <article class="info-card"><h2>O que vai apagar</h2><p>As verificações e os resultados guardados nesta sessão.</p></article>
      <article class="info-card"><h2>O que não apaga</h2><p>As imagens originais não são guardadas pela Ektheto.</p></article>
      <div class="button-stack">
        <button class="secondary-button" type="button" data-route="historico">Cancelar</button>
        <button class="primary-button" type="button" data-action="clear-history">Sim, limpar histórico</button>
      </div>
    </section>`;
}

function renderWhy(result) {
  const score = result ? Math.round(result.score * 100) : null;
  const deepfake = result?.deepfakeScore == null ? null : Math.round(result.deepfakeScore * 100);
  const conjunction = { Português: "e", English: "and", Español: "y" }[getLanguage()];
  pageContent.innerHTML = `
    <section class="page">
      ${pageHeading("Como foi feita a pesquisa", "resultado-" + (result?.id || ""), "Voltar para o resultado")}
      <p class="page-intro">O que vimos na imagem antes de dar o resultado.</p>
      <article class="info-card"><h2>O que a Ektheto viu</h2><p>${score == null
    ? "Seleciona uma imagem e faz a análise para ver os resultados."
    : `<span>Resultado</span> ${score}% <span>geração por IA</span>${deepfake == null ? "." : ` <span>${conjunction}</span> ${deepfake}% <span>manipulação facial</span>.`}`}</p></article>
      <article class="info-card"><h2>Porque isto acontece</h2><p>Um sinal sozinho pode enganar. O resultado é uma estimativa do modelo e deve ser interpretado com cuidado.</p></article>
      <article class="info-card"><h2>O que isto não prova</h2><p>Não é uma prova. Pode haver falsos positivos. Confirma sempre com a fonte original.</p></article>
      <div class="detail-links">
        <button class="secondary-button" type="button" data-route="porque-teste">Teste - Porquê?</button>
        <button class="secondary-button" type="button" data-route="porque-pele">Pele - Porquê?</button>
        <button class="secondary-button" type="button" data-route="porque-luz">Luz - Porquê?</button>
        <button class="secondary-button" type="button" data-route="porque-fundo">Fundo - Porquê?</button>
      </div>
      <p class="touch-hint">Toca em Voltar para ver os outros itens.</p>
      <button class="primary-button page-action" type="button" data-route="resultado-${result?.id || ""}">Voltar para a pesquisa</button>
    </section>`;
}

function renderWhyDetail(topic) {
  const content = {
    teste: {
      title: "Teste - Porquê?",
      intro: "Porque o teste completo cruza vários sinais antes de dar o resultado.",
      viewed: "O resultado combina os indicadores fornecidos pelo modelo de análise.",
      why: "Um sinal sozinho pode enganar. Em conjunto, os indicadores ajudam a avaliar padrões da imagem.",
    },
    pele: {
      title: "Pele - Porquê?",
      intro: "A pele pode mostrar padrões que ajudam a interpretar uma imagem.",
      viewed: "O modelo devolve uma estimativa geral; não mede a pele de forma isolada.",
      why: "Textura, contornos e pequenos detalhes podem parecer diferentes em imagens sintetizadas ou comprimidas.",
    },
    luz: {
      title: "Luz - Porquê?",
      intro: "A luz ajuda a perceber como os elementos da imagem se relacionam.",
      viewed: "A análise não fornece uma medição isolada da luz.",
      why: "Sombras e reflexos podem dar contexto, mas também mudam com edição, câmara e compressão.",
    },
    fundo: {
      title: "Fundo - Porquê?",
      intro: "O fundo também pode conter pistas importantes.",
      viewed: "A análise não fornece uma pontuação isolada para o fundo.",
      why: "Padrões e objetos ao fundo podem parecer inconsistentes, mas isso não confirma por si só que uma imagem foi gerada por IA.",
    },
  }[topic];
  pageContent.innerHTML = `
    <section class="page">
      ${pageHeading(content.title, "porque-" + (getHistory()[0]?.id || ""), "Voltar para a pesquisa")}
      <p class="page-intro">${content.intro}</p>
      <article class="info-card"><h2>O que a Ektheto viu</h2><p>${content.viewed}</p></article>
      <article class="info-card"><h2>Porque isto acontece</h2><p>${content.why}</p></article>
      <article class="info-card"><h2>O que isto não prova</h2><p>É uma estimativa, não uma prova. Confirma sempre com a fonte original.</p></article>
      <p class="touch-hint">Toca em Voltar para ver os outros itens.</p>
      <button class="primary-button page-action" type="button" data-route="porque-${getHistory()[0]?.id || ""}">Voltar para a pesquisa</button>
    </section>`;
}

function renderResult(id) {
  const result = getHistory().find((item) => item.id === id);
  if (!result) {
    pageContent.innerHTML = `<section class="page">${pageHeading("Resultado")}<p class="empty-state">Este resultado já não está disponível nesta sessão.</p><button class="primary-button page-action" data-route="analisar">Voltar para Analisar imagem</button></section>`;
    return;
  }
  pageContent.innerHTML = `
    <section class="page">
      ${pageHeading("Resultado da pesquisa", "analisar", "Voltar para a pesquisa")}
      <p class="page-intro">${escapeHtml(result.name)}</p>
      ${renderAnalysisSummary(result)}
      ${renderImageMetadata(result.metadata, result.provenance)}
      ${renderGeminiAssessment(result.gemini)}
      <button class="primary-button page-action" type="button" data-route="porque-${result.id}">Como foi feita a pesquisa</button>
    </section>`;
}

function renderBusinessPage() {
  pageContent.innerHTML = `
    <section class="page business-page">
      <span class="business-kicker">EKTHETO INTELLIGENCE · MODELO DE NEGÓCIO</span>
      <h1>Um milhão de pessoas. Sem cobrar a maioria.</h1>
      <p class="page-intro">A EKTHETO pode ser gratuita para o público e gerar receita com organizações que precisam de verificação em escala. Um milhão de utilizadores é uma meta de alcance, não uma previsão de lucro.</p>
      <article class="business-growth-card"><span class="business-kicker">CRESCIMENTO GRATUITO</span><h2>Utilidade diária que as pessoas partilham</h2><ol><li>Verificação básica gratuita e sem barreiras.</li><li>Partilha de um cartão curto com fontes e limitações.</li><li>Links de verificação incorporáveis em sites e grupos.</li><li>Parcerias com redações, universidades, organizações civis e plataformas.</li><li>Programa de referências com convites voluntários, sem importar contactos.</li></ol><p>Meta de produto: tornar cada resultado útil para quem recebe a mensagem, mesmo sem instalar a app.</p></article>
      <div class="business-model-note"><strong>O que pode significar “1 milhão”?</strong><span>Utilizadores · receita · lucro são métricas diferentes. Só falamos em lucro depois de medir receita menos custos de IA, infraestrutura, equipa e aquisição.</span></div>
      <div class="business-revenue-grid">
        <article class="business-revenue-card"><span>01 · B2B</span><h2>API e integrações</h2><p>Empresas e plataformas pagam por chamadas, disponibilidade e ferramentas integradas. O uso público básico continua grátis.</p><strong>Potencial de escala · depende do custo por análise</strong></article>
        <article class="business-revenue-card"><span>02 · ORGANIZAÇÕES</span><h2>Licenças de equipa</h2><p>Redações, universidades e organizações contratam pesquisa, colaboração e relatórios com fontes.</p><strong>Receita contratual</strong></article>
        <article class="business-revenue-card"><span>03 · APOIO</span><h2>Patrocínios transparentes</h2><p>Financiamento de educação mediática e acesso público, com patrocinador identificado e sem influência nos resultados.</p><strong>Gratuito para quem usa</strong></article>
      </div>
      <article class="business-principle"><span class="business-kicker">REGRA DE CONFIANÇA</span><h2>Verificação não está à venda.</h2><p>Não vendemos dados pessoais nem posições nos resultados. Pagamento não altera vereditos, consenso ou destaque editorial. Publicidade, se existir, será identificada e separada.</p></article>
      <section class="business-scenario"><h2>Como avaliar a meta de 1 milhão</h2><p>Sem dados reais, qualquer número de lucro seria inventado. Acompanhar mensalmente:</p><div><span>Utilizadores ativos</span><strong>Alcance e retenção</strong></div><div><span>Partilhas por verificação</span><strong>Crescimento orgânico</strong></div><div><span>Custo médio por análise</span><strong>Viabilidade do gratuito</strong></div><div><span>Organizações e chamadas de API pagas</span><strong>Receita</strong></div><div><span>Receita menos custos totais</span><strong>Lucro</strong></div></section>
      <div class="business-readiness"><h2>Preparação comercial</h2><div><span>API para parceiros</span><strong>Base criada</strong></div><div><span>Feed de notícias e pesquisa</span><strong>Em funcionamento conforme fornecedores</strong></div><div><span>PostgreSQL persistente e tarefa agendada</span><strong>A configurar</strong></div><div><span>Pagamentos, planos e limites por cliente</span><strong>A implementar</strong></div><div><span>Auditoria independente e níveis de serviço</span><strong>Antes de vender em escala</strong></div></div>
      <a class="business-api-link" href="${escapeHtml(apiUrl("/api/docs"))}" target="_blank" rel="noopener noreferrer">Ver documentação da API <span aria-hidden="true">?</span></a>
      <p class="news-privacy-note">Este ecrã apresenta uma proposta de negócio. Ainda não cobra pagamentos nem vende relatórios.</p>
    </section>`;
}

async function renderNewsPage(loadFeed = true) {
  try {
    const response = await fetch(apiUrl("/api/news/config"));
    if (response.ok) {
      const config = await response.json();
      NEWS_AUTO_REFRESH_MS = 10 * 60 * 1000;
    }
  } catch { /* Keep safe local refresh defaults if the API is offline. */ }
  const notices = readPersistentList(NEWS_NOTIFICATIONS_KEY);
  const notificationsSupported = "Notification" in window;
  const notificationsEnabled = safeStorageGet(localStorage, NEWS_ALERTS_ENABLED_KEY) === "true" && notificationsSupported && Notification.permission === "granted";
  const videos = readSessionList(VIDEO_LINKS_KEY);
  if (loadFeed) {
    queueMicrotask(() => runNewsSearch(NEWS_TOPIC_QUERIES.security[SEARCH_LANGUAGE_CODES[getLanguage()] || "pt"], "ao", true));
    if (!newsAutoRefreshTimer) {
      newsAutoRefreshTimer = window.setInterval(() => {
        if (currentRoute === "noticias" && document.visibilityState === "visible") {
          runNewsSearch(NEWS_TOPIC_QUERIES.security[SEARCH_LANGUAGE_CODES[getLanguage()] || "pt"], pageContent.querySelector("#news-hub-country")?.value || "ao");
        }
      }, NEWS_AUTO_REFRESH_MS);
    }
  }
  pageContent.innerHTML = `
    <section class="page news-hub-page">
      ${pageHeading("Notícias, alertas e vídeos")}
      <p class="page-intro">As notícias do momento, reunidas com ligação à publicação original.</p>
      <nav class="news-section-nav" aria-label="Secoes de noticias">
        <button type="button" class="is-active" data-market-topic="security" data-market-query="ciberseguranca OR phishing OR ransomware OR fraude online OR roubo de identidade OR hackathon" aria-current="page">Seguranca digital</button>
        <button type="button" data-market-topic="cybersecurity" data-market-query="cybersecurity OR phishing OR ransomware OR cybercrime OR digital security">Ciberseguranca</button>
        <button type="button" data-market-topic="onlinefraud" data-market-query="online fraud OR internet scams OR identity theft OR phishing">Fraudes e roubos online</button>
        <button type="button" data-market-topic="hackathons" data-market-query="hackathon ciberseguranca tecnologia">Hackathons</button>
        <button type="button" data-market-topic="technology" data-market-query="inteligencia artificial tecnologia seguranca digital">Tecnologia e IA</button>
        <button type="button" data-market-country="world">Internacional</button>
        <div class="news-more">
          <button type="button" class="news-more-trigger" data-news-more aria-expanded="false" aria-haspopup="true">Mais <span aria-hidden="true">&#9662;</span></button>
          <div class="news-more-menu" role="menu" hidden>
            <button type="button" role="menuitem" data-news-tab="activity">Atividade <span class="news-tab-count">${notices.length}</span></button>
            <button type="button" role="menuitem" data-news-tab="intel">Radar de seguran\u00e7a digital</button>
            <button type="button" role="menuitem" data-news-tab="videos">V\u00eddeos <span class="news-tab-count">${videos.length}</span></button>
            <button type="button" role="menuitem" data-route="analisar">Verificar uma imagem</button>
            <button type="button" role="menuitem" data-route="tutorial">Tutorial EKTHETO</button>
          </div>
        </div>
      </nav>
      <section class="news-hub-panel" data-news-panel="news">
        <header class="news-edition-heading"><div><span class="market-radar-kicker">EKTHETO · REDAÇÃO DIGITAL</span><h2>Seguran\u00e7a digital e tecnologia</h2></div><div class="news-edition-actions"><span class="news-edition-updated" id="market-refresh-time">A atualizar</span><button class="secondary-button" type="button" data-action="refresh-news">Atualizar</button></div></header>
        <p id="news-hub-status" class="news-hub-status" role="status" aria-live="polite"></p>
        <div id="news-hub-results" class="news-hub-results"><p class="news-loading-placeholder"><span class="news-loading-pulse" aria-hidden="true"></span>A carregar as notícias mais recentes...</p></div>
        <form class="news-search-form" id="news-hub-search">
          <label for="news-hub-query">Pesquisar not\u00edcias</label>
          <div class="news-search-row"><input id="news-hub-query" name="query" type="search" maxlength="200" minlength="2" value="${escapeHtml(NEWS_TOPIC_QUERIES.security[SEARCH_LANGUAGE_CODES[getLanguage()] || "pt"])}" placeholder="Ex.: ciberseguranca e fraudes online" required><button class="primary-button" type="submit">Pesquisar</button></div>
          <label for="news-hub-country">País</label><select id="news-hub-country" name="country"><option value="ao">Angola</option><option value="br">Brasil</option><option value="pt">Portugal</option><option value="world">Internacional</option></select>
        </form>
        <article id="news-ai-panel" class="news-ai-action news-ai-panel" aria-labelledby="news-ai-title">
          <div class="news-ai-card-heading"><span>IA DA EKTHETO</span><strong id="news-ai-title">Análise das notícias</strong></div>
          <div id="news-ai-insight" aria-live="polite"><p class="news-ai-loading">A aguardar notícias para iniciar a análise…</p></div>
          <button id="news-ai-button" class="secondary-button" type="button" data-action="analyze-news-ai" disabled>A aguardar notícias</button>
          <p>A IA usa as manchetes atuais para contextualizar a resposta; cada notícia atualiza o contexto, não os pesos do modelo. A síntese n?o confirma factos; abre a fonte original.</p>
        </article>
      </section>
      <section class="news-hub-panel" data-news-panel="intel" hidden>
        <div class="intel-dashboard">
          <header class="intel-dashboard-heading">
            <div><span class="intel-kicker">EKTHETO INTELLIGENCE / RADAR DIGITAL</span><h2>Radar de seguran\u00e7a digital</h2><p>Not\u00edcias atuais de fontes p\u00fablicas. Abre a fonte original para confirmar cada informa\u00e7\u00e3o.</p></div>
            <span class="intel-live-state"><i aria-hidden="true"></i><span id="intel-feed-status">A aguardar fontes</span></span>
          </header>
          <nav class="intel-filters" aria-label="Categorias do radar">
            <button type="button" class="is-active" data-intel-topic="all">Mais recentes</button>
            <button type="button" data-intel-topic="cybersecurity">Ciberseguran\u00e7a</button>
            <button type="button" data-intel-topic="technology">Tecnologia e IA</button>
            <button type="button" data-intel-topic="quantum">Tecnologia qu\u00e2ntica</button>
            <button type="button" data-intel-topic="hackathons">Hackathons</button>
          </nav>
          <div id="intel-results" class="intel-results"><p class="intel-empty">A carregar not\u00edcias de fontes p\u00fablicas...</p></div>
          <p class="intel-disclaimer">Este radar n\u00e3o declara alertas verificados pela EKTHETO. S\u00e3o manchetes de terceiros; avalia a fonte, a data e o contexto antes de agir.</p>
        </div>
      </section>
      <section class="news-hub-panel" data-news-panel="activity" hidden>
        <h2>Atividade recente</h2>
        <div class="news-alert-create"><div><strong>Alertas de notícias</strong><p id="news-notification-status" aria-live="polite">${notificationsEnabled ? "Ativos enquanto a app estiver aberta." : notificationsSupported ? "Recebe um aviso quando a pesquisa encontrar notícias novas." : "Este navegador não suporta notificações."}</p></div><button class="secondary-button" type="button" data-action="toggle-news-notifications" ${notificationsSupported ? "" : "disabled"}>${notificationsEnabled ? "Desativar alertas" : "Ativar alertas"}</button></div>
        <div class="news-notification-list">${notices.length ? notices.map((item) => `<article class="news-notification"><span class="notification-dot" aria-hidden="true"></span><div><strong>${escapeHtml(item.title || item.query || "Novas notícias")}</strong><p>${escapeHtml(item.source || "Pesquisa de notícias")} · ${escapeHtml(item.time || "")}</p></div></article>`).join("") : '<p class="empty-state">Ainda não há notificações. Ativa os alertas e mantém a app aberta para receber avisos de novas notícias.</p>'}</div>
      </section>
      <section class="news-hub-panel" data-news-panel="videos" hidden>
        <h2>Vídeos para verificar</h2>
        <p class="news-panel-note">Organiza ligações de vídeo para investigação. A EKTHETO ainda não analisa ficheiros de vídeo nem confirma a origem de um vídeo.</p>
        <form class="video-link-form" id="video-link-form"><label for="video-link-input">Ligação pública do vídeo</label><div class="news-search-row"><input id="video-link-input" name="videoUrl" type="url" inputmode="url" placeholder="https://…" required><button class="primary-button" type="submit">Guardar</button></div></form>
        <div class="video-reference-list">${videos.length ? videos.map((item, index) => `<article class="video-reference"><span class="video-play-icon" aria-hidden="true">?</span><div><strong>${escapeHtml(item.host)}</strong><a href="${escapeHtml(item.url)}" target="_blank" rel="noopener noreferrer">Abrir vídeo na fonte</a><small>Guardado nesta sessão</small></div><button type="button" class="video-remove" data-action="remove-video" data-video-index="${index}" aria-label="Remover ligação">×</button></article>`).join("") : '<p class="empty-state">Ainda não há ligações guardadas.</p>'}</div>
      </section>
      <p class="news-privacy-note">A pesquisa consulta feeds RSS publicos de varias redacoes e o Google News. Cada manchete conserva o link da fonte original; as listas desta pagina ficam no armazenamento temporario da sessao.</p>
    </section>`;
}

function renderIntelFeed(payload) {
  const entries = Object.entries(payload?.provedores || {});
  const activeFeeds = entries.filter(([, result]) => result.estado === "ok").length;
  const allArticles = entries.flatMap(([, result]) => result.artigos || []);
  const unique = [...new Map(allArticles.map((article) => [article.url, article])).values()]
    .sort((left, right) => newsDateTimestamp(right.data_publicacao) - newsDateTimestamp(left.data_publicacao));
  const status = pageContent.querySelector("#intel-feed-status");
  const language = getLanguage();
  const statusText = language === "English"
    ? `${unique.length} headlines · ${activeFeeds} active sources`
    : language === "Espa\u00f1ol"
      ? `${unique.length} titulares · ${activeFeeds} fuentes activas`
      : `${unique.length} manchetes · ${activeFeeds} fontes ativas`;
  if (status) status.textContent = statusText;
  if (!unique.length) return '<p class="intel-empty">Sem manchetes correspondentes nas fontes consultadas. Experimenta outra categoria ou pesquisa.</p>';
  return unique.slice(0, 30).map((article) => `
    <article class="intel-story">
      <div class="intel-story-meta"><span>NOT\u00cdCIA / ${escapeHtml(article.fonte || "Fonte p\u00fablica")}</span><time>${escapeHtml(formatNewsDate(article.data_publicacao))}</time></div>
      <h3><a href="${escapeHtml(article.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(article.titulo)}</a></h3>
      ${article.description ? `<p>${escapeHtml(article.description)}</p>` : ""}
      <a class="intel-source-link" href="${escapeHtml(article.url)}" target="_blank" rel="noopener noreferrer">Abrir fonte original <span aria-hidden="true">\u2197</span></a>
    </article>`).join("");
}

function showNewsPanel(panelName) {
  pageContent.querySelectorAll("[data-news-panel]").forEach((panel) => {
    panel.hidden = panel.dataset.newsPanel !== panelName;
  });
}

function closeNewsMoreMenu() {
  const trigger = pageContent.querySelector("[data-news-more]");
  const menu = pageContent.querySelector(".news-more-menu");
  if (trigger) trigger.setAttribute("aria-expanded", "false");
  if (menu) menu.hidden = true;
}

function activateNewsCategory(button) {
  pageContent.querySelectorAll(".news-section-nav [data-market-latest], .news-section-nav [data-market-query], .news-section-nav [data-market-topic], .news-section-nav [data-market-country]").forEach((item) => {
    const active = item === button;
    item.classList.toggle("is-active", active);
    if (active) item.setAttribute("aria-current", "page");
    else item.removeAttribute("aria-current");
  });
}

function renderNewsSearchResults(payload) {
  const entries = Object.entries(payload.provedores || {});
  const names = { euronews: "Euronews Portugal", bbc_world: "BBC News Mundo", un_news_pt: "ONU News Portugues", africanews: "Africanews", le_monde_africa: "Le Monde Africa", npr: "NPR News", google_news_rss: "Google Noticias Angola e fontes locais", cache: "Cache EKTHETO" };
  const articles = entries.flatMap(([provider, result]) => (result.artigos || []).map((article) => ({ ...article, provider: names[provider] || provider })));
  const sortedArticles = [...new Map(articles.map((article) => [article.url, article])).values()]
    .sort((left, right) => newsDateTimestamp(right.data_publicacao) - newsDateTimestamp(left.data_publicacao));
  const freshnessCutoff = Date.now() - 30 * 24 * 60 * 60 * 1000;
  const uniqueArticles = sortedArticles.filter((article) => {
    const timestamp = newsDateTimestamp(article.data_publicacao);
    return timestamp > 0 && timestamp >= freshnessCutoff && timestamp <= Date.now() + 24 * 60 * 60 * 1000;
  });
  const omittedOlderCount = sortedArticles.length - uniqueArticles.length;
  const statusCards = entries.map(([provider, result]) => {
    const label = names[provider] || provider;
    const stateLabels = { ok: "Operacional", degradado: "Degradado", erro: "Indisponivel", nao_configurado: "Nao configurado", nao_verificado: "Nao verificado" };
    const reasons = {
      indisponivel: "sem ligacao ao servico", timeout: "o servico demorou demasiado",
      limite_de_pedidos: "limite de pedidos atingido", chave_invalida: "chave rejeitada",
      servico_indisponivel: "o servico devolveu erro", resposta_invalida: "resposta fora do formato esperado",
      rss_invalido: "o feed devolveu XML invalido", feed_nao_disponivel: "o endereco devolveu uma pagina, nao um feed RSS",
      circuito_aberto: "pausa temporaria apos falhas repetidas",
    };
    const status = stateLabels[result.estado] || "Estado desconhecido";
    const reason = result.codigo ? (reasons[result.codigo] || result.codigo) : "";
    const details = [result.quantidade_artigos != null ? `${result.quantidade_artigos} artigos` : "", result.latencia_ms != null ? `${result.latencia_ms} ms` : "", result.verificado_em ? `Verificado ${escapeHtml(formatNewsDate(result.verificado_em))}` : "", result.ultima_resposta_bem_sucedida ? `Ultimo sucesso ${escapeHtml(formatNewsDate(result.ultima_resposta_bem_sucedida))}` : ""].filter(Boolean).join(" | ");
    return `<span class="provider-status"><strong>${escapeHtml(label)}</strong>${escapeHtml(status)}${reason ? `<small>${escapeHtml(reason)}</small>` : ""}${details ? `<small>${details}</small>` : ""}</span>`;
  }).join("");
  const lead = uniqueArticles[0];
  const leadLabel = payload.tema?.toLowerCase() === "latest" ? "DESTAQUE" : `RELACIONADA · ${escapeHtml(payload.tema || "pesquisa")}`;
  const leadCard = lead ? `<article class="news-lead-story">${newsArticleMedia(lead)}<span class="news-story-source">${leadLabel} ? ${escapeHtml(lead.fonte)} ? ${escapeHtml(lead.provider)} ? ${escapeHtml(formatNewsDate(lead.data_publicacao))}</span><h3><a href="${escapeHtml(lead.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(lead.titulo)}</a></h3><span class="story-caveat">Abre a fonte original para ler a reportagem completa.</span></article>` : '<p class="empty-state">Nao foram encontradas noticias para esta pesquisa nas fontes consultadas. Tenta outras palavras.</p>';
  const articleCards = uniqueArticles.slice(1).map((article) => `<article class="news-story-card">${newsArticleMedia(article)}<span class="news-story-source">${escapeHtml(article.fonte)} ? ${escapeHtml(article.provider)} ? ${escapeHtml(formatNewsDate(article.data_publicacao))}</span><h3><a href="${escapeHtml(article.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(article.titulo)}</a></h3><span class="story-caveat">Abre a fonte original para ler a reportagem completa.</span></article>`).join("");
  const noResultsProviders = entries.map(([, result]) => result);
  const noResultsReason = !uniqueArticles.length && omittedOlderCount
    ? `As fontes devolveram ${omittedOlderCount} notícia(s) antiga(s) ou sem data verificável. A EKTHETO mostra notícias dos últimos 30 dias; tenta novamente mais tarde ou ajusta a pesquisa.`
    : !uniqueArticles.length && noResultsProviders.every((provider) => provider.estado === "nao_configurado")
    ? "Ainda não há fornecedores de notícias configurados."
    : !uniqueArticles.length && !noResultsProviders.some((provider) => provider.estado === "ok")
      ? "As fontes não responderam. Tenta novamente mais tarde."
      : "Não foram encontradas notícias para esta pesquisa. Tenta outras palavras.";
  const emptyMessage = !uniqueArticles.length ? `<p class="news-empty-message">${noResultsReason}</p>` : "";
  const matchNote = uniqueArticles.length && payload.tema?.toLowerCase() !== "latest" ? `<p class="news-search-match-note">A pesquisa encontrou ${uniqueArticles.length} resultado(s) dos últimos 30 dias com correspondência parcial a «${escapeHtml(payload.tema)}».</p>` : "";
  return `<p class="news-result-count">${uniqueArticles.length ? `${uniqueArticles.length} notícia(s) ${payload.tema?.toLowerCase() === "latest" ? "recentes" : "relacionadas"}` : "Notícias"}</p>${matchNote}${uniqueArticles.length ? `${leadCard}${articleCards ? `<h3 class="news-related-heading">${payload.tema?.toLowerCase() === "latest" ? "Mais notícias" : "Outras notícias relacionadas"}</h3><div class="news-story-list">${articleCards}</div>` : ""}` : emptyMessage}<details class="news-provider-details" ${uniqueArticles.length ? "" : "open"}><summary>Estado das fontes de notícias</summary><div class="news-provider-statuses">${statusCards}</div><button class="secondary-button" type="button" data-action="diagnose-news">Diagnosticar ligacao das fontes</button><div class="news-diagnostic-results" aria-live="polite"></div></details>`;
}

function newsDateTimestamp(value) {
  const raw = String(value || "");
  const match = raw.match(/^(\d{4})(\d{2})(\d{2})T?(\d{2})?(\d{2})?(\d{2})?Z?$/);
  const date = match
    ? new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3]), Number(match[4] || 0), Number(match[5] || 0), Number(match[6] || 0)))
    : new Date(raw);
  return Number.isNaN(date.getTime()) ? 0 : date.getTime();
}

function formatNewsDate(value) {
  const timestamp = newsDateTimestamp(value);
  return timestamp ? new Date(timestamp).toLocaleString(getDateLocale(), { dateStyle: "short", timeStyle: "short" }) : "Data da fonte";
}

function newsArticleMedia(article) {
  let image = "";
  try {
    const imageUrl = new URL(article.imageUrl || "");
    if (["http:", "https:"].includes(imageUrl.protocol)) image = `<img class="news-story-image" src="${escapeHtml(imageUrl.href)}" alt="" loading="lazy" referrerpolicy="no-referrer">`;
  } catch { /* Optional image URL is absent or invalid. */ }
  const description = article.description ? `<p class="news-story-description">${escapeHtml(article.description)}</p>` : "";
  return `${image}${description}`;
}

function runNewsSearch(query, country = "ao", forceRefresh = false) {
  const idioma = SEARCH_LANGUAGE_CODES[getLanguage()] || "pt";
  const key = `${idioma}:${country}:${query.trim().toLowerCase()}`;
  if (!forceRefresh && newsSearchInFlight.has(key)) return newsSearchInFlight.get(key);
  const task = performNewsSearch(query, country, forceRefresh, idioma).finally(() => newsSearchInFlight.delete(key));
  newsSearchInFlight.set(key, task);
  return task;
}

async function performNewsSearch(query, country = "ao", forceRefresh = false, idioma = SEARCH_LANGUAGE_CODES[getLanguage()] || "pt") {
  const requestVersion = ++newsSearchVersion;
  const status = pageContent.querySelector("#news-hub-status");
  const results = pageContent.querySelector("#news-hub-results");
  if (!status || !results) return;
  const cacheKey = NEWS_CLIENT_CACHE_PREFIX + encodeURIComponent(`${idioma}:${country}:${query.trim().toLowerCase()}`);
  let localCache = null;
  try { localCache = JSON.parse(safeStorageGet(localStorage, cacheKey) || "null"); } catch { localCache = null; }
  if (!forceRefresh && localCache?.payload && Date.now() - localCache.savedAt < NEWS_CLIENT_CACHE_TTL_MS) {
    latestNewsPayload = localCache.payload;
    results.innerHTML = renderNewsSearchResults(localCache.payload);
    const cachedIntelResults = pageContent.querySelector("#intel-results");
    if (cachedIntelResults) cachedIntelResults.innerHTML = renderIntelFeed(localCache.payload);
    const refreshedAt = pageContent.querySelector("#market-refresh-time");
    if (refreshedAt) refreshedAt.textContent = `Guardado ${new Date(localCache.savedAt).toLocaleTimeString(getDateLocale(), { hour: "2-digit", minute: "2-digit" })}`;
    status.textContent = "A mostrar notícias guardadas enquanto verificamos atualizações.";
    const aiButton = pageContent.querySelector("#news-ai-button");
    const localCount = Object.values(localCache.payload.provedores || {}).reduce((sum, provider) => sum + (provider.artigos || []).length, 0);
    if (aiButton && localCount) { aiButton.disabled = false; aiButton.textContent = "Atualizar análise EKTHETO"; }
    // Always validate cached headlines against the server when opening the page.
    // A recent browser cache must not prevent the first news refresh.
  }
  latestNewsPayload = localCache?.payload || null;
  const aiButton = pageContent.querySelector("#news-ai-button");
  const aiOutput = pageContent.querySelector("#news-ai-insight");
  if (aiButton) { aiButton.disabled = true; aiButton.textContent = "A aguardar notícias"; }
  if (aiOutput) aiOutput.innerHTML = '<p class="news-ai-loading">A consultar notícias para iniciar a análise…</p>';
  status.textContent = localCache?.payload ? "A atualizar noticias guardadas..." : "A consultar fontes de noticias...";
  if (!localCache?.payload) results.innerHTML = '<p class="news-loading-placeholder"><span class="news-loading-pulse" aria-hidden="true"></span>A procurar noticias recentes em varias fontes...</p>';
  try {
    const endpoint = apiUrl("/api/news/search");
    const headers = { "Content-Type": "application/json" };
    // Keep the request inside the strictest supported API schema; some local
    // and older production workers still cap this field at five articles.
    const requestData = { tema: query.slice(0, 200), pais: country, idioma, limite: 10, force_refresh: forceRefresh };
    const compatibleData = { ...requestData };
    let response;
    let payload;
    for (let attempt = 0; attempt < 3; attempt += 1) {
      response = await fetch(endpoint, { method: "POST", headers, body: JSON.stringify(compatibleData), signal: AbortSignal.timeout(20000) });
      payload = await response.json();
      if (response.status !== 422 || !Array.isArray(payload.detail)) break;
      const limitError = payload.detail.find((item) => item.loc?.at(-1) === "limite" && ["less_than_equal", "greater_than_equal"].includes(item.type));
      const allowedMax = Number(limitError?.ctx?.le);
      if (limitError && Number.isFinite(allowedMax) && compatibleData.limite > allowedMax) {
        compatibleData.limite = allowedMax;
        continue;
      }
      if (limitError && Number.isFinite(Number(limitError.ctx?.ge)) && compatibleData.limite < Number(limitError.ctx.ge)) {
        compatibleData.limite = Number(limitError.ctx.ge);
        continue;
      }
      const unsupported = payload.detail.find((item) => item.type === "extra_forbidden")?.loc?.at(-1);
      if (!["force_refresh", "idioma"].includes(unsupported) || !(unsupported in compatibleData)) break;
      delete compatibleData[unsupported];
    }
    if (!response.ok) {
      const validationMessage = Array.isArray(payload.detail)
        ? payload.detail.map((item) => item?.msg).filter(Boolean).join("; ")
        : typeof payload.detail === "string" ? payload.detail : "";
      throw new Error(validationMessage || "news_search_error");
    }
    if (requestVersion !== newsSearchVersion || !results.isConnected) return;
    latestNewsPayload = payload;
    safeStorageSet(localStorage, cacheKey, JSON.stringify({ savedAt: Date.now(), payload }));
    results.innerHTML = renderNewsSearchResults(payload);
    const intelResults = pageContent.querySelector("#intel-results");
    if (intelResults) intelResults.innerHTML = renderIntelFeed(payload);
    const refreshTime = pageContent.querySelector("#market-refresh-time");
    if (refreshTime) refreshTime.textContent = `Consultado às ${new Date().toLocaleTimeString(getDateLocale(), { hour: "2-digit", minute: "2-digit" })}`;
    const allArticles = Object.values(payload.provedores || {}).flatMap((provider) => provider.artigos || []);
    const count = new Set(allArticles.map((article) => article.url)).size;
    addHistoryActivity("news-search", query, `${count} notícia(s) encontradas`);
    notifyNewArticles([...new Map(allArticles.map((article) => [article.url, article])).values()], query, cacheKey);
    if (aiButton && aiOutput) {
      if (count) {
        aiButton.disabled = false;
        aiButton.textContent = "Atualizar análise EKTHETO";
        aiOutput.innerHTML = '<p class="news-ai-loading">A iniciar a análise das notícias recebidas…</p>';
        void analyzeCurrentNews(aiButton);
      } else {
        const providers = Object.values(payload.provedores || {});
        const ready = providers.some((provider) => provider.estado !== "nao_configurado");
        const failed = providers.length > 0 && providers.every((provider) => provider.estado === "erro" || provider.estado === "nao_configurado");
        const note = failed && ready ? "As fontes de notícias estão indisponíveis neste momento." : !ready ? "Ainda não há fornecedores de notícias configurados." : "Nenhuma manchete correspondeu a esta pesquisa.";
        aiOutput.innerHTML = `<p class="news-ai-loading">${note} A IA precisa de manchetes com fontes para responder com segurança. Tenta novamente mais tarde ou pesquisa outro tema.</p>`;
      }
    }
    if (count) status.textContent = "Pesquisa concluída. Abre um título para consultar a reportagem na fonte.";
    else if (Object.values(payload.provedores || {}).some((provider) => provider.estado === "ok")) status.textContent = "Pesquisa concluída; não foram encontradas notícias para este tema.";
    else status.textContent = "As fontes de notícias estão temporariamente indisponíveis. Usa Atualizar para tentar de novo; o estado de cada fonte aparece abaixo.";
  } catch (error) {
    if (requestVersion !== newsSearchVersion || !status.isConnected) return;
    console.error("Could not search news.", error);
    const apiUnavailable = error?.name === "TypeError" || error?.name === "AbortError" || error?.name === "TimeoutError";
    const detail = Array.isArray(error.message)
      ? error.message.map((item) => item?.msg || item?.message || "").filter(Boolean).join("; ")
      : typeof error.message === "string" ? error.message : "";
    status.textContent = apiUnavailable
      ? "Não foi possível atualizar as notícias. Tenta novamente."
      : detail && !/[{}\[\]]/.test(detail)
        ? `A consulta às notícias falhou: ${detail}`
        : "A consulta às notícias falhou. Tenta novamente.";
    if (localCache?.payload) results.innerHTML = renderNewsSearchResults(localCache.payload);
    else results.innerHTML = '<p class="news-empty-message">Não foi possível obter notícias agora. Usa Atualizar para tentar de novo.</p>';
    if (aiOutput) aiOutput.innerHTML = '<p class="news-ai-loading">O serviço de notícias não respondeu. A IA da EKTHETO fica à espera de manchetes para analisar.</p>';
  }
}

async function analyzeCurrentNews(button) {
  const payload = latestNewsPayload;
  const output = pageContent.querySelector("#news-ai-insight");
  if (!payload || !output) return;
  const articles = Object.values(payload.provedores || {}).flatMap((provider) => provider.artigos || []);
  const unique = [...new Map(articles.map((article) => [article.url, article])).values()].slice(0, 15);
  if (!unique.length) return;
  button.disabled = true;
  button.textContent = "A sintetizar…";
  output.innerHTML = '<p class="news-ai-loading">A preparar uma síntese com base nos títulos encontrados…</p>';
  try {
    const response = await fetch(apiUrl("/api/news/insights"), {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tema: payload.tema, idioma: SEARCH_LANGUAGE_CODES[getLanguage()] || "pt", artigos: unique.map((article) => ({ titulo: article.titulo, fonte: article.fonte, data_publicacao: article.data_publicacao || null })) }),
      signal: AbortSignal.timeout(30000),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "news_insight_error");
    const insight = result.insight;
    const list = (title, values) => values?.length ? `<section><h4>${title}</h4><ul>${values.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul></section>` : "";
    const sourceLinks = unique.slice(0, 5).map((article) => `<li><a href="${escapeHtml(article.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(article.fonte)} · ${escapeHtml(article.titulo)}</a></li>`).join("");
    const answerHeading = result.contingencia ? "Resumo local de contingência" : "Resposta à pesquisa";
    const fallbackNotice = result.contingencia ? '<p class="news-ai-fallback"><strong>O modelo de IA não respondeu.</strong> Este resumo automático descreve apenas os títulos e não é uma resposta gerada por IA.</p>' : "";
    output.innerHTML = `<article class="news-ai-card"><div class="news-ai-card-heading"><span>EKTHETO INTELLIGENCE</span><strong>${answerHeading} · ${escapeHtml(result.provider)}</strong></div>${fallbackNotice}<p>${escapeHtml(insight.sintese)}</p>${list("Possíveis notícias relevantes", insight.sinais)}${list("O que falta verificar", insight.lacunas)}<section class="news-ai-sources"><h4>Fontes consultadas</h4><ul>${sourceLinks}</ul></section><p class="news-ai-limit">${escapeHtml(insight.limitacoes)} ${escapeHtml(result.nota)}</p></article>`;
  } catch (error) {
    const messages = {
      openai_not_configured: "Falta configurar a chave da OpenAI no servidor para a IA responder.",
      openai_model_unavailable: "O modelo OpenAI configurado não está disponível. Atualiza a configuração do servidor.",
      openai_credentials_invalid: "As credenciais da OpenAI são inválidas.",
      openai_rate_limit: "A OpenAI atingiu o limite de pedidos. Tenta novamente mais tarde.",
      openai_timeout: "A resposta da OpenAI demorou demasiado. Tenta novamente.",
      openai_unavailable: "O serviço da OpenAI não respondeu. Tenta novamente.",
      gemini_not_configured: "Falta configurar uma chave de IA no servidor para a EKTHETO responder.",
      gemini_model_unavailable: "O modelo Gemini configurado não está disponível. Atualiza a configuração do servidor.",
      gemini_credentials_invalid: "As credenciais do Gemini são inválidas.",
      gemini_rate_limit: "O Gemini atingiu o limite de pedidos. Tenta novamente mais tarde.",
      gemini_timeout: "A resposta do Gemini demorou demasiado. Tenta novamente.",
      gemini_unavailable: "O serviço do Gemini não respondeu. Tenta novamente.",
    };
    const message = messages[error.message] || "Não foi possível gerar a resposta da IA agora. Verifica o estado do serviço e tenta novamente.";
    output.innerHTML = `<p class="news-ai-loading">${message}</p>`;
  } finally {
    button.disabled = false;
    button.textContent = "Atualizar análise EKTHETO";
  }
}

function renderRadar() {
  pageContent.innerHTML = `
    <section class="page radar-page">
      <h1>Mapa de investigação</h1>
      <p class="radar-intro">Mapa manual para organizar visualmente uma investigação. Não rastreia links, partilhas ou pessoas.</p>
      <figure class="radar-card radar-map-card">
        <div class="radar-map-toolbar" aria-label="Controlos do mapa">
          <label class="map-tool-group" for="radar-country-color">
            <span>Cor do país</span>
            <input id="radar-country-color" type="color" value="#ef4444" aria-label="Cor para pintar um país">
          </label>
          <label class="map-tool-group" for="radar-ocean-color">
            <span>Cor do oceano</span>
            <input id="radar-ocean-color" type="color" value="#cfe8fc" aria-label="Cor do oceano">
          </label>
          <button class="map-tool-button" id="radar-map-reset" type="button">Limpar mapa</button>
          <button class="map-tool-button" id="radar-map-export" type="button">Exportar SVG</button>
        </div>
        <div class="radar-map-viewport" id="radar-map-viewport">
          <svg id="radar-world-map" class="radar-illustration radar-world-map" viewBox="0 0 600 280" role="group" aria-label="Mapa-múndi interativo. Clica ou toca num país para o colorir; usa a roda do rato para ampliar."></svg>
          <div class="radar-map-tooltip" id="radar-map-tooltip" role="status" hidden></div>
        </div>
        <p class="radar-map-message" id="radar-map-message" role="status" aria-live="polite">A carregar mapa...</p>
      </figure>
      <article class="info-card">
        <h2>Mapa manual</h2>
        <p>Clica num país para o colorir. O mapa não mostra a origem nem a circulação de imagens.</p>
      </article>
      <button class="primary-button page-action" type="button" data-route="analisar">Analisar uma imagem</button>
    </section>`;
  bindRadarMap();
}

async function bindRadarMap() {
  const mapSvg = pageContent.querySelector("#radar-world-map");
  const viewport = pageContent.querySelector("#radar-map-viewport");
  const message = pageContent.querySelector("#radar-map-message");
  if (!mapSvg || !viewport || !message) return;

  const setMessage = (text) => {
    message.textContent = text;
    message.hidden = false;
  };

  try {
    const response = await fetch("/assets/world-map.svg");
    if (!response.ok) throw new Error(`Map request failed with status ${response.status}`);

    const source = new DOMParser().parseFromString(await response.text(), "image/svg+xml");
    const sourceSvg = source.documentElement;
    if (source.querySelector("parsererror") || sourceSvg.localName !== "svg") {
      throw new Error("The world map asset is not valid SVG.");
    }

    mapSvg.setAttribute("viewBox", sourceSvg.getAttribute("viewBox") || "0 0 600 280");
    mapSvg.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    const mapContent = document.createElementNS("http://www.w3.org/2000/svg", "g");
    mapContent.id = "radar-map-content";
    for (const child of sourceSvg.childNodes) {
      mapContent.appendChild(document.importNode(child, true));
    }
    mapSvg.replaceChildren(mapContent);

    const countriesOnMap = [...mapSvg.querySelectorAll("path.country")];
    if (!countriesOnMap.length || countriesOnMap.some((country) => !country.dataset.defaultFill || !country.dataset.name)) {
      throw new Error("The world map is missing country data.");
    }

    const countryColor = pageContent.querySelector("#radar-country-color");
    const oceanColor = pageContent.querySelector("#radar-ocean-color");
    const ocean = mapSvg.querySelector("#radar-map-ocean");
    const tooltip = pageContent.querySelector("#radar-map-tooltip");
    const resetButton = pageContent.querySelector("#radar-map-reset");
    const exportButton = pageContent.querySelector("#radar-map-export");
    if (!countryColor || !oceanColor || !ocean || !tooltip || !resetButton || !exportButton) {
      throw new Error("The world map controls could not be initialized.");
    }

    message.hidden = true;
    const colorCountry = (country) => country.setAttribute("fill", countryColor.value);
    const hideTooltip = () => {
      tooltip.hidden = true;
    };
    const showTooltip = (country, clientX, clientY) => {
      const bounds = viewport.getBoundingClientRect();
      tooltip.textContent = country.dataset.name;
      tooltip.style.left = `${Math.max(4, clientX - bounds.left + 10)}px`;
      tooltip.style.top = `${Math.max(4, clientY - bounds.top - 28)}px`;
      tooltip.hidden = false;
    };
    const eventPoint = (event) => {
      const matrix = mapSvg.getScreenCTM();
      if (!matrix) return null;
      const point = mapSvg.createSVGPoint();
      point.x = event.clientX;
      point.y = event.clientY;
      return point.matrixTransform(matrix.inverse());
    };
    const zoom = { scale: 1, x: 0, y: 0 };
    const applyZoom = () => {
      zoom.x = Math.min(0, Math.max(600 * (1 - zoom.scale), zoom.x));
      zoom.y = Math.min(0, Math.max(280 * (1 - zoom.scale), zoom.y));
      mapContent.setAttribute("transform", `translate(${zoom.x} ${zoom.y}) scale(${zoom.scale})`);
    };
    let drag = null;

    mapSvg.addEventListener("pointerdown", (event) => {
      if (event.button !== 0) return;
      const point = eventPoint(event);
      if (!point) return;
      const country = event.target instanceof Element ? event.target.closest("path.country") : null;
      drag = { pointerId: event.pointerId, point, x: zoom.x, y: zoom.y, country, moved: false };
      mapSvg.setPointerCapture(event.pointerId);
      mapSvg.classList.add("is-dragging");
    });

    mapSvg.addEventListener("pointermove", (event) => {
      const country = event.target instanceof Element ? event.target.closest("path.country") : null;
      if (country) showTooltip(country, event.clientX, event.clientY);
      else hideTooltip();

      if (!drag || drag.pointerId !== event.pointerId) return;
      const point = eventPoint(event);
      if (!point) return;
      if (!drag.moved && Math.hypot(point.x - drag.point.x, point.y - drag.point.y) > 3) drag.moved = true;
      if (drag.moved) {
        zoom.x = drag.x + point.x - drag.point.x;
        zoom.y = drag.y + point.y - drag.point.y;
        applyZoom();
      }
    });

    mapSvg.addEventListener("pointerup", (event) => {
      if (!drag || drag.pointerId !== event.pointerId) return;
      if (!drag.moved && drag.country) colorCountry(drag.country);
      drag = null;
      mapSvg.classList.remove("is-dragging");
    });

    mapSvg.addEventListener("pointercancel", () => {
      drag = null;
      mapSvg.classList.remove("is-dragging");
    });

    mapSvg.addEventListener("pointerleave", hideTooltip);
    mapSvg.addEventListener("focusin", (event) => {
      const country = event.target instanceof Element ? event.target.closest("path.country") : null;
      if (!country) return;
      const bounds = country.getBoundingClientRect();
      showTooltip(country, bounds.left + bounds.width / 2, bounds.top);
    });
    mapSvg.addEventListener("focusout", hideTooltip);
    mapSvg.addEventListener("keydown", (event) => {
      const country = event.target instanceof Element ? event.target.closest("path.country") : null;
      if (!country || (event.key !== "Enter" && event.key !== " ")) return;
      event.preventDefault();
      colorCountry(country);
    });

    mapSvg.addEventListener("wheel", (event) => {
      event.preventDefault();
      const point = eventPoint(event);
      if (!point) return;
      const previousScale = zoom.scale;
      zoom.scale = Math.min(8, Math.max(1, zoom.scale * (event.deltaY < 0 ? 1.15 : 1 / 1.15)));
      const scaleRatio = zoom.scale / previousScale;
      zoom.x = point.x - (point.x - zoom.x) * scaleRatio;
      zoom.y = point.y - (point.y - zoom.y) * scaleRatio;
      applyZoom();
    }, { passive: false });

    resetButton.addEventListener("click", () => {
      countriesOnMap.forEach((country) => country.setAttribute("fill", country.dataset.defaultFill));
      setMessage("Cores originais restauradas.");
    });
    oceanColor.addEventListener("input", () => {
      ocean.setAttribute("fill", oceanColor.value);
    });
    exportButton.addEventListener("click", () => {
      try {
        const exportMap = mapSvg.cloneNode(true);
        exportMap.setAttribute("width", "1200");
        exportMap.setAttribute("height", "560");
        const svg = new XMLSerializer().serializeToString(exportMap);
        const url = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml;charset=utf-8" }));
        const link = document.createElement("a");
        link.href = url;
        link.download = "ektheto-radar-mapa.svg";
        link.click();
        window.setTimeout(() => URL.revokeObjectURL(url), 0);
        setMessage("Mapa exportado em SVG.");
      } catch (error) {
        console.error("Could not export the radar map.", error);
        setMessage("Não foi possível exportar o mapa. Tenta novamente.");
      }
    });
  } catch (error) {
    console.error("Could not load the radar map.", error);
    setMessage("Não foi possível carregar o mapa. Atualiza a página e tenta novamente.");
  }
}

function renderHelp() {
  pageContent.innerHTML = `
    <section class="page">
      ${pageHeading("Ajuda")}
      <div class="ektheto-guide help-guide">${ekthetoMascot("teach")}<div><span>OLÁ, SOU A TÉ</span><strong>A tua guia na EKTHETO</strong><p>Vou mostrar-te onde encontrar notícias, pesquisar um tema e abrir as ferramentas de verificação.</p><button class="secondary-button" type="button" data-route="tutorial">Começar o tutorial</button></div></div>
      <article class="info-card"><h2>Como analisar uma imagem?</h2><p>Escolhe uma imagem e toca em Analisar. A imagem é enviada apenas para fazer a verificação.</p></article>
      <article class="info-card"><h2>O que significa Ektheto?</h2><p>A Ektheto procura sinais na imagem e ajuda-te a investigar cada detalhe.</p></article>
      <article class="info-card"><h2>O meu histórico fica guardado?</h2><p>Não. O histórico fica só nesta sessão e desaparece quando fechas o separador.</p></article>
      <button class="primary-button page-action" type="button" data-route="tutorial">Continuar tutorial</button>
    </section>`;
}

function renderTutorial(step = tutorialStep) {
  const steps = [
    { title: "Começa pelo verificador", copy: "A página inicial da EKTHETO procura sinais de conteúdo gerado por IA em imagens. A verificação de áudio e vídeo abrirá brevemente.", pose: "wave", example: '<span class="tutorial-example-tag">EKTHETO AI</span><span>Verificador de imagens</span>' },
    { title: "Analisa uma imagem", copy: "O modo local procura sinais experimentais de geração por IA; não deteta manipulação facial. A imagem é enviada ao servidor EKTHETO para esta verificação.", pose: "point", example: '<span>Seleciona um ficheiro e inicia a análise.</span>' },
    { title: "Consulta os metadados", copy: "A ficha mostra dados técnicos e proveniência disponível. Metadados podem ser removidos ou alterados; a ausência deles não prova que a imagem seja original.", pose: "magnify", example: '<span class="tutorial-example-tag">PROVENIÊNCIA</span><span>EXIF · XMP · hash · C2PA</span>' },
    { title: "Verifica um vídeo", copy: "O vídeo é analisado por amostragem de frames. Uma manipulação curta pode não aparecer nos frames examinados.", pose: "point", example: '<span>Frames analisados · sinais de manipulação</span>' },
    { title: "Verifica um áudio", copy: "A análise procura sinais de voz sintética. A transcrição opcional é separada e não confirma a identidade de quem fala.", pose: "wave", example: '<span>Deteção de voz sintética · transcrição opcional</span>' },
    { title: "Verifica sites e explora noticias", copy: "Analisa enderecos de sites e consulta noticias no menu. A verificacao estrutural nao garante que o site seja seguro.", pose: "magnify", example: '<span>Endereco do site - fontes e noticias</span>' },
  ];
  tutorialStep = Math.max(0, Math.min(step, steps.length - 1));
  const current = steps[tutorialStep];
  pageContent.innerHTML = `
    <section class="page tutorial-page">
      ${pageHeading("Tutorial", "ajuda", "Voltar para Ajuda")}
      <p class="tutorial-progress">GUIA DA TÉ · Passo ${tutorialStep + 1} de ${steps.length}</p>
      <div class="page-dots" aria-label="Passos do tutorial">${steps.map((_, index) => `<span class="${index === tutorialStep ? "active" : ""}"></span>`).join("")}</div>
      <div class="ektheto-guide tutorial-guide">${ekthetoMascot(["teach", "study", "study", "think", "think", "warning"][tutorialStep])}<div><span>A TÉ EXPLICA</span><strong>${current.title}</strong><p>${current.copy}</p><div class="tutorial-example">${current.example}</div></div></div>
      <div class="tutorial-controls"><button class="secondary-button" type="button" data-tutorial-action="back" ${tutorialStep === 0 ? "disabled" : ""}>Recuar</button><button class="primary-button" type="button" data-tutorial-action="next">${tutorialStep === steps.length - 1 ? "Concluir" : "Seguinte"}</button></div>
      <button class="tutorial-skip" type="button" data-tutorial-action="skip">Pular tutorial</button>
      <button class="tutorial-skip" type="button" data-tutorial-action="spotlight">Experimentar o guia com iluminação</button>
    </section>`;
  window.scrollTo(0, 0);
}

function ekthetoMascot(pose = "wave") {
  const image = { teach: "teach", celebrate: "celebrate", study: "study", think: "think", warning: "support", angola: "angola", trust: "trust" }[pose];
  if (image) return `<img class="ektheto-mascot mascot-image mascot-${pose}" src="/assets/ektheto-mascot-${image}.png" alt="Té, mascote-guia da EKTHETO" loading="lazy">`;
  const arm = pose === "point" ? '<path class="mascot-arm" d="M118 137 155 117l20 2"/><path d="m174 119 14-7-4 12z"/>' : pose === "magnify" ? '<path class="mascot-arm" d="m119 139 21-7"/><circle cx="157" cy="122" r="14"/><path d="m167 133 10 10"/>' : '<path class="mascot-arm mascot-wave" d="m119 139 14-28 7-12"/><path d="m135 99-1-12m7 10 5-10m-12 12-9-7"/>';
  return `<svg class="ektheto-mascot mascot-${pose}" viewBox="0 0 200 190" role="img" aria-label="Té, mascote-guia da EKTHETO"><defs><linearGradient id="mascotGlass" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fff"/><stop offset="1" stop-color="#c8efff"/></linearGradient></defs><ellipse cx="99" cy="176" rx="52" ry="8" fill="#15232d" opacity=".13"/><path d="M54 112q0-39 45-39t46 39v35H54z" fill="#14232e"/><path d="M67 135h63v17q0 10-10 10H77q-10 0-10-10z" fill="#f5b800"/><path d="M81 151h35" stroke="#fff" stroke-width="4" stroke-linecap="round"/><path d="M57 54q0-34 42-34t42 34v34q0 32-42 32T57 88z" fill="url(#mascotGlass)" stroke="#14232e" stroke-width="5"/><path d="M67 59q31-23 65 0" fill="none" stroke="#79c9ec" stroke-width="4" stroke-linecap="round"/><ellipse cx="84" cy="77" rx="5" ry="8" fill="#14232e"/><ellipse cx="113" cy="77" rx="5" ry="8" fill="#14232e"/><path d="M88 96q12 12 24 0" fill="none" stroke="#14232e" stroke-width="4" stroke-linecap="round"/><path d="M64 124 43 145l14 10 22-19m53-12 20 16-12 14-22-12" fill="#14232e"/><path class="mascot-arm" d="${arm.match(/d="([^"]+)"/)[1]}" fill="none" stroke="#14232e" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>${arm.replace(/<path class="mascot-arm"[^>]*\/>/, "")}<circle cx="100" cy="10" r="7" fill="#f5b800"/><path d="M100 13v8" stroke="#14232e" stroke-width="4" stroke-linecap="round"/></svg>`;
}

function startInteractiveTutorial() {
  if (document.querySelector("#interactive-tutorial") || appShell.hidden) return;
  if (currentRoute !== "analisar") showApp("analisar");
  const steps = [
    { selector: ".analysis-mode-note", title: "1 · Verificador de imagens", text: "Este é o ponto de partida da EKTHETO. A verificação de imagem procura sinais de conteúdo gerado por IA. Áudio e vídeo abrirão brevemente.", pose: "teach" },
    { selector: "#upload-zone", title: "2 · Imagem", text: "Aqui escolhes a imagem para analisar. Termina primeiro este guia; depois seleciona o ficheiro para procurar sinais experimentais de geração por IA. O modo local não deteta manipulação facial.", pose: "study" },
    { selector: "#metadata-button", title: "3 · Metadados e proveniência", text: "Depois de escolheres uma imagem, lê os metadados e o hash do ficheiro. Metadados ausentes não provam que uma imagem seja original.", pose: "study" },
    { selector: ".video-deepfake-tool", title: "4 · Vídeo", text: "A EKTHETO analisa frames amostrados para procurar sinais de imagem gerada por IA. Não deteta manipulação facial nem áudio; alterações breves podem passar despercebidas.", pose: "think" },
    { selector: ".audio-analysis", title: "5 · Áudio", text: "A verificação procura sinais de voz sintética. A transcrição é opcional e separada; nenhuma das duas confirma quem falou nem a autenticidade do áudio.", pose: "think" },
    { selector: ".image-link-tool", title: "6 · Sites e ligações", text: "Esta ferramenta verifica sinais na estrutura do endereço do site. A EKTHETO não abre a página nem garante que seja segura.", pose: "warning" },
    { selector: "#menu-button", title: "7 · Notícias e outras áreas", text: "O menu leva-te às notícias, pesquisas e restantes ferramentas. Consulta sempre a fonte original e trata os resultados como pistas para investigar.", pose: "angola" },
  ];
  let index = 0;
  let activeTarget = null;
  const previousFocus = document.activeElement;
  const appWasInert = appShell.inert;
  const overlay = document.createElement("div");
  overlay.id = "interactive-tutorial";
  overlay.className = "interactive-tutorial";
  overlay.innerHTML = '<div class="tutorial-glow-spot" aria-hidden="true"></div><section class="tutorial-3d-card" role="dialog" aria-modal="true" aria-labelledby="interactive-tutorial-title" aria-describedby="interactive-tutorial-copy"><button type="button" class="tutorial-mascot-wrap" aria-label="A Té cumprimenta-te"></button><div class="tutorial-bubble"><span class="tutorial-3d-kicker">A TÉ EXPLICA</span><p class="tutorial-3d-progress" aria-live="polite"></p><h2 id="interactive-tutorial-title"></h2><p id="interactive-tutorial-copy" class="tutorial-3d-copy"></p><div class="tutorial-3d-controls"><button type="button" class="tutorial-3d-back">Voltar</button><button type="button" class="tutorial-3d-skip">Ignorar</button><button type="button" class="tutorial-3d-next">Seguinte</button></div></div></section>';
  document.body.append(overlay);
  appShell.inert = true;
  const spotlight = overlay.querySelector(".tutorial-glow-spot");
  const positionSpotlight = () => {
    if (!overlay.isConnected || !activeTarget?.isConnected) return;
    if (window.visualViewport) {
      overlay.style.setProperty("--tutorial-vh", `${window.visualViewport.height}px`);
      overlay.style.setProperty("--tutorial-vv-top", `${window.visualViewport.offsetTop}px`);
    }
    const rect = activeTarget.getBoundingClientRect();
    const width = Math.min(window.innerWidth - 14, rect.width + 16);
    const height = Math.min(window.innerHeight - 14, rect.height + 16);
    const left = Math.min(Math.max(7, rect.left - 8), window.innerWidth - width - 7);
    const top = Math.min(Math.max(7, rect.top - 8), window.innerHeight - height - 7);
    spotlight.style.top = `${top}px`;
    spotlight.style.left = `${left}px`;
    spotlight.style.width = `${width}px`;
    spotlight.style.height = `${height}px`;
  };
  const update = () => {
    const step = steps[index];
    if (currentRoute !== "analisar") showApp("analisar");
    activeTarget = document.querySelector(step.selector) || document.querySelector(".page-content");
    activeTarget?.scrollIntoView({ block: "center", behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    window.requestAnimationFrame(positionSpotlight);
    overlay.querySelector(".tutorial-3d-progress").textContent = `PASSO ${index + 1} DE ${steps.length}`;
    overlay.querySelector("#interactive-tutorial-title").textContent = step.title;
    overlay.querySelector(".tutorial-3d-copy").textContent = step.text;
    const mascot = overlay.querySelector(".tutorial-mascot-wrap");
    mascot.innerHTML = ekthetoMascot(step.pose);
    mascot.classList.remove("mascot-reacting");
    overlay.querySelector(".tutorial-3d-next").textContent = index === steps.length - 1 ? "Concluir" : "Seguinte";
    const backButton = overlay.querySelector(".tutorial-3d-back");
    backButton.disabled = index === 0;
  };
  const finish = () => {
    safeStorageSet(localStorage, INTERACTIVE_TUTORIAL_KEY, "seen");
    overlay.remove();
    appShell.inert = appWasInert;
    window.removeEventListener("resize", positionSpotlight);
    window.removeEventListener("scroll", positionSpotlight, true);
    window.removeEventListener("orientationchange", positionSpotlight);
    window.visualViewport?.removeEventListener("resize", positionSpotlight);
    window.visualViewport?.removeEventListener("scroll", positionSpotlight);
    window.removeEventListener("keydown", onKeyDown);
    if (previousFocus?.isConnected && !previousFocus.closest("[hidden]")) previousFocus.focus();
  };
  const onKeyDown = (event) => {
    if (event.key === "Escape") { event.preventDefault(); finish(); return; }
    if (event.key !== "Tab") return;
    const buttons = [...overlay.querySelectorAll("button:not([hidden]):not(:disabled)")];
    if (!overlay.contains(document.activeElement)) { event.preventDefault(); buttons[0]?.focus(); return; }
    const first = buttons[0], last = buttons[buttons.length - 1];
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
  };
  overlay.querySelector(".tutorial-mascot-wrap").addEventListener("click", (event) => {
    const mascot = event.currentTarget;
    mascot.classList.remove("mascot-reacting");
    void mascot.offsetWidth;
    mascot.classList.add("mascot-reacting");
    window.setTimeout(() => mascot.classList.remove("mascot-reacting"), 700);
  });
  overlay.querySelector(".tutorial-3d-next").addEventListener("click", () => {
    if (index >= steps.length - 1) return finish();
    index += 1;
    update();
  });
  overlay.querySelector(".tutorial-3d-back").addEventListener("click", () => {
    if (index === 0) return;
    index -= 1;
    update();
  });
  overlay.querySelector(".tutorial-3d-skip").addEventListener("click", finish);
  window.addEventListener("resize", positionSpotlight, { passive: true });
  window.addEventListener("scroll", positionSpotlight, { passive: true, capture: true });
  window.addEventListener("orientationchange", positionSpotlight, { passive: true });
  window.visualViewport?.addEventListener("resize", positionSpotlight, { passive: true });
  window.visualViewport?.addEventListener("scroll", positionSpotlight, { passive: true });
  overlay.addEventListener("touchstart", (event) => { overlay.dataset.touchStartX = String(event.changedTouches[0]?.clientX ?? 0); }, { passive: true });
  overlay.addEventListener("touchend", (event) => {
    if (event.target.closest(".tutorial-3d-controls button")) return;
    const startX = Number(overlay.dataset.touchStartX);
    const delta = (event.changedTouches[0]?.clientX ?? startX) - startX;
    if (Math.abs(delta) < 70) return;
    if (delta < 0 && index < steps.length - 1) { index += 1; update(); }
    else if (delta > 0 && index > 0) { index -= 1; update(); }
  }, { passive: true });
  window.addEventListener("keydown", onKeyDown);
  update();
  overlay.querySelector(".tutorial-3d-next").focus();
}

function renderAbout() {
  pageContent.innerHTML = `
    <section class="page">
      ${pageHeading("Sobre")}
      <p class="about-tagline">Investigar com cuidado. Verificar com fontes.</p>
      <p class="page-intro">A Ektheto ajuda a investigar sinais numa imagem. O resultado é uma estimativa e não prova autenticidade.</p>
      <button class="primary-button page-action" type="button" data-route="analisar">Voltar para Analisar imagem</button>
    </section>`;
}

function renderSettings() {
  pageContent.innerHTML = `
    <section class="page">
      ${pageHeading("Definições")}
      <button class="settings-item" type="button" data-route="idioma"><strong>Idioma</strong><span>${getLanguage()} · Escolhe o idioma</span></button>
      <div class="settings-item theme-setting"><div><strong>Tema</strong><span>Escolhe entre preto e branco.</span></div><div class="theme-options" role="group" aria-label="Tema da aplicação"><button type="button" data-set-theme="light" aria-pressed="${document.documentElement.dataset.theme !== "dark"}">Branco</button><button type="button" data-set-theme="dark" aria-pressed="${document.documentElement.dataset.theme === "dark"}">Preto</button></div></div>
      <button class="settings-item" type="button" data-route="historico"><strong>Histórico da sessão</strong><span>Ver ou limpar o histórico</span></button>
      <form id="feedback-form" class="feedback-form"><h2>Feedback e acessibilidade</h2><p>Conta-nos o que dificultou a utilização, especialmente em telemóveis. Guardamos apenas esta mensagem e a área escolhida, cifradas; não pedimos nome, contacto nem ficheiros.</p><label for="feedback-area">Área</label><select id="feedback-area" name="area"><option value="mobile">Utilização no telemóvel</option><option value="navigation">Navegação</option><option value="audio">Verificação de áudio</option><option value="video">Verificação de vídeo</option><option value="image">Verificação de imagem</option><option value="links">Verificação de ligações</option><option value="other">Outra</option></select><label for="feedback-rating">Avaliação opcional (1 a 5)</label><select id="feedback-rating" name="rating"><option value="">Sem avaliação</option><option value="1">1</option><option value="2">2</option><option value="3">3</option><option value="4">4</option><option value="5">5</option></select><label for="feedback-message">O que podemos melhorar?</label><textarea id="feedback-message" name="message" minlength="5" maxlength="2000" required></textarea><label class="audio-consent"><input name="consent" type="checkbox" required /><span>Concordo em enviar este feedback à EKTHETO para melhorar a aplicação.</span></label><button class="primary-button" type="submit">Enviar feedback</button><p id="feedback-status" role="status" aria-live="polite"></p></form>
      <button class="primary-button page-action" type="button" data-route="analisar">Voltar para Analisar imagem</button>
    </section>`;
}

function renderLanguage() {
  const current = getLanguage();
  pageContent.innerHTML = `
    <section class="page">
      ${pageHeading("Idioma", "definicoes", "Voltar para Definições")}
      <p class="page-intro">Escolhe o idioma da Ektheto.</p>
      <div class="choice-list">
        ${["Português", "English", "Español"].map((language) => `<button class="choice-item language-option ${current === language ? "selected" : ""}" type="button" data-language="${language}"><strong>${language}</strong><span>${current === language ? "Selecionado" : ""}</span></button>`).join("")}
      </div>
      <button class="primary-button page-action" type="button" data-route="definicoes">Voltar para Definições</button>
    </section>`;
}

function renderPage(route) {
  currentRoute = route;
  menu.hidden = true;
  menuButton.setAttribute("aria-expanded", "false");
  appShell.classList.toggle("radar-shell", route === "radar");
  menuMarkup();
  location.hash = route;
  if (route === "analisar") renderAnalyze();
  else if (route === "historico") renderHistory();
  else if (route === "limpar-historico") renderDeleteHistory();
  else if (route === "radar") renderRadar();
  else if (route === "noticias") renderNewsPage();
  else if (route === "negocio") renderBusinessPage();
  else if (route === "ajuda") renderHelp();
  else if (route === "tutorial") renderTutorial(0);
  else if (route === "sobre") renderAbout();
  else if (route === "definicoes") renderSettings();
  else if (route === "idioma") renderLanguage();
  else if (["teste", "pele", "luz", "fundo"].includes(route.slice(7)) && route.startsWith("porque-")) renderWhyDetail(route.slice(7));
  else if (route.startsWith("porque-")) renderWhy(getHistory().find((item) => item.id === route.slice(7)));
  else if (route.startsWith("resultado-")) renderResult(route.slice(10));
  else renderAnalyze();
  applyTranslations();
  window.scrollTo(0, 0);
}

function applyTranslations() {
  const locale = getLanguage();
  document.documentElement.lang = locale === "English" ? "en" : locale === "Español" ? "es" : "pt";
  const coverLanguage = document.querySelector("#cover-language");
  if (coverLanguage) coverLanguage.value = locale;
  const dictionary = translations[locale];
  translateSubtree(document.body, dictionary);
}

function translateSubtree(node, dictionary) {
  if (node.nodeType === Node.TEXT_NODE) {
    if (!originalText.has(node)) originalText.set(node, node.nodeValue);
    const source = originalText.get(node);
    const translated = dictionary?.[source] || source;
    if (node.nodeValue !== translated) node.nodeValue = translated;
    return;
  }
  if (node.nodeType !== Node.ELEMENT_NODE) return;

  let sourceAttributes = originalAttributes.get(node);
  if (!sourceAttributes) {
    sourceAttributes = new Map();
    originalAttributes.set(node, sourceAttributes);
  }
  for (const attribute of translatableAttributes) {
    const value = node.getAttribute(attribute);
    if (value === null) continue;
    if (!sourceAttributes.has(attribute)) sourceAttributes.set(attribute, value);
    const source = sourceAttributes.get(attribute);
    const translated = dictionary?.[source] || source;
    if (value !== translated) node.setAttribute(attribute, translated);
  }
  for (const child of node.childNodes) translateSubtree(child, dictionary);
}

const translationObserver = new MutationObserver((mutations) => {
  const dictionary = translations[getLanguage()];
  for (const mutation of mutations) {
    for (const node of mutation.addedNodes) translateSubtree(node, dictionary);
  }
});
translationObserver.observe(document.body, { childList: true, subtree: true });

window.addEventListener("storage", (event) => {
  if (event.key === LANGUAGE_KEY) applyTranslations();
});

document.querySelector("#cover-language")?.addEventListener("change", (event) => {
  safeStorageSet(localStorage, LANGUAGE_KEY, event.currentTarget.value);
  applyTranslations();
  if (!onboarding.hidden) showSlide(slideIndex);
});

pageContent.addEventListener("click", (event) => {
  const themeChoice = event.target.closest("[data-set-theme]");
  if (themeChoice) {
    const theme = themeChoice.dataset.setTheme;
    safeStorageSet(localStorage, THEME_KEY, theme);
    applyColorTheme(theme);
    renderSettings();
    return;
  }
  const notificationsButton = event.target.closest('[data-action="toggle-news-notifications"]');
  if (notificationsButton) {
    const status = pageContent.querySelector("#news-notification-status");
    const enabled = safeStorageGet(localStorage, NEWS_ALERTS_ENABLED_KEY) === "true" && Notification.permission === "granted";
    if (enabled) {
      safeStorageSet(localStorage, NEWS_ALERTS_ENABLED_KEY, "false");
      notificationsButton.textContent = "Ativar alertas";
      if (status) status.textContent = "Alertas desativados.";
      return;
    }
    notificationsButton.disabled = true;
    Promise.resolve(Notification.permission === "default" ? Notification.requestPermission() : Notification.permission)
      .then((permission) => {
        if (permission === "granted") {
          safeStorageSet(localStorage, NEWS_ALERTS_ENABLED_KEY, "true");
          notificationsButton.textContent = "Desativar alertas";
          if (status) status.textContent = "Alertas ativos enquanto a app estiver aberta. Mantém a página aberta para receber notícias novas.";
          const test = new Notification("Alertas EKTHETO ativos", { body: "Vamos avisar quando a pesquisa encontrar notícias novas.", icon: "/assets/icon-192.png", tag: "ektheto-notification-test" });
          window.setTimeout(() => test.close(), 5000);
        } else if (status) status.textContent = permission === "denied" ? "Permissão bloqueada pelo navegador. Altera-a nas definições do site." : "Não foi possível ativar as notificações.";
      })
      .catch(() => { if (status) status.textContent = "Este navegador não conseguiu ativar as notificações."; })
      .finally(() => { if (notificationsButton.isConnected) notificationsButton.disabled = false; });
    return;
  }
  const diagnoseButton = event.target.closest('[data-action="diagnose-news"]');
  if (diagnoseButton) {
    const output = diagnoseButton.parentElement.querySelector(".news-diagnostic-results");
    if (!API_BASE_URL && !IS_LOCAL_HOST) {
      if (output) output.textContent = "A API de notícias não está configurada neste frontend.";
      return;
    }
    diagnoseButton.disabled = true;
    diagnoseButton.textContent = "A verificar DNS, ligação e feeds…";
    if (output) output.textContent = "A testar as fontes públicas a partir do servidor EKTHETO…";
    fetch(apiUrl("/api/news/diagnostics"), { method: "POST", cache: "no-store" })
      .then(async (response) => {
        const result = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(typeof result.detail === "string" ? result.detail : `http_${response.status}`);
        if (!Array.isArray(result.results)) throw new Error("invalid_diagnostic_response");
        if (output) {
          const labels = { google_news_rss: "Google Noticias", euronews: "Euronews", bbc_world: "BBC News", un_news_pt: "ONU News", africanews: "Africanews", le_monde_africa: "Le Monde", npr: "NPR News" };
          const states = { operational: "Operacional", degraded: "Degradado", unavailable: "Indisponível", not_configured: "Não configurado", not_tested: "Não verificado" };
          const stages = { success: "OK", success_via_http_client: "OK via HTTP", success_via_http_proxy: "OK via proxy", failure: "Falhou", timeout: "Tempo esgotado", not_tested: "Não testado", valid_empty: "Sem artigos válidos" };
          const errors = { api_key_missing: "Chave API não configurada.", rate_limited: "Limite temporário de pedidos atingido.", http_error: "O fornecedor respondeu com erro HTTP.", http_timeout: "O pedido HTTP excedeu o tempo limite.", http_connection_failure: "Não foi possível estabelecer o pedido HTTP.", feed_returned_html: "O endereço respondeu com uma página HTML, não com RSS.", invalid_response_format: "A resposta não tem um formato de notícias válido.", direct_dns_failure: "A resolução DNS direta falhou; o pedido HTTP foi tentado.", direct_dns_timeout: "A resolução DNS direta expirou; o pedido HTTP foi tentado.", direct_tcp_timeout: "A ligação TCP direta expirou; o pedido HTTP foi tentado.", direct_connection_failure: "A ligação TCP direta falhou; o pedido HTTP foi tentado.", direct_tls_timeout: "O teste TLS direto expirou; o pedido HTTP foi tentado.", direct_tls_failure: "O teste TLS direto falhou; o pedido HTTP foi tentado.", direct_tls_connection_failure: "O teste TLS direto falhou; o pedido HTTP foi tentado." };
          output.innerHTML = `<div class="news-diagnostic-grid">${result.results.map((item) => `<article><strong>${escapeHtml(labels[item.provider] || item.provider)}</strong><span>${escapeHtml(states[item.status] || "Estado desconhecido")}</span><small>DNS ${escapeHtml(stages[item.dns] || "Não testado")} · TCP ${escapeHtml(stages[item.connection] || "Não testado")} · TLS ${escapeHtml(stages[item.tls] || "Não testado")}</small><small>HTTP ${escapeHtml(item.http_status ?? "—")} · leitura ${escapeHtml(stages[item.parsing] || (item.parsing === "success" ? "OK" : item.parsing === "failure" ? "Falhou" : "Não testada"))} · ${Number(item.articles_received) || 0} artigo(s) · ${Number(item.response_time_ms) || 0} ms</small>${item.error ? `<small>${escapeHtml(errors[item.error] || "Diagnóstico incompleto.")}</small>` : ""}</article>`).join("")}</div>`;
        }
      })
      .catch((error) => { if (output) output.textContent = error instanceof TypeError ? "Não foi possível contactar a API. Confirma se o servidor está ativo." : `O diagnóstico falhou (${error.message}). Tenta novamente.`; })
      .finally(() => { if (diagnoseButton.isConnected) { diagnoseButton.disabled = false; diagnoseButton.textContent = "Diagnosticar ligação das fontes"; } });
    return;
  }
  const refreshNewsButton = event.target.closest('[data-action="refresh-news"]');
  if (refreshNewsButton) {
    if (latestNewsPayload) {
      refreshNewsButton.disabled = true;
      const originalLabel = refreshNewsButton.textContent;
      refreshNewsButton.textContent = "A atualizar…";
      void runNewsSearch(pageContent.querySelector("#news-hub-query")?.value || NEWS_TOPIC_QUERIES.security[SEARCH_LANGUAGE_CODES[getLanguage()] || "pt"], pageContent.querySelector("#news-hub-country")?.value || "ao", true)
        .finally(() => { if (refreshNewsButton.isConnected) { refreshNewsButton.disabled = false; refreshNewsButton.textContent = originalLabel; } });
    } else runNewsSearch(pageContent.querySelector("#news-hub-query")?.value || NEWS_TOPIC_QUERIES.security[SEARCH_LANGUAGE_CODES[getLanguage()] || "pt"], pageContent.querySelector("#news-hub-country")?.value || "ao", true);
    return;
  }
  const moreButton = event.target.closest("[data-news-more]");
  if (moreButton) {
    const menu = pageContent.querySelector(".news-more-menu");
    const expanded = moreButton.getAttribute("aria-expanded") === "true";
    moreButton.setAttribute("aria-expanded", String(!expanded));
    if (menu) menu.hidden = expanded;
    return;
  }
  const intelTopic = event.target.closest("[data-intel-topic]");
  if (intelTopic) {
    const topic = intelTopic.dataset.intelTopic;
    pageContent.querySelectorAll("[data-intel-topic]").forEach((button) => button.classList.toggle("is-active", button === intelTopic));
    closeNewsMoreMenu();
    showNewsPanel("intel");
    const idioma = SEARCH_LANGUAGE_CODES[getLanguage()] || "pt";
    const query = topic === "all" ? NEWS_TOPIC_QUERIES.security[idioma] : NEWS_TOPIC_QUERIES[topic]?.[idioma];
    runNewsSearch(query || NEWS_TOPIC_QUERIES.security[idioma], pageContent.querySelector("#news-hub-country")?.value || "ao");
    return;
  }
  const analyzeNewsButton = event.target.closest('[data-action="analyze-news-ai"]');
  if (analyzeNewsButton) {
    analyzeCurrentNews(analyzeNewsButton);
    return;
  }
  const marketTopic = event.target.closest("[data-market-query]");
  if (marketTopic) {
    const idioma = SEARCH_LANGUAGE_CODES[getLanguage()] || "pt";
    const query = NEWS_TOPIC_QUERIES[marketTopic.dataset.marketTopic]?.[idioma] || marketTopic.dataset.marketQuery;
    const country = pageContent.querySelector("#news-hub-country")?.value || "ao";
    const countrySelect = pageContent.querySelector("#news-hub-country");
    if (countrySelect) countrySelect.value = country;
    activateNewsCategory(marketTopic);
    closeNewsMoreMenu();
    showNewsPanel("news");
    const input = pageContent.querySelector("#news-hub-query");
    if (input) input.value = query;
    runNewsSearch(query, country);
    return;
  }
  const marketCountry = event.target.closest("[data-market-country]");
  if (marketCountry) {
    const country = marketCountry.dataset.marketCountry;
    const countrySelect = pageContent.querySelector("#news-hub-country");
    if (countrySelect) countrySelect.value = country;
    activateNewsCategory(marketCountry);
    closeNewsMoreMenu();
    showNewsPanel("news");
    const query = NEWS_TOPIC_QUERIES.security[SEARCH_LANGUAGE_CODES[getLanguage()] || "pt"];
    const input = pageContent.querySelector("#news-hub-query");
    if (input) input.value = query;
    runNewsSearch(query, country);
    return;
  }
  const newsTab = event.target.closest("[data-news-tab]");
  if (newsTab) {
    const selected = newsTab.dataset.newsTab;
    closeNewsMoreMenu();
    showNewsPanel(selected);
    if (selected === "intel" && !latestNewsPayload) runNewsSearch(NEWS_TOPIC_QUERIES.security[SEARCH_LANGUAGE_CODES[getLanguage()] || "pt"], pageContent.querySelector("#news-hub-country")?.value || "ao");
    return;
  }
  const removeVideoButton = event.target.closest('[data-action="remove-video"]');
  if (removeVideoButton) {
    const videos = readSessionList(VIDEO_LINKS_KEY);
    videos.splice(Number(removeVideoButton.dataset.videoIndex), 1);
    saveSessionList(VIDEO_LINKS_KEY, videos);
    renderNewsPage(false);
    return;
  }
  const metadataButton = event.target.closest('[data-action="inspect-metadata"]');
  if (metadataButton) {
    inspectSelectedMetadata(metadataButton);
    return;
  }
  const tutorialButton = event.target.closest("[data-tutorial-action]");
  if (tutorialButton) {
    const action = tutorialButton.dataset.tutorialAction;
    if (action === "try-search") {
      const query = "tecnologia Angola";
      showApp("noticias");
      const input = pageContent.querySelector("#news-hub-query");
      if (input) input.value = query;
      runNewsSearch(query, pageContent.querySelector("#news-hub-country")?.value || "ao");
    }
    else if (action === "spotlight") {
      showApp("analisar");
      window.setTimeout(startInteractiveTutorial, 250);
    }
    else if (action === "back") renderTutorial(tutorialStep - 1);
    else if (action === "skip") {
      safeStorageSet(localStorage, INTERACTIVE_TUTORIAL_KEY, "seen");
      showApp("analisar");
    }
    else if (action === "next" && tutorialStep === 5) {
      safeStorageSet(localStorage, INTERACTIVE_TUTORIAL_KEY, "seen");
      showApp("analisar");
    }
    else renderTutorial(tutorialStep + 1);
    return;
  }
  const routeButton = event.target.closest("[data-route]");
  if (routeButton) {
    showApp(routeButton.dataset.route);
    return;
  }
  const clearButton = event.target.closest('[data-action="clear-history"]');
  if (clearButton) {
    saveHistory([]);
    showApp("historico");
    return;
  }
  const languageButton = event.target.closest("[data-language]");
  if (languageButton) {
    safeStorageSet(localStorage, LANGUAGE_KEY, languageButton.dataset.language);
    showApp("idioma");
    return;
  }
});

pageContent.addEventListener("submit", async (event) => {
  const form = event.target.closest("#feedback-form");
  if (!form) return;
  event.preventDefault();
  const status = form.querySelector("#feedback-status");
  const button = form.querySelector('button[type="submit"]');
  const rating = form.elements.rating.value;
  const payload = { area: form.elements.area.value, rating: rating ? Number(rating) : null, message: form.elements.message.value.trim(), consent: form.elements.consent.checked };
  button.disabled = true;
  status.textContent = "A enviar feedback...";
  try {
    const response = await fetch(apiUrl("/api/feedback"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.detail || "feedback_error");
    form.reset();
    status.textContent = "Obrigado. O feedback foi guardado de forma cifrada.";
  } catch {
    status.textContent = "Não foi possível guardar o feedback. Tenta novamente mais tarde.";
  } finally {
    button.disabled = false;
  }
});

pageContent.addEventListener("submit", (event) => {
  if (event.target.id === "news-hub-search") {
    event.preventDefault();
    const data = new FormData(event.target);
    const query = String(data.get("query") || "").trim();
    if (query.length >= 2) runNewsSearch(query, String(data.get("country") || "ao"));
    return;
  }
  if (event.target.id === "video-link-form") {
    event.preventDefault();
    const input = pageContent.querySelector("#video-link-input");
    try {
      const url = new URL(input.value.trim());
      if (!["https:", "http:"].includes(url.protocol)) throw new Error("scheme");
      const videos = readSessionList(VIDEO_LINKS_KEY);
      if (!videos.some((item) => item.url === url.href)) videos.unshift({ url: url.href, host: url.hostname });
      saveSessionList(VIDEO_LINKS_KEY, videos);
      renderNewsPage(false);
    } catch {
      input.setCustomValidity("Insere uma ligação HTTP ou HTTPS válida.");
      input.reportValidity();
      input.addEventListener("input", () => input.setCustomValidity(""), { once: true });
    }
  }
});

pageContent.addEventListener("change", (event) => {
  if (event.target.id !== "news-hub-country") return;
  const query = pageContent.querySelector("#news-hub-query")?.value.trim()
    || NEWS_TOPIC_QUERIES.security[SEARCH_LANGUAGE_CODES[getLanguage()] || "pt"];
  runNewsSearch(query, event.target.value);
});

function bindUpload() {
  const input = document.querySelector("#image-input");
  const zone = document.querySelector("#upload-zone");
  const preview = document.querySelector("#preview");
  const details = document.querySelector("#file-details");
  const button = document.querySelector("#analyze-button");
  const metadataButton = document.querySelector("#metadata-button");

  function reset() {
    selectedFile = null;
    preview.hidden = true;
    document.querySelector("#upload-placeholder").hidden = false;
    zone.classList.remove("has-image");
    button.disabled = true;
    metadataButton.disabled = true;
    document.querySelector("#metadata-report").replaceChildren();
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = null;
  }

  input.addEventListener("change", () => {
    const file = input.files?.[0];
    details.textContent = "";
    if (!file) return reset();
    const validTypes = ["image/jpeg", "image/png", "image/webp", "image/bmp"];
    const validExtension = /\.(jpe?g|png|webp|bmp)$/i.test(file.name);
    if (!validTypes.includes(file.type) && !validExtension) {
      reset();
      details.textContent = "Formato não suportado. Escolhe JPG, JPEG, PNG, WEBP ou BMP.";
      input.value = "";
      return;
    }
    if (file.size > MAX_IMAGE_BYTES) {
      reset();
      details.textContent = "A imagem excede o limite de 100 MB.";
      input.value = "";
      return;
    }
    selectedFile = file;
    previewUrl = URL.createObjectURL(file);
    preview.src = previewUrl;
    preview.hidden = false;
    document.querySelector("#upload-placeholder").hidden = true;
    zone.classList.add("has-image");
    details.textContent = `${file.name} · ${humanSize(file.size)}`;
    button.disabled = false;
    metadataButton.disabled = false;
  });

  document.addEventListener("paste", (event) => {
    const items = [...(event.clipboardData?.items || [])];
    const pastedImage = items.find((item) => item.type.startsWith("image/"))?.getAsFile();
    if (!pastedImage) return;
    event.preventDefault();
    const extension = pastedImage.type === "image/png" ? "png" : pastedImage.type === "image/webp" ? "webp" : pastedImage.type === "image/bmp" ? "bmp" : "jpg";
    const namedImage = new File([pastedImage], `imagem-colada-${Date.now()}.${extension}`, { type: pastedImage.type || "image/png", lastModified: Date.now() });
    const transfer = new DataTransfer();
    transfer.items.add(namedImage);
    input.files = transfer.files;
    input.dispatchEvent(new Event("change", { bubbles: true }));
    details.textContent = `Imagem colada · ${humanSize(namedImage.size)}`;
    zone.scrollIntoView({ behavior: "smooth", block: "center" });
  });

  zone.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      input.click();
    }
  });

  zone.addEventListener("dragover", (event) => {
    event.preventDefault();
    zone.classList.add("dragging");
  });
  zone.addEventListener("dragleave", () => zone.classList.remove("dragging"));
  zone.addEventListener("drop", (event) => {
    event.preventDefault();
    zone.classList.remove("dragging");
    const [file] = event.dataTransfer.files;
    if (!file) return;
    const transfer = new DataTransfer();
    transfer.items.add(file);
    input.files = transfer.files;
    input.dispatchEvent(new Event("change"));
  });
}

async function inspectSelectedMetadata(button) {
  if (!selectedFile) return;
  const reportNode = document.querySelector("#metadata-report");
  const originalText = button.textContent;
  button.disabled = true;
  button.textContent = "A ler metadados…";
  reportNode.textContent = "A imagem está a ser processada no servidor da Ektheto…";
  const body = new FormData();
  body.append("file", selectedFile);
  try {
    const response = await fetch(apiUrl("/api/metadata/inspect"), { method: "POST", body });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(typeof payload.detail === "string" ? payload.detail : `http_${response.status}`);
    reportNode.innerHTML = renderProvenanceReport(payload);
  } catch (error) {
    const messages = {
      empty: "O ficheiro esta vazio.",
      size: "A imagem excede o limite de 100 MB.",
      format: "Formato nao suportado. Escolhe JPG, PNG, WEBP ou BMP.",
      dimensions: "A imagem excede o limite de 50 megapixeis.",
      invalid: "O ficheiro nao parece ser uma imagem valida ou esta danificado.",
      image_too_large: "A imagem excede o limite de 100 MB.",
      metadata_error: "A API respondeu sem um resultado de metadados valido.",
      api_not_configured: "A API ainda nao esta ligada a este frontend.",
      api_unavailable: "O servidor da API nao respondeu. Verifica se o servico esta ativo.",
    };
    reportNode.textContent = error instanceof TypeError
      ? "Nao foi possivel contactar a API da EKTHETO. Confirma se o servidor esta ativo e tenta novamente."
      : messages[error.message] || (error.message.startsWith("http_") ? `A API respondeu com erro ${error.message.slice(5)}. Verifica o servidor e tenta novamente.` : `A API não conseguiu ler este ficheiro (${error.message}). Confirma o formato e tenta novamente.`);
  } finally {
    button.textContent = originalText;
    button.disabled = !selectedFile;
  }
}
async function analyzeSelectedImage(event) {
  event.preventDefault();
  if (!selectedFile) return;
  const button = document.querySelector("#analyze-button");
  const status = document.querySelector("#file-details");
  button.disabled = true;
  button.textContent = "A analisar…";
  status.textContent = "A imagem está a ser analisada.";
  const body = new FormData();
  body.append("file", selectedFile);
  body.append("use_gemini", String(Boolean(document.querySelector("#gemini-consent")?.checked)));
  const locale = getLanguage();
  body.append("language", locale === "English" ? "en" : locale === "Español" ? "es" : "pt");
  try {
    if (!API_BASE_URL && !IS_LOCAL_HOST) throw new Error("api_not_configured");
    const response = await fetch(apiUrl("/api/analyze"), { method: "POST", body });
    let payload;
    try {
      payload = await response.json();
    } catch {
      throw new Error("api_unavailable");
    }
    if (!response.ok) throw new Error(typeof payload.detail === "string" ? payload.detail : `http_${response.status}`);
    if (!payload || !Number.isFinite(Number(payload.score)) || Number(payload.score) < 0 || Number(payload.score) > 1 || !["high", "low", "inconclusive"].includes(payload.verdict)) throw new Error("invalid_response");
    const verdictText = {
      high: "Sinais elevados de geração por IA",
      low: "Poucos sinais de geração por IA",
      inconclusive: "Sinais inconclusivos",
    }[payload.verdict] || "Análise concluída";
    const item = {
      id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
      name: selectedFile.name,
      score: Number(payload.score),
      generatorScores: Array.isArray(payload.generator_scores) ? payload.generator_scores : [],
      verdict: payload.verdict,
      verdictText,
      deepfakeScore: payload.deepfake_score == null ? null : Number(payload.deepfake_score),
      metadata: payload.metadata || null,
      provenance: payload.provenance || null,
      gemini: payload.gemini || null,
      createdAt: new Date().toISOString(),
    };
    saveHistory([item, ...getHistory()]);
    renderAnalyze();
    const currentResult = pageContent.querySelector(".result-preview");
    if (currentResult) {
      const disclaimer = document.createElement("p");
      disclaimer.className = "result-disclaimer";
      disclaimer.textContent = "O resultado é uma estimativa do modelo e não prova autenticidade.";
      currentResult.append(disclaimer);
    }
  } catch (error) {
    const messages = {
      api_not_configured: "O serviço de análise ainda não está ligado. O backend Render precisa de ser publicado e configurado.",
      api_unavailable: "O servidor de análise não respondeu corretamente. Verifica se o backend Render está ativo.",
      analysis_not_configured: "A análise ainda não está configurada neste servidor.",
      local_model_checksum_unavailable: "O detetor local está desativado porque ainda não tem hashes verificados para os pesos de áudio.",
      local_model_cache_unavailable: "O servidor não consegue ler os ficheiros do detetor local.",
      credentials: "O serviço de análise rejeitou as credenciais.",
      provider: "O serviço de análise rejeitou o pedido.",
      invalid_response: "A resposta do serviço de análise não é válida.",
      rate_limit: "O limite de análises foi atingido. Tenta novamente mais tarde.",
      unavailable: "O serviço está temporariamente indisponível.",
      timeout: "A análise demorou demasiado. Tenta novamente.",
      network: "Não foi possível concluir. Tenta novamente.",
      empty: "Escolhe uma imagem antes de continuar.",
      size: "A imagem excede o limite de 100 MB.",
      dimensions: "A imagem excede a resolução máxima de 50 megapixels.",
      format: "Este formato de imagem não é suportado.",
      invalid: "Não foi possível validar a imagem. Experimenta outro ficheiro.",
    };
    const errorCode = error instanceof TypeError ? "network" : String(error.message);
    status.textContent = messages[errorCode] || "Não foi possível concluir a análise. Tenta novamente.";
    button.disabled = false;
  } finally {
    const currentButton = document.querySelector("#analyze-button");
    if (currentButton) currentButton.textContent = "Analisar";
  }
}

function humanSize(bytes) {
  return bytes < 1024 * 1024 ? `${Math.max(1, Math.round(bytes / 1024))} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);
}

// Every page load starts at the entry screen. Keep the language preference, but
// discard a route hash so refreshing from any tool returns to the beginning.
if (location.hash) history.replaceState(null, "", `${location.pathname}${location.search}`);
cover.hidden = false;
onboarding.hidden = true;
appShell.hidden = true;
applyTranslations();

window.addEventListener("hashchange", () => {
  const route = decodeURIComponent(location.hash.slice(1));
  if (route && route !== currentRoute && appShell.hidden === false) renderPage(route);
});

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => navigator.serviceWorker.register("/sw.js").catch(() => {}));
}
