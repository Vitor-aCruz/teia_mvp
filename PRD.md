# Documento de Requisitos de Produto (PRD)

**Projeto:** Sistema Inteligente de Diagnóstico Curricular e Geração de Roadmap (MVP)  
**Contexto Institucional:** Projeto Integrador / PjBL – Sistemas de Informação  
**Público-Alvo:** Discentes e Núcleo de Carreiras (TEIA)  
**Versão:** 1.3 — troca do modelo principal: o `llama-3.1-8b-instant` foi retirado do Groq e substituído pelo `openai/gpt-oss-20b` (pesos abertos, Apache 2.0)  
**Stack Definida:** Frontend Mobile em **React Native** | Backend em **Python (FastAPI)** | IA: **GPT-OSS 20B (Groq)** / **Llama 3.2 3B (Ollama)**  

---

## 1. Visão Geral e Declaração do Problema

### 1.1 Contexto
O processo de encaminhamento de alunos para vagas de estágio e emprego no Núcleo de Carreiras (TEIA) enfrenta um gargalo operacional: os discentes desconhecem as lacunas reais dos seus currículos em relação às demandas do mercado e submetem perfis genéricos. A triagem manual sob demanda direta das empresas sobrecarrega a equipe interna.

### 1.2 Proposta de Valor
Desenvolver um aplicativo mobile em que o aluno submete a descrição de uma vaga e anexa seu currículo (PDF/DOCX). O sistema extrai o texto, aciona um modelo de IA open-source com saída estruturada via backend em Python e retorna:
1. Percentual de aderência (*Match Score* de 0 a 100%).
2. Diagnóstico objetivo de lacunas (*gap analysis* de hard e soft skills).
3. Roadmap acionável em etapas práticas para suprir as exigências da oportunidade.

---

## 2. Escopo do MVP

### 2.1 No Escopo
* **Aplicativo Mobile (React Native):**
  * Campo de texto para colagem da descrição da vaga.
  * Seletor nativo de arquivos do dispositivo (PDF/DOCX) via `DocumentPicker`.
  * Indicadores visuais de carregamento reativo durante a inferência.
  * Telas de resultado: Score geral, pontos fortes, lacunas e timeline do roadmap.
* **Backend API (Python / FastAPI):**
  * Rota multipart para upload de arquivo e texto da vaga.
  * Extração e higienização de texto de arquivos `.pdf` e `.docx` em memória.
  * Validação de payload via Pydantic e tolerância a falhas com retentativa (*retry*).
  * Camada de abstração de IA compatível com a API OpenAI (Groq Cloud com GPT-OSS 20B como principal e Ollama com Llama 3.2 3B como fallback).
* **Efemeridade:** Processamento em memória sem armazenamento de dados sensíveis ou persistência em banco nesta fase.

### 2.2 Fora do Escopo
* Sistema de autenticação de usuários e perfis persistentes.
* Persistência de currículos ou histórico de consultas em banco de dados.
* OCR de PDFs baseados puramente em imagens escaneadas.
* Integração direta via web scraping com plataformas de vagas (Gupy, LinkedIn, Catho).
* Geração de currículo reescrito (o foco é estritamente diagnóstico e capacitação).

---

## 3. Arquitetura do Sistema e Stack Tecnológica

### 3.1 Componentes Técnicos
* **Mobile Client:** React Native (gerenciado via Expo ou React Native CLI).
  * Dependências centrais: `expo-document-picker` (ou `react-native-document-picker`), `axios` para consumo HTTP, gerenciador de estado nativo (`useState`/`Context API`).
* **Backend API:** Python 3.11+ com FastAPI.
  * Bibliotecas: `pypdf`, `python-docx`, `pydantic` v2, `openai` (client SDK), `uvicorn`, `python-multipart`.
* **Motor de IA:**
  * **Provedor Principal:** Groq API executando `openai/gpt-oss-20b` (latência ~1 a 2s, gratuito).
  * **Provedor de Contingência:** Ollama local executando `llama3.2:3b` (para testes offline).

### 3.2 Diagrama de Comunicação
```
[ Dispositivo Móvel: App React Native ]
                    │
                    │ HTTP POST /api/analisar (multipart/form-data)
                    ▼
[ Backend: FastAPI (Python) ]
  ├── 1. Parser (pypdf / python-docx) -> Extrai texto bruto em memória
  ├── 2. Validador (Pydantic)         -> Checa densidade textual e caracteres
  └── 3. AI Service (Adapter)
         │
         ├── [Nuvem]: Groq API (GPT-OSS 20B)
         └── [Fallback Local]: Ollama (Llama 3.2 3B)
                    │
                    ▼ Retorno JSON Estruturado
[ Renderização no React Native: Score, Gaps, Roadmap Timeline ]
```

---

## 4. Requisitos Funcionais (RF)

