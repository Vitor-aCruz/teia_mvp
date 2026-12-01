# Prompt de continuação — MVP TEIA

Você vai continuar o desenvolvimento do MVP **TEIA – Diagnóstico Curricular com IA**, um projeto acadêmico (PjBL, Sistemas de Informação, UNDB). O autor, Vítor, desenvolve sozinho e **precisa entregar o MVP hoje**. As Fases 0 a 2 estão concluídas e a Fase 3 (motor de IA) está funcionando. Falta principalmente o **app mobile**.

## Como trabalhar com o Vítor

- **Confirme com ele toda decisão nova antes de implementar**: biblioteca, nome de arquivo, texto de tela, regra de negócio. Ele pediu isso desde o início. Com o prazo curto, traga uma recomendação objetiva e peça um "ok" rápido, em vez de várias alternativas abertas.
- Decisões já aprovadas (listadas abaixo e no `PLANO.md`) **não** devem ser reabertas.
- Código, nomes de variáveis, funções, arquivos e comentários em **português**. O contrato JSON segue o PRD.
- **Nunca** exiba, copie ou versione a chave do Groq (`backend/.env`, variável `CHAVE_API_GROQ`). **Não** rode `git init` nem faça commits; o Vítor cuida do Git.
- Ambiente: Windows 11 com PowerShell, Python 3.14 com `uv`, Node 24 e npm. O Ollama 0.40.13 fica em `%LOCALAPPDATA%\Programs\Ollama\ollama.exe` e pode não estar no PATH de terminais antigos.

## Leia antes de começar

1. `PRD.md` (v1.3): requisitos. A seção 7 divide o trabalho entre 4 pessoas, mas o Vítor faz tudo sozinho.
2. `PLANO.md`: **fonte da verdade**, com as decisões aprovadas, as telas, o checklist de cada fase e a tabela de erros da API.
3. `backend/app/` (`main.py`, `config.py`, `esquemas.py`, `extrator.py`, `ai_service.py`, `prompts.py`).
4. `qa/dataset/README.md`, `qa/estresse/cenarios.csv` e `qa/benchmarks/avaliar_dataset.py`.

## Estado atual (verificado em 30/10/2026)

### Backend (FastAPI)

Para rodar, dentro de `backend/`:

```
uv run --env-file .env uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

O Swagger fica em `http://localhost:8000/docs`. O `uv` carrega o `.env`; não use python-dotenv.

**`POST /api/analisar`** (multipart) recebe `descricao_vaga` (texto de 100 a 6.000 caracteres) e `curriculo` (arquivo `.pdf` ou `.docx` de até 5 MB). A resposta 200 segue o JSON do PRD 6.2, mais o campo `avisos`:

```json
{
  "score_compatibilidade": 90,
  "resumo_diagnostico": "Você atende ... (texto em 2ª pessoa)",
  "pontos_fortes": ["..."],
  "lacunas_identificadas": [{"competencia": "...", "impacto": "ALTO|MEDIO|BAIXO", "justificativa": "..."}],
  "roadmap_capacitacao": [{"titulo": "...", "foco_competencia": "...", "acao_pratica": "...", "tempo_estimado_semanas": 2, "etapa": 1}],
  "avisos": []
}
```

- **Cabeçalhos da resposta:** `X-Provedor-IA` (`groq` ou `ollama`), `X-Modelo-IA` e `X-Tempo-IA-Ms`.
- **Erros:** sempre no formato `{"erro": {"codigo": "...", "mensagem": "..."}}`, com a `mensagem` em português pronta para exibir. Os códigos estão no `PLANO.md`: 413 `ARQUIVO_MUITO_GRANDE`; 415 `FORMATO_NAO_SUPORTADO`; 422 `DESCRICAO_INVALIDA`, `REQUISICAO_INVALIDA`, `ARQUIVO_CORROMPIDO` e `CURRICULO_ILEGIVEL`; 502 `RESPOSTA_IA_INVALIDA`; 503 `IA_INDISPONIVEL`.
- **Aviso de corte:** um currículo acima de 12.000 caracteres é cortado, e a API devolve em `avisos` uma mensagem explicando o limite da IA gratuita.
- **`GET /api/health`** devolve `{"status": "ok"}`.

