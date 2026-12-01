# Plano de Desenvolvimento — MVP TEIA

Reorganização do [PRD](PRD.md) (pensado para 4 integrantes) em fases sequenciais para desenvolvimento individual. Cada fase termina com uma validação antes de seguir para a próxima.

---

## Decisões aprovadas

| Tema | Decisão |
| :--- | :--- |
| Repositório | Monorepo: `backend/`, `mobile/` e `qa/` (QA, dataset, benchmarks, paper/slides). Git e GitHub (público) configurados depois pelo autor. |
| Mobile | Expo + TypeScript + Expo Router, estilos com `StyleSheet` e tokens de tema, estado com Context API. Testes em Android e iPhone físicos via Expo Go. |
| Visual | Prints do Figma como referência; paleta do protótipo (`#155B49`, `#0D4033`, `#E5F580`, `#F5F6F2`, `#F7EECF`, `#DEB842`…); fonte Manrope; logo institucional (`logo_teia.svg`) recolorido em `#0D4033`. |
| Backend | Python 3.14 + FastAPI, ambiente gerenciado com `uv`. |
| IA | Groq (`openai/gpt-oss-20b`, substituto do `llama-3.1-8b-instant`, retirado do Groq) como principal e Ollama (`llama3.2:3b`) como fallback **automático**. Prompt calibrado para vagas de **TI**. Módulo `ai_service.py`. |
| Código | Variáveis, funções, arquivos e comentários em português. O contrato JSON segue o PRD. |
| Dataset | 10 currículos fictícios (PDF/DOCX) com compatibilidade controlada + 5 vagas públicas reais de estágio em TI (aprovadas antes do uso). |
| Testes | pytest em `qa/testes/`, com a IA simulada. |
| Benchmarks | Scripts chamam Groq e Ollama diretamente para comparar os provedores (a API mantém só o fallback automático). |
| Demo | IP local na mesma rede Wi-Fi + Cloudflare Tunnel de reserva. |
| Fora do momento | Paper e slides (adiados). |

## Telas do app

| Tela | Conteúdo |
| :--- | :--- |
| Home | Logo, card de destaque fixo, "Suas análises (nesta sessão)" — só em memória, some ao fechar o app —, "Analisar nova vaga", "Dica da TEIA" e botão +. |
| Passo 1 – Vaga | Título\*, Empresa, Objetivo\*, Requisitos\*, Diferenciais. Concatenados em `descricao_vaga`; 100 a 6.000 caracteres no total. |
| Passo 2 – Currículo | Toque para selecionar PDF/DOCX de até 5 MB. Aviso: o arquivo é usado só nesta análise e descartado em seguida. |
| Carregamento | Anel animado + etapas: "Lendo seu currículo…", "Comparando com a vaga…", "Montando sua jornada…". |
| Passo 3 – Resultado | Anel com o score; selo e título por faixa (75–100 Ótima, 50–74 Boa, 25–49 Parcial, 0–24 Baixa); `resumo_diagnostico` como subtítulo; pontos fortes; "Para fortalecer" com selo ALTO (terracota) / MÉDIO (`#DEB842`) / BAIXO (verde) + justificativa; botão "Iniciar minha jornada". |
| Jornada | Linha do tempo: passo, `titulo`, selo `foco_competencia`, `acao_pratica`, "X semanas". Rodapé: "Voltar ao início" e "Nova análise". |
| Erros | Sem conexão, timeout de 30 s ou PDF ilegível: volta ao passo 2 com aviso e botão "Tentar novamente". |

## Estrutura do repositório

```
teia_MVP/
├── PRD.md
├── PLANO.md            ← este arquivo
├── backend/            ← FastAPI (uv)
│   └── app/            main.py, config.py, esquemas.py, extrator.py, ai_service.py, prompts.py
├── mobile/             ← Expo + TypeScript + Expo Router (criado na Fase 5)
└── qa/
    ├── testes/         pytest (unidade, integração, estresse)
    ├── dataset/        curriculos/, vagas/, gabarito.csv
    ├── estresse/       arquivos para cenários de erro
    ├── benchmarks/     scripts, resultados e gráficos
    └── docs/           paper e slides (depois)
```