| ID | Requisito | Descrição / Critério de Aceitação | Prioridade |
| :--- | :--- | :--- | :--- |
| **RF01** | Entrada de Dados da Vaga | Área de texto editável com validação de limite: mínimo de 100 caracteres e máximo de 6.000 caracteres. Bloqueio de envio em branco. | Alta |
| **RF02** | Seleção de Documento Mobile | Integração com seletor nativo do sistema operacional (Android/iOS) permitindo anexar arquivos `.pdf` e `.docx` de até 5 MB. | Alta |
| **RF03** | Extração de Texto no Backend | O serviço Python deve extrair o texto limpo do arquivo recebido. Se o arquivo contiver menos de 50 caracteres (ex.: PDF digitalizado em imagem), retornar código HTTP 422 informando a impossibilidade de leitura. | Alta |
| **RF04** | Mecanismo de Matching via LLM | O modelo deve confrontar os requisitos mandatórios e diferenciais da vaga contra a formação e histórico do candidato, gerando um índice percentual de 0 a 100%. | Alta |
| **RF05** | Diagnóstico de Gaps | Mapeamento explícito das competências técnicas e conceituais faltantes, categorizadas por nível de impacto: `ALTO`, `MEDIO` ou `BAIXO`. | Alta |
| **RF06** | Geração do Roadmap | Estruturação de plano formativo em etapas sequenciais (Fases 1, 2, 3...) contendo: título da fase, competência em foco, atividade prática proposta e tempo estimado em semanas. | Alta |
| **RF07** | Validação de Schema JSON | Saída estritamente conformada ao modelo Pydantic. Caso a resposta venha com JSON malformado, o backend deve executar 1 retentativa automática antes de propagar erro. | Alta |
| **RF08** | Exibição Mobile dos Resultados | Apresentação visual composta por: Gauge/Badge com a nota percentual, lista de pontos fortes em verde, cards de gaps sinalizados por cor de gravidade e lista encadeada (timeline) para as etapas do roadmap. | Alta |

---

## 5. Requisitos Não-Funcionais (RNF)

* **RNF01 – Latência Máxima de Resposta:** O tempo total entre o clique de envio e a exibição em tela não deve ultrapassar 6 segundos operando na nuvem (Groq).
* **RNF02 – Tratamento de Rede Mobile:** O cliente React Native deve implementar timeout explícito de 60 segundos com mensagem clara caso a conexão com a API falhe ou a máquina de backend esteja inacessível na rede local. *(v1.3: ampliado de 30 s para 60 s para que o fallback local no Ollama, que leva cerca de 30 s por análise, consiga responder quando o Groq falhar.)*
* **RNF03 – Custo de Operação:** Manter custo zero (R$ 0,00) por meio da utilização exclusiva de tecnologias livres e camadas gratuitas de API.
* **RNF04 – Privacidade:** Nenhuma informação curricular ou pessoal deve ser persistida em disco local do backend após a conclusão da resposta HTTP.
* **RNF05 – Responsividade Mobile:** Interface adaptável a diferentes resoluções de telas de smartphones (360px a 430px de largura física).

---

## 6. Especificação das Interfaces e Contratos de Dados

### 6.1 Endpoint da API (FastAPI)
* **Rota:** `POST /api/analisar`
* **Content-Type:** `multipart/form-data`
* **Parâmetros:**
  * `descricao_vaga` (string, required): Texto com os requisitos e atribuições.
  * `curriculo` (UploadFile, required): Arquivo binário (`.pdf` ou `.docx`).

### 6.2 Schema JSON de Retorno (Pydantic / LLM Output)
```json
{
  "score_compatibilidade": 72,
  "resumo_diagnostico": "Candidato atende aos fundamentos de lógica e banco de dados, contudo não apresenta vivência prática no framework requisitado.",
  "pontos_fortes": [
    "Formação em andamento aderente à área de TI",
    "Domínio da linguagem Python e comandos relacionais SQL"
  ],
  "lacunas_identificadas": [
    {
      "competencia": "FastAPI e Arquitetura REST",
      "impacto": "ALTO",
      "justificativa": "A vaga exige criação e manutenção de rotas assíncronas em FastAPI, ausente no histórico do discente."
    },
    {
      "competencia": "Testes Unitários com Pytest",
      "impacto": "MEDIO",
      "justificativa": "Mencionado como requisito diferencial pela empresa parceira."
    }
  ],
  "roadmap_capacitacao": [
    {
      "etapa": 1,
      "titulo": "Fundamentos de APIs com FastAPI",
      "foco_competencia": "FastAPI e Pydantic",
      "acao_pratica": "Desenvolver um CRUD de tarefas com validação de schemas e documentação automática Swagger.",
      "tempo_estimado_semanas": 2
    },
    {
      "etapa": 2,
      "titulo": "Persistência e Testes de Integração",
      "foco_competencia": "SQLModel / Pytest",
      "acao_pratica": "Implementar cobertura de testes unitários nas rotas da API criada na etapa anterior.",
      "tempo_estimado_semanas": 2
    }
  ]
}
```