### Motor de IA (`ai_service.py`)

- **Provedor principal:** Groq, com o modelo `openai/gpt-oss-20b`. O Groq continua sendo o provedor; só o modelo foi trocado, porque o `llama-3.1-8b-instant` foi retirado do catálogo.
- **Fallback automático:** Ollama local com `llama3.2:3b`, acionado por qualquer falha do Groq.
- **Formato da saída:** `response_format` com `json_schema` e `strict: true`. Mesmo assim o Groq **só valida depois de gerar** e recusa com 400 `json_validate_failed`. O código trata esse caso como resposta inválida e faz 1 retentativa no mesmo provedor (RF07). Por isso o schema enviado à IA **não tem o campo `etapa`**: o backend numera as etapas, e a resposta ao app continua com `etapa`.
- **Prazos:** o Groq tem até 15 s; o total da IA é de 55 s; o app espera até 60 s (RNF02, já atualizado no PRD).
- **Ollama pré-carregado:** a API carrega o modelo na memória ao iniciar (`keep_alive -1`) e o descarrega ao encerrar.
- **Medições:** pelo Groq, cada análise leva de 1,2 a 4,5 s e gasta cerca de 2.300 tokens. Pelo Ollama, leva uns 20 s e a qualidade é bem inferior.
- **Calibração do prompt:** 2 rodadas em 17 pares. O prompt atual (v2) dá 62% de nível exato e 100% a até 1 nível de distância. Os detalhes estão no `PLANO.md`.

### Dataset e QA

- `qa/dataset/`: 5 vagas reais de TI em JSON (campos `titulo`, `empresa`, `objetivo`, `requisitos`, `diferenciais`), 10 currículos fictícios (PDF/DOCX), `gabarito.csv` com 50 pares e os níveis `alta`/`media`/`baixa`/`nula`, e o `README.md` com os critérios.
- `qa/estresse/`: 13 cenários de erro e o `cenarios.csv` com o status e o código esperados de cada um. Todos conferidos.
- `qa/benchmarks/avaliar_dataset.py`: roda pares do dataset num provedor e compara com o gabarito (`--provedor groq|ollama --pares calibracao|todos --rotulo nome`). Ele espaça as chamadas para respeitar a cota do Groq.

### Limites que você precisa respeitar

- **Cota gratuita do Groq:** 8.000 tokens por minuto e 1.000 requisições por dia; o limite diário de tokens provavelmente é de 200 mil. Em 30/10 já foram usados cerca de 125 mil. **Não rode a matriz completa (50 pares, ~115 mil tokens) no Groq sem combinar com o Vítor.**
- **Variação do modelo:** o `gpt-oss-20b` varia até 20 pontos entre chamadas do mesmo par.

## O que falta, na ordem sugerida para o prazo de hoje

O plano original era Fases 4 → 5 → 6 → 7. Com a entrega hoje, a ordem sugerida abaixo **coloca o app primeiro**. Confirme essa ordem com o Vítor antes de começar.

### 1. Fase 5 — App mobile (prioridade máxima)

**Stack aprovada:**
- Expo com TypeScript e Expo Router, em `mobile/`, criado com `create-expo-app`. Use a versão do SDK que o **Expo Go das lojas** suporta; confira antes de criar. Instale pacotes com `npx expo install`.
- Estilos com `StyleSheet` e um arquivo central de tokens de tema (sem NativeWind).
- Estado com **Context API** (sem zustand).
- `axios` para HTTP, `expo-document-picker`, `react-native-svg` (anel do score) e `@expo-google-fonts/manrope` (fonte Manrope).
- Testes em Android **e** iPhone físicos pelo Expo Go. Não há Mac nem Android SDK na máquina.