---

## Fases

### Fase 0 — Ambiente

- [x] Estrutura de pastas e `.gitignore`
- [x] `backend/.env.example`
- [x] Este plano
- [x] Chave do Groq em `backend/.env` (passo 1 do guia)
- [x] Ollama instalado com o modelo `llama3.2:3b` (passo 2)
- [ ] Expo Go no Android e no iPhone (passo 3)
- [x] Definição do logo: institucional (`logo_teia.svg`) recolorido em `#0D4033`
- [x] Modelo do Groq: `llama-3.1-8b-instant` retirado → substituído por `openai/gpt-oss-20b` (PRD atualizado para v1.3)

**Validação:** chave do Groq respondendo, modelo principal disponível e Ollama respondendo localmente. ✅

#### Medições preliminares (30/10/2026)

Mesma vaga e mesmo currículo fictícios, prompt com o schema do PRD, modo JSON, `temperature 0.1`, 2 rodadas por modelo:

| Modelo | Latência | JSON válido | Score (rodada 1 / 2) | Observação |
| :--- | :--- | :--- | :--- | :--- |
| `openai/gpt-oss-20b` (Groq) | 1,31 s / 1,06 s | 2/2 | 70 / 70 | Escolhido |
| `openai/gpt-oss-120b` (Groq) | 1,90 s / 1,86 s | 2/2 | 85 / 75 | — |
| `qwen/qwen3.8-27b` (Groq) | 1,97 s / — | 1/1 | 85 / — | 2ª chamada bloqueada: limite gratuito de 1.000 tokens de saída/min |
| `llama3.2:3b` (Ollama, CPU) | 150,2 s (carga a frio) / 30,6 s | 2/2 | 20 / 20 | Nota incoerente: afirmou ausência de Python, presente no currículo |

#### Guia da Fase 0

**1. Chave do Groq (gratuita)**

1. Acesse <https://console.groq.com> e crie a conta (Google, GitHub ou e-mail).
2. No menu, abra **API Keys** → **Create API Key**, dê um nome (ex.: `teia-mvp`) e copie a chave (começa com `gsk_`). Ela só aparece uma vez.
3. Copie `backend/.env.example` para `backend/.env` e cole a chave em `CHAVE_API_GROQ=`.
4. **Não cole a chave no chat.** Para validar, basta avisar que o `.env` está preenchido: a verificação lê o arquivo sem exibir a chave.

**2. Ollama (fallback local)**