---

## 7. Divisão de Trabalho Detalhada (Equipe de 4 Pessoas)

A matriz de responsabilidades distribui as frentes de forma desacoplada, considerando a stack React Native + Python FastAPI + IA Open-Source:

### Integrante 1: Engenharia de IA & LLM Ops
* **Foco:** Pipeline de inferência, engenharia de prompt e garantia do contrato JSON.
* **Tarefas Técnicas:**
  * Configurar a camada de inferência via Groq SDK (`openai/gpt-oss-20b`) e ambiente de contingência local com Ollama (`llama3.2:3b`).
  * Construir e refinar o *system prompt* especialista em recrutamento técnico, calibrando penalidades de nota por ausência de requisitos obrigatórios.
  * Assegurar a integridade estrutural da saída JSON (compatibilidade com o schema Pydantic) e calibrar parâmetros determinísticos (`temperature: 0.1`).
  * Criar o mecanismo de retentativa automática no módulo de IA caso ocorra quebra de formatação.
* **Entregável Principal:** Módulo Python `ai_service.py` testado e validado isoladamente contra entradas reais.

### Integrante 2: Backend Core, Parsers & Orquestração (Python / FastAPI)
* **Foco:** Construção da API, extração de texto de documentos e regras de negócio.
* **Tarefas Técnicas:**
  * Desenvolver a API FastAPI (`main.py`) com as rotas `POST /api/analisar` e `GET /api/health`.
  * Implementar parsers em memória para extração de texto de arquivos `.pdf` (`pypdf`) e `.docx` (`python-docx`).
  * Configurar validação de payload via Pydantic, limites de tamanho de arquivo (máx. 5 MB) e detecção de PDFs escaneados por imagem (retorno HTTP 422).
  * Habilitar middlewares de CORS e tratamento de exceções HTTP padronizadas.
* **Entregável Principal:** Servidor FastAPI executando e testável via Swagger (`/docs`), exposto na rede local para consumo pelo app mobile.

### Integrante 3: Frontend Mobile & UX (React Native)
* **Foco:** Interface do usuário, seleção de arquivos nativa e consumo de API.
* **Tarefas Técnicas:**
  * Criar a estrutura do app React Native (Expo ou Bare CLI) com navegação fluida e design mobile-first.
  * Desenvolver o formulário de entrada: campo de texto da vaga e seletor nativo de documentos (`expo-document-picker` ou biblioteca equivalente).
  * Implementar a requisição multipart/form-data via Axios, garantindo a formatação correta do arquivo (`uri`, `name`, `type`) e tratamento de IP no emulador/dispositivo físico.
  * Implementar telas de feedback reativo (*loaders/skeleton*) e renderização final: indicador de score, cards de lacunas com distinção de severidade e linha do tempo do roadmap.
* **Entregável Principal:** Aplicativo React Native funcional, validado em dispositivo físico ou emulador.

### Integrante 4: QA, Validação Experimental, Métricas & Documentação Acadêmica
* **Foco:** Dataset de testes, benchmarks de hardware/latência e redação científica.
* **Tarefas Técnicas:**
  * Estruturar um dataset de testes com 10 currículos e 5 vagas reais de estágio com variados graus de compatibilidade (alta, média e nula).
  * Executar baterias de teste comparativas medindo: latência média de inferência (Groq Nuvem vs Ollama CPU) e taxa de erro/quebra de schema.
  * Auditar cenários de estresse (envio de PDFs corrompidos, arquivos sem texto, descrições muito curtas).
  * Escrever as seções do paper acadêmico (Resultados e Discussão, Metodologia de Teste e Gráficos de Desempenho) e consolidar os slides da apresentação.
* **Entregável Principal:** Relatório de testes com gráficos de latência/acurácia e documento acadêmico final formatado nas normas da UNDB.

---

## 8. Desafios de Engenharia e Pontos de Atenção (React Native + Python)

1. **Configuração de Conexão no React Native (Localhost vs IP Local):**
   * Emuladores Android mapeiam o host da máquina como `http://10.0.2.2:8000`.
   * Dispositivos físicos conectados via Wi-Fi precisam do IP local da máquina de desenvolvimento (ex.: `http://192.168.1.X:8000`) ou de um túnel (ex.: `ngrok` ou Cloudflare Tunnel) para acessar o backend FastAPI.
2. **Manipulação de Binários no React Native:**
   * Garantir que o `FormData` no React Native monte o arquivo com os metadados corretos:
     `{ uri, type: 'application/pdf', name: 'curriculo.pdf' }`.
3. **Gerenciamento de Feedback de Espera:**
   * Em dispositivos móveis, requisições síncronas de 2 a 5 segundos necessitam de animações ou *skeleton loaders* para evitar a percepção de congelamento da interface.