**Referências visuais:**
- Os 7 prints do Figma, se o Vítor anexar.
- O protótipo em `c:\Users\vitor\projetos\projeto_teia\Teia-APP`, usado **só como referência**, porque o Vítor vai apagar essa pasta. Dele valem a paleta (`src/theme/colors.ts`) e o uso do `DocumentPicker` (`src/app/analysis/upload.tsx`). O protótipo diverge dos prints (barra de abas, campos, resultado); **siga os prints e a especificação abaixo**.

**Tokens de tema:**

| Token | Cor |
| :--- | :--- |
| fundo | `#F5F6F2` |
| primária | `#155B49` |
| verde escuro | `#0D4033` |
| lima | `#E5F580` |
| texto | `#102E28` |
| texto suave | `#758C86` |
| linhas | `#E0E7E0` |
| verde suave | `#E6F0E8` |
| amarelo | `#F7EECF` |
| dourado | `#DEB842` |

Cartões brancos com cantos bem arredondados (14 a 24) e borda clara.

**Logo:** use o arquivo `logo_teia.svg` na raiz do repositório, que é o logo institucional "teia — Núcleo de Carreiras UNDB".
- **Cor:** troque `fill="#000000"` por `#0D4033`, como aprovado.
- **Formato:** é um traçado automático (potrace), em contorno vazado.
- **Recorte:** o `viewBox 0 0 600 600` tem muita margem; o desenho ocupa aproximadamente x 35–545 e y 165–390. Recorte e confira visualmente.
- **Renderização:** uma opção simples é o `SvgXml` do `react-native-svg`, com o conteúdo do arquivo como texto.

**Telas** (todas sem barra de abas, navegação em pilha):

1. **Home**
   - No topo, o logo.
   - Card de destaque verde escuro com texto **fixo**:
     - chamada pequena "✦ DIAGNÓSTICO COM IA", em lima;
     - título "Descubra seu match com a vaga.";
     - texto curto explicando o diagnóstico;
     - link "Começar análise →".
   - Seção **"Suas análises (nesta sessão)"**: lista das análises feitas desde que o app abriu, **só em memória** (some ao fechar o app). Cada card mostra a inicial em um quadrado colorido, o título da vaga, a empresa, o score em % e um chevron. Tocar reabre o resultado.
   - Card tracejado "+ Analisar nova vaga — Descubra o seu match em poucos minutos →".
   - Card amarelo "✦ DICA DA TEIA — Um bom resumo faz diferença — Destaque resultados, não apenas tarefas. Use números sempre que puder."
   - Botão flutuante "+" (círculo verde escuro) que inicia uma nova análise.
   - "Próximas ações" e o progresso "68%" do Figma **não entram**.

2. **Cabeçalho do fluxo "Nova análise"**: chamada pequena "NOVA ANÁLISE" (verde, caixa alta, espaçada), título da tela, botão X circular à direita e stepper 1—2—3. A etapa atual fica preenchida em verde escuro, as concluídas com ✓ e as futuras em contorno cinza. O rodapé é fixo, com "Voltar" (contorno) e a ação principal (preenchida em verde escuro).

3. **Passo 1 — "Conte sobre a vaga"**
   - **Campos:**
     - Título da vaga\*;
     - Empresa (opcional);
     - Objetivo da vaga\* (multilinha);
     - Requisitos\* (multilinha);
     - Diferenciais (opcional, multilinha).
   - **Texto enviado:** o app junta os campos num único `descricao_vaga`, no **mesmo formato** de `texto_vaga()` em `qa/benchmarks/avaliar_dataset.py`:
     ```
     Título: ...
     Empresa: ...

     Objetivo da vaga:
     ...

     Requisitos:
     ...

     Diferenciais:
     ...
     ```
   - **Limite:** de 100 a 6.000 caracteres no total, com contador e bloqueio de envio vazio. Atenção: os rótulos sozinhos somam ~75 caracteres. **Decisão pendente**, pergunte ao Vítor se o mínimo de 100 vale só para o texto digitado pelo aluno.
   - **Botão:** "Continuar →".