1. Instale pelo terminal: `winget install --id Ollama.Ollama` (ou pelo instalador em <https://ollama.com/download/windows>).
2. Feche e reabra o terminal e baixe o modelo (~2 GB): `ollama pull llama3.2:3b`
3. Teste: `ollama run llama3.2:3b "Responda apenas: ok"`

O Ollama fica rodando em segundo plano em `http://localhost:11434`.

**3. Expo Go**

Instale o app **Expo Go** no Android (Play Store) e no iPhone (App Store). O celular e o PC precisam estar na mesma rede Wi-Fi durante o desenvolvimento.

### Fase 1 — API base *(Integrante 2 no PRD)*

- [x] Projeto `uv` em `backend/` com FastAPI, uvicorn, python-multipart, pypdf, python-docx e pydantic v2
- [x] `GET /api/health`
- [x] `POST /api/analisar` (multipart: `descricao_vaga` + `curriculo`) — resposta provisória com o resumo da extração
- [x] Validações: `descricao_vaga` com 100 a 6.000 caracteres; extensão + assinatura de `.pdf`/`.docx`; até 5 MB
- [x] Extração de texto em memória (pypdf / python-docx, incluindo cabeçalhos, tabelas e caixas de texto do DOCX) e higienização
- [x] Extração híbrida de PDF: se mais de 60% das linhas tiverem uma palavra só (padrão dos PDFs do Google Docs), reextrai no modo layout do pypdf — problema encontrado no teste com um currículo real
- [x] HTTP 422 quando o texto extraído tiver menos de 50 caracteres
- [x] CORS e respostas de erro padronizadas
- [ ] Servidor acessível na rede local (validar com o celular na Fase 5)

**Validação:** testes manuais pelo Swagger (`/docs`).

**Como rodar** (dentro de `backend/`):

```
uv run --env-file .env uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Swagger: <http://localhost:8000/docs>. Na primeira execução com `0.0.0.0`, o Firewall do Windows pode pedir permissão para o Python: permita em **redes privadas** (necessário para o celular acessar a API).

**Contrato de erros** — formato `{"erro": {"codigo": "...", "mensagem": "..."}}`, com a mensagem pronta para exibir:

| HTTP | `codigo` | Quando |
| :--- | :--- | :--- |
| 413 | `ARQUIVO_MUITO_GRANDE` | Currículo acima de 5 MB |
| 415 | `FORMATO_NAO_SUPORTADO` | Extensão diferente de PDF/DOCX ou conteúdo que não confere com a extensão |
| 422 | `DESCRICAO_INVALIDA` | Descrição vazia, com menos de 100 ou mais de 6.000 caracteres |
| 422 | `REQUISICAO_INVALIDA` | Arquivo do currículo não enviado |
| 422 | `ARQUIVO_CORROMPIDO` | PDF/DOCX que não abre (corrompido ou protegido por senha) |
| 422 | `CURRICULO_ILEGIVEL` | Menos de 50 caracteres extraídos (ex.: PDF escaneado) |
| 404 / 405 | `ROTA_NAO_ENCONTRADA` / `METODO_NAO_PERMITIDO` | Rota ou método inválido |
| 500 | `ERRO_INTERNO` | Falha inesperada |

### Fase 2 — Dataset *(Integrante 4)*

- [x] Pesquisar 5 vagas públicas reais de estágio em TI, com fonte → aprovadas (texto reestruturado, em `qa/dataset/vagas/*.json`)
- [x] Gerar 10 currículos fictícios (5 PDF e 5 DOCX, layouts variados) → perfis aprovados
- [x] `qa/dataset/gabarito.csv`: matriz completa de 50 pares, níveis `alta`/`media`/`baixa`/`nula` (critérios em `qa/dataset/README.md`)
- [x] Arquivos de estresse em `qa/estresse/` + `cenarios.csv` com o resultado esperado de cada um (13 cenários conferidos, incluindo a regressão do PDF do Google Docs)
- [x] Teste com currículo real do autor (PDF do Google Docs e DOCX) — o arquivo não é versionado
- [ ] Revisão do gabarito pelo autor

**Validação:** aprovação das vagas e dos perfis dos currículos (feita) e revisão do gabarito.

### Fase 3 — Motor de IA *(Integrante 1)*

- [x] Confirmar o modelo do Groq (feito na Fase 0: `openai/gpt-oss-20b`)
- [x] Fallback × timeout: app espera até 60 s (PRD RNF02 atualizado); Ollama pré-carregado ao iniciar a API; Groq até 15 s; prazo total da IA 55 s
- [x] `ai_service.py`: cliente OpenAI SDK para Groq e Ollama; o Ollama assume qualquer falha do Groq
- [x] Schema estrito (`json_schema`, `strict`), `temperature 0.1`, validação Pydantic e 1 retentativa por provedor (RF07)
- [x] Erros novos: 502 `RESPOSTA_IA_INVALIDA` e 503 `IA_INDISPONIVEL`
- [x] Currículo acima de 12 mil caracteres é cortado e o aluno é avisado no campo `avisos` do JSON
- [x] Metadados nos cabeçalhos `X-Provedor-IA`, `X-Modelo-IA` e `X-Tempo-IA-Ms`
- [x] System prompt de recrutamento técnico em TI (`prompts.py`), em 2ª pessoa, com as faixas de score do gabarito
- [x] Script de avaliação `qa/benchmarks/avaliar_dataset.py` (17 pares de calibração ou os 50)
- [x] Calibração no subconjunto de 17 pares (resultados em `qa/benchmarks/resultados/`):
  - Rodada `base`: 75% de nível exato, 94% a até 1 nível; 7 recusas de schema (400) por causa do campo `etapa` gerado como texto
  - Rodada `v2` (prompt atual): 62% exato, 100% a até 1 nível, nenhuma recusa de schema; tempo médio 1,9 s, máximo 4,5 s
  - Mudanças da v2: a IA não gera mais `etapa` (o backend numera), "diferencial nunca é ALTO", faixa 0–24 só para formação fora da área, schema sem restrições que o modo estrito não suporta
  - Variação alta entre chamadas do mesmo par (até 20 pontos)
- [x] Teste ponta a ponta em 30/10: `/api/analisar` com HTTP 200 pelo Groq (1,7 s) e caminho do fallback só no Ollama (20,7 s, schema válido, nota 50 contra 90 do Groq)
- [ ] Decidir `reasoning_effort` (`low` atual × `medium`) e fazer a medição final nos 50 pares (~115 mil tokens; respeitar a cota diária)
- [ ] Investigar a falha intermitente de validação Pydantic (C02×V2 deu 502 uma vez; o log agora mostra campo e tipo do erro)
- [ ] Decidir o contexto do Ollama (padrão de 4.096 tokens) para currículos longos no fallback
- [ ] Decidir se o PRD 6.2 passa a documentar o campo `avisos` e o nível `baixa`

**Validação:** notas coerentes com o gabarito e resposta em menos de 6 s pelo Groq.

### Fase 4 — Testes automatizados *(Integrante 4)*

- [ ] pytest em `qa/testes/` com a IA simulada
- [ ] Extração, validações, retentativa e fallback
- [ ] Cenários de estresse do dataset

**Validação:** suíte completa passando.

### Fase 5 — App mobile *(Integrante 3)*

- [x] Criar `mobile/` com `create-expo-app` (Expo SDK 58, o mesmo do Expo Go das lojas); exemplos do template removidos
- [x] Tema (paleta + Manrope) e logo institucional recolorido; ícones com `lucide-react-native`
- [x] Estado com Context API (rascunho do fluxo + análises da sessão só em memória)
- [x] Home, Passo 1, Passo 2, Carregamento, Resultado e Jornada
- [x] Envio multipart com axios, timeout de 60 s e mensagens de erro da API
- [x] URL da API automática no desenvolvimento; `EXPO_PUBLIC_API_URL` na demo
- [x] Mínimo de 100 caracteres conta só o texto digitado; X pede confirmação se houver rascunho
- [x] `tsc` e `expo lint` sem erros; telas conferidas na versão web (largura de celular)
- [ ] Teste no Android e no iPhone pelo Expo Go, contra o backend real

**Validação:** fluxo completo no Android e no iPhone.

### Fase 6 — Benchmarks *(Integrante 4)*

- [ ] Script que roda o dataset no Groq e no Ollama (chamada direta a cada provedor)
- [ ] Latência média e taxa de quebra de schema
- [ ] Gráficos (matplotlib) e resultados em `qa/benchmarks/`

**Validação:** números consolidados para o relatório.

### Fase 7 — Preparação da demo

- [ ] Cloudflare Tunnel de reserva
- [x] README enxuto: como subir o backend e o mobile em outra máquina
- [ ] Checklist da apresentação

**Validação:** ensaio completo da apresentação.

### Depois

- [ ] Paper (Metodologia de Teste, Resultados e Discussão) e slides em `qa/docs/`