4. **Passo 2 — "Agora, envie seu currículo"**
   - Texto "Usaremos seu currículo somente para comparar suas experiências e habilidades com a oportunidade."
   - Área tracejada grande com ícone de upload: "**Toque para selecionar seu currículo**" e "PDF ou DOCX · máximo de 5 MB". Não use "Arraste", que é um gesto de web.
   - Depois de escolher, mostre o nome do arquivo.
   - Nota: "Seus dados estão protegidos. O arquivo é usado só nesta análise e descartado em seguida." Não diga "fica salvo na sua conta".
   - Valide extensão e tamanho no app antes de enviar.
   - Botão "Analisar meu perfil →", desabilitado até haver arquivo.

5. **Carregamento**: anel girando nas cores da marca e etapas que avançam **por tempo**: "Lendo seu currículo…" → "Comparando com a vaga…" → "Montando sua jornada…".

6. **Passo 3 — "Seu resultado está pronto"**
   - **Anel do score:** arco verde escuro sobre trilha cinza, com o número grande "82%" e "de match".
   - **Selo e título por faixa:**
     - 75–100: "Ótima compatibilidade" / "Você está no caminho certo!";
     - 50–74: "Boa compatibilidade" / "Você está quase lá!";
     - 25–49: "Compatibilidade parcial" / "Há um caminho a percorrer";
     - 0–24: "Baixa compatibilidade" / "Vamos construir esse caminho".
   - **Subtítulo:** o `resumo_diagnostico` da IA.
   - **Card "Seus pontos fortes":** ícone ✓ em quadrado verde suave e lista com marcadores.
   - **Card "Para fortalecer":** ícone de alvo amarelo. Cada lacuna tem um **selo de impacto** (ALTO em terracota, MÉDIO em `#DEB842`, BAIXO em verde suave) e a **justificativa** em texto menor, ordenadas de ALTO para BAIXO. Os tons exatos de terracota e verde suave ainda não foram definidos; proponha e confirme.
   - **Avisos:** se `avisos` vier preenchido, mostre um card de aviso com a mensagem.
   - **Fechamento:** card verde escuro "Quer aumentar ainda mais suas chances? — Criamos uma jornada personalizada com ações práticas para você chegar mais preparado." com o botão lima "Iniciar minha jornada →".

7. **Jornada — "Sua jornada"**
   - Sem stepper. Selo "✦ Jornada personalizada", título "Seu caminho até a candidatura" e subtítulo "Conclua estas ações na ordem sugerida. Cada passo aproxima seu perfil do que a vaga procura."
   - **Linha do tempo:** número em círculo verde escuro ligado por uma linha vertical. Cada card mostra "PASSO N", o `titulo`, um selo com o `foco_competencia`, a `acao_pratica` e "X semanas".
   - **Rodapé:** "Voltar ao início" e "Nova análise". **Sem** "Salvar jornada".

8. **Erros**: sem conexão, timeout de 60 s ou erro da API levam de volta ao passo 2, com um aviso que mostra a `mensagem` da API (ou um texto claro em caso de rede) e o botão "Tentar novamente".

**Integração com a API:**
- **Endereço no desenvolvimento:** descubra o IP do PC pelo `Constants.expoConfig?.hostUri` (ex.: `192.168.0.10:8081` vira `http://192.168.0.10:8000`).
- **Endereço na demo:** a variável `EXPO_PUBLIC_API_URL` sobrepõe o automático (URL do túnel).
- **Envio do arquivo:**
  ```ts
  form.append('curriculo', { uri, name, type } as any)
  ```
  O `type` é `application/pdf` ou `application/vnd.openxmlformats-officedocument.wordprocessingml.document`, conforme a extensão.
- **Axios:** `timeout: 60000`. Se o axios falhar com `FormData` no React Native ("Network Error"), avise o Vítor antes de trocar por `fetch`, porque o PRD cita axios.
- **Firewall:** no primeiro uso com `--host 0.0.0.0`, o Windows pode pedir permissão para o Python. É preciso permitir em **redes privadas**, e o celular deve estar na mesma rede Wi-Fi.

**Pronto quando:** o fluxo completo (Home → passo 1 → passo 2 → carregamento → resultado → jornada → nova análise) funciona no Android e no iPhone pelo Expo Go contra o backend local, e os erros aparecem bem. Rode `npx tsc --noEmit` e `npx expo lint`.

### 2. Fase 7 — Preparação da demo

- **`README.md` na raiz:** o que é o projeto, a estrutura, como rodar o backend e o app, as variáveis do `.env` (sem valores) e como rodar os scripts de `qa/`.
- **Túnel de reserva**, para o caso de a rede da faculdade bloquear a conexão entre aparelhos:
  1. instale com `winget install Cloudflare.cloudflared`;
  2. rode `cloudflared tunnel --url http://localhost:8000`;
  3. coloque a URL gerada em `EXPO_PUBLIC_API_URL` e reinicie o Expo com `npx expo start -c`.
- **Checklist da apresentação:** Ollama aberto, backend rodando, celulares na mesma rede ou túnel pronto, um currículo de exemplo no celular.

### 3. Fase 4 — Testes automatizados (pytest em `qa/testes/`)

- **Instalação e configuração:**
  - instale com `uv add --dev pytest` (o `httpx` já está instalado e serve para o `TestClient`);
  - no `backend/pyproject.toml`, adicione `[tool.pytest.ini_options]` com `testpaths = ["../qa/testes"]` e `pythonpath = ["."]`;
  - rode com `uv run pytest` dentro de `backend/`.
- **A IA é sempre simulada:** nenhum teste chama o Groq ou o Ollama. Substitua `ai_service.PROVEDORES` ou `ai_service.gerar_diagnostico`.
- **O que cobrir:**
  - os cenários de `qa/estresse/cenarios.csv` (parametrizados), com o arquivo acima de 5 MB **gerado em memória**;
  - a regressão de `pdf_palavra_por_bloco.pdf`: o texto deve sair em linhas inteiras, não uma palavra por linha;
  - `MultiPartParser.spool_max_size` igual a 5 MB + 1;
  - retentativa: uma resposta inválida seguida de uma válida resulta em 200;
  - `json_validate_failed`: um 400 do Groq deve ser tratado como resposta inválida;
  - fallback: Groq fora do ar leva ao Ollama;
  - o mapeamento dos erros 502 e 503;
  - o corte acima de 12 mil caracteres preenche `avisos`;
  - os cabeçalhos `X-*`;
  - a numeração das etapas;
  - a normalização tipográfica (`\u202f`, `\u2011`).

### 4. Fase 6 — Benchmarks (se der tempo)

- **Script:** use `qa/benchmarks/avaliar_dataset.py`, que hoje mede a acurácia contra o gabarito e a latência.
- **Taxa de quebra de schema:** ainda falta medir. Será preciso instrumentar o `ai_service` (por exemplo, devolver a quantidade de tentativas). Proponha antes de mudar.
- **Ollama:** a matriz completa leva cerca de 50 × 20 s ≈ 17 min, sem custo.
- **Groq:** a matriz completa só depois de combinar a cota com o Vítor.
- **Gráficos:** com `matplotlib` (`uv add --dev matplotlib`), salvos em `qa/benchmarks/`.

### 5. Pendências da Fase 3 (perguntar ao Vítor)

- `reasoning_effort` do Groq: `low` (atual) ou `medium` (talvez mais estável, porém mais lento e mais caro).
- Medição final nos 50 pares, respeitando a cota.
- Falha intermitente de validação (C02×V2 deu 502 uma vez); o log agora mostra o campo e o tipo do erro.
- Contexto do Ollama (padrão de 4.096 tokens): currículos muito longos são cortados em silêncio no fallback. A alternativa é um Modelfile com `num_ctx` maior.
- Atualizar o PRD 6.2 com o campo `avisos` e o nível `baixa`.
- Revisão do `gabarito.csv` pelo Vítor (ainda não feita).

### Depois da entrega

Paper e slides em `qa/docs/`, adiados por decisão do Vítor.

## Ao terminar cada fase

Atualize o checklist do `PLANO.md`, relate o que foi testado (com a saída dos comandos) e aponte o que ficou de fora.
