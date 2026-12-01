"""Gera os 10 currículos fictícios do dataset em PDF e DOCX, com layouts variados.

Uso (dentro de backend/):
    uv run python ../qa/dataset/gerar_curriculos.py

Todas as pessoas, contatos e experiências são fictícios. Os textos usam apenas
caracteres latin-1 (sem "•" ou "–"), limite das fontes padrão do PDF.
"""

from datetime import datetime, timezone
from pathlib import Path

import docx
from fpdf import FPDF
from fpdf.enums import XPos, YPos

PASTA_SAIDA = Path(__file__).parent / "curriculos"
VERDE = (21, 91, 73)
VERDE_CLARO = (230, 240, 232)
TEXTO = (16, 46, 40)

CURRICULOS = [
    {
        "id": "C01",
        "arquivo": "C01_lucas_ribeiro",
        "formato": "pdf",
        "layout": "uma_coluna",
        "nome": "Lucas Almeida Ribeiro",
        "titulo": "Estudante de Sistemas de Informação - 6º período",
        "contato": ["São Luís/MA", "(98) 90000-0001", "lucas.ribeiro@exemplo.com"],
        "objetivo": "Estágio em desenvolvimento back-end com Python.",
        "formacao": ["Bacharelado em Sistemas de Informação - UNDB (2024 - 2027, 6º período)"],
        "experiencia": [
            "Desenvolvedor voluntário - Projeto de Extensão Conecta Bairro, UNDB (mar/2025 - atual): "
            "API REST em FastAPI para cadastro das famílias atendidas, com PostgreSQL, autenticação "
            "JWT e testes automatizados com pytest.",
        ],
        "projetos": [
            "Sistema de gestão de biblioteca (Django + PostgreSQL): cadastro de livros e empréstimos, "
            "painel administrativo e relatórios. Publicado em servidor Linux (Ubuntu) com Docker Compose.",
            "API de controle financeiro pessoal (FastAPI + SQLAlchemy): rotas assíncronas, validação "
            "com Pydantic e documentação automática no Swagger.",
            "Bot de Telegram em Python para lembrar a turma das datas de provas.",
        ],
        "habilidades": [
            "Python", "Django", "FastAPI", "Flask (básico)", "PostgreSQL", "MySQL", "SQLAlchemy",
            "pytest", "Git e GitHub", "Docker (básico)", "Linux (Ubuntu)", "HTML e CSS (básico)",
        ],
        "idiomas": ["Inglês intermediário (leitura técnica fluente)"],
        "cursos": ["Python Avançado - Alura (40h)", "Docker para Desenvolvedores - Udemy (12h)"],
    },
    {
        "id": "C02",
        "arquivo": "C02_beatriz_nogueira",
        "formato": "docx",
        "layout": "tabela",
        "nome": "Beatriz Costa Nogueira",
        "titulo": "Estudante de Sistemas de Informação - 5º período",
        "contato": ["São Luís/MA", "(98) 90000-0002", "beatriz.nogueira@exemplo.com"],
        "objetivo": "Estágio em desenvolvimento front-end com React.",
        "formacao": ["Bacharelado em Sistemas de Informação - UNDB (2024 - 2028, 5º período)"],
        "experiencia": [
            "Monitora de Programação Web - UNDB (ago/2025 - atual): apoio aos alunos em HTML, CSS e "
            "JavaScript, correção de exercícios e plantões de dúvidas.",
        ],
        "projetos": [
            "Portfólio pessoal em React + TypeScript com Vite, publicado na Vercel.",
            "Aplicativo de tarefas em React com Context API e hooks (useState, useEffect, useReducer), "
            "consumindo uma API REST com Axios.",
            "Clone da interface de uma rede social com React Router e componentes reutilizáveis; "
            "testes de componentes com Jest e Testing Library.",
        ],
        "habilidades": [
            "React.js", "JavaScript (ES6+)", "TypeScript", "Context API", "React Router", "HTML5",
            "CSS3", "Tailwind CSS", "Git e GitHub (fluxo de pull requests)", "Consumo de APIs REST",
            "Jest", "Figma (básico)",
        ],
        "idiomas": ["Inglês avançado"],
        "cursos": ["React do Zero ao Avançado - Rocketseat (60h)", "TypeScript Essencial - Alura (16h)"],
    },
    {
        "id": "C03",
        "arquivo": "C03_rafael_cardoso",
        "formato": "pdf",
        "layout": "duas_colunas",
        "nome": "Rafael Mendes Cardoso",
        "titulo": "Estudante de Sistemas de Informação - 7º período",
        "contato": ["São Luís/MA", "(98) 90000-0003", "rafael.cardoso@exemplo.com"],
        "objetivo": "Estágio em Business Intelligence e análise de dados.",
        "formacao": ["Bacharelado em Sistemas de Informação - UNDB (2023 - 2027, 7º período)"],
        "experiencia": [
            "Estagiário administrativo de dados - Distribuidora Ilha Bela, São Luís (fev/2025 - jan/2026): "
            "consolidação de planilhas de vendas, dashboards em Power BI para a diretoria comercial e "
            "automação de relatórios semanais com Power Query.",
        ],
        "projetos": [
            "Dashboard de evasão escolar com dados abertos do INEP: tratamento em Python (pandas), "
            "modelagem em estrela e visualização em Power BI com medidas DAX.",
            "Análise de vendas com consultas SQL em SQL Server (joins, CTEs e funções de janela).",
        ],
        "habilidades": [
            "SQL (SQL Server, PostgreSQL)", "Power BI (DAX, Power Query)", "Python (pandas, matplotlib)",
            "Excel avançado (tabelas dinâmicas, PROCX)", "ETL", "Estatística descritiva", "Git (básico)",
        ],
        "idiomas": ["Inglês intermediário"],
        "cursos": [
            "Formação Power BI - Data Science Academy (40h)",
            "SQL para Análise de Dados - Alura (20h)",
        ],
    },
    {
        "id": "C04",
        "arquivo": "C04_joao_lima",
        "formato": "docx",
        "layout": "cabecalho",
        "nome": "João Victor Pereira Lima",
        "titulo": "Estudante de Tecnologia em Redes de Computadores - 4º período",
        "contato": ["São Luís/MA", "(98) 90000-0004", "joao.lima@exemplo.com"],
        "objetivo": "Estágio em infraestrutura de TI, redes e suporte técnico.",
        "formacao": ["Tecnologia em Redes de Computadores - UNDB (2025 - 2027, 4º período)"],
        "experiencia": [
            "Suporte técnico voluntário - Laboratório de Informática da UNDB (fev/2026 - atual): "
            "atendimento a alunos e professores, instalação de Windows 10/11, manutenção de "
            "impressoras e registro de chamados no GLPI.",
            "Auxiliar técnico - Conecta Info, São Luís (jan/2025 - dez/2025): montagem e manutenção "
            "de computadores, crimpagem de cabos de rede e configuração de roteadores Wi-Fi.",
        ],
        "projetos": [
            "Laboratório doméstico com Proxmox: máquinas virtuais com Ubuntu Server e Windows Server "
            "2022 (Active Directory, DNS e DHCP).",
            "Projeto de rede para uma escola fictícia no Cisco Packet Tracer: VLANs, roteamento "
            "estático e listas de controle de acesso.",
        ],
        "habilidades": [
            "Redes TCP/IP", "Endereçamento IPv4 e sub-redes", "VLANs", "Cabeamento estruturado",
            "Windows 10/11 e Windows Server", "Active Directory", "Linux (Ubuntu Server)",
            "Virtualização (Proxmox, VirtualBox)", "AWS (fundamentos)",
            "Segurança da informação (firewall, backup, atualizações)", "GLPI",
        ],
        "idiomas": ["Inglês intermediário (leitura de documentação técnica)"],
        "cursos": [
            "CCNA: Introduction to Networks - Cisco Networking Academy (70h)",
            "AWS Cloud Practitioner Essentials - AWS Skill Builder (6h)",
        ],
    },
    {
        "id": "C05",
        "arquivo": "C05_camila_ferreira",
        "formato": "pdf",
        "layout": "uma_coluna",
        "nome": "Camila Rocha Ferreira",
        "titulo": "Estudante de Sistemas de Informação - 5º período",
        "contato": ["São Luís/MA", "(98) 90000-0005", "camila.ferreira@exemplo.com"],
        "objetivo": "Estágio em QA e qualidade de software.",
        "formacao": ["Bacharelado em Sistemas de Informação - UNDB (2024 - 2028, 5º período)"],
        "experiencia": [
            "Testadora voluntária - Fábrica de Software da UNDB (mar/2025 - atual): elaboração de "
            "casos de teste, testes funcionais e de regressão em sistema web acadêmico, registro e "
            "acompanhamento de bugs no Jira e participação nas cerimônias Scrum.",
        ],
        "projetos": [
            "Automação dos testes de login e cadastro com Selenium WebDriver em Java e JUnit.",
            "Coleção de testes no Postman para uma API pública de CEP, validando status e campos.",
            "Cenários BDD em Gherkin para o fluxo de matrícula do sistema da Fábrica de Software.",
        ],
        "habilidades": [
            "Testes manuais (funcionais, regressão, exploratórios)", "Casos de teste", "Postman",
            "Selenium WebDriver (básico)", "Java (básico)", "Gherkin/BDD",
            "SQL (consultas para validação de dados)", "HTML e CSS", "DevTools do navegador", "Jira",
            "Scrum e Kanban", "Git (básico)",
        ],
        "idiomas": ["Inglês intermediário"],
        "cursos": [
            "Preparatório CTFL - Fundamentos de Teste de Software, Udemy (20h)",
            "Testes de API com Postman - Alura (8h)",
        ],
    },
    {
        "id": "C06",
        "arquivo": "C06_pedro_sousa",
        "formato": "docx",
        "layout": "simples",
        "nome": "Pedro Henrique Sousa",
        "titulo": "Estudante de Análise e Desenvolvimento de Sistemas - 3º período",
        "contato": ["São Luís/MA", "(98) 90000-0006", "pedro.sousa@exemplo.com"],
        "objetivo": "Primeiro estágio em desenvolvimento de software.",
        "formacao": [
            "Tecnologia em Análise e Desenvolvimento de Sistemas - UNDB (2025 - 2027, 3º período)"
        ],
        "experiencia": [
            "Atendente - Lanchonete Sabor da Ilha, São Luís (2023 - 2024): atendimento ao cliente e "
            "controle de caixa.",
        ],
        "projetos": [
            "Site de receitas em HTML, CSS e JavaScript puro, com busca e filtros.",
            "API simples em Node.js com Express para lista de compras, com dados em MySQL (disciplina "
            "de Programação Web).",
            "Exercícios de lógica e estruturas de dados em Python (disciplina de Algoritmos).",
        ],
        "habilidades": [
            "JavaScript", "HTML", "CSS", "Node.js (básico)", "Express (básico)", "Python (básico)",
            "MySQL (básico)", "Git (básico)", "Lógica de programação",
        ],
        "idiomas": ["Inglês básico"],
        "cursos": ["Lógica de Programação - Curso em Vídeo (40h)"],
    },
    {
        "id": "C07",
        "arquivo": "C07_larissa_araujo",
        "formato": "pdf",
        "layout": "duas_colunas",
        "nome": "Larissa Martins Araújo",
        "titulo": "Estudante de Administração - 6º período",
        "contato": ["São Luís/MA", "(98) 90000-0007", "larissa.araujo@exemplo.com"],
        "objetivo": "Estágio em análise de dados e indicadores de negócio.",
        "formacao": ["Bacharelado em Administração - UNDB (2024 - 2027, 6º período)"],
        "experiencia": [
            "Estagiária administrativa - Clínica Vida Plena, São Luís (mar/2025 - atual): controle de "
            "indicadores de atendimento em Excel, relatórios mensais para a gerência e apoio ao "
            "contas a pagar.",
            "Jovem aprendiz - Supermercado Bom Preço (2022 - 2023): apoio ao setor de compras e ao "
            "controle de estoque.",
        ],
        "projetos": [
            "Painel de indicadores de vendas em Power BI (projeto de curso), com faturamento por mês "
            "e por vendedor.",
        ],
        "habilidades": [
            "Excel avançado (tabelas dinâmicas, PROCV, gráficos)", "Power BI (básico)",
            "SQL (básico)", "Google Planilhas", "Gestão de indicadores (KPIs)",
            "Comunicação e organização",
        ],
        "idiomas": ["Inglês básico", "Espanhol intermediário"],
        "cursos": [
            "Power BI para Iniciantes - Fundação Bradesco (20h)",
            "Introdução ao SQL - Alura (10h)",
        ],
    },
    {
        "id": "C08",
        "arquivo": "C08_gabriel_santos",
        "formato": "docx",
        "layout": "tabela",
        "nome": "Gabriel Oliveira Santos",
        "titulo": "Estudante de Ciência da Computação - 2º período",
        "contato": ["São Luís/MA", "(98) 90000-0008", "gabriel.santos@exemplo.com"],
        "objetivo": "Estágio em TI para aplicar os conhecimentos do curso e ganhar experiência prática.",
        "formacao": ["Bacharelado em Ciência da Computação - UNDB (2026 - 2029, 2º período)"],
        "experiencia": [
            "Sem experiência profissional formal. Faço montagem e manutenção de computadores para "
            "familiares e vizinhos.",
        ],
        "projetos": [
            "Calculadora e jogo da velha em C (disciplina de Introdução à Programação).",
            "Sistema de cadastro de alunos em Java com orientação a objetos (disciplina de POO).",
        ],
        "habilidades": [
            "Lógica de programação", "C", "Java (básico)", "Linux (uso diário, terminal básico)",
            "Git (básico)", "Montagem e manutenção de computadores", "Noções de redes",
        ],
        "idiomas": ["Inglês intermediário"],
        "cursos": [
            "Introdução às Redes - Cisco Networking Academy (em andamento)",
            "Linux Essentials - Fundação Bradesco (15h)",
        ],
    },
    {
        "id": "C09",
        "arquivo": "C09_mariana_coelho",
        "formato": "pdf",
        "layout": "uma_coluna",
        "nome": "Mariana Duarte Coelho",
        "titulo": "Estudante de Direito - 8º período",
        "contato": ["São Luís/MA", "(98) 90000-0009", "mariana.coelho@exemplo.com"],
        "objetivo": "Estágio em escritório de advocacia na área cível.",
        "formacao": ["Bacharelado em Direito - UNDB (2023 - 2027, 8º período)"],
        "experiencia": [
            "Estagiária jurídica - Coelho & Martins Advogados Associados (fev/2025 - atual): "
            "petições iniciais e contestações, pesquisa de jurisprudência e controle de prazos "
            "processuais no PJe.",
            "Estagiária - Núcleo de Prática Jurídica da UNDB (2024): atendimento à população e "
            "triagem de casos de família.",
        ],
        "projetos": ["Membro da Liga Acadêmica de Direito Civil (2024 - atual)."],
        "habilidades": [
            "Redação jurídica", "Pesquisa de jurisprudência", "Direito Civil e Processual Civil",
            "PJe", "Microsoft Word e Excel (intermediário)", "Oratória",
        ],
        "idiomas": ["Inglês intermediário"],
        "cursos": ["Prática em Processo Civil - ESA OAB/MA (30h)", "Oratória Jurídica (12h)"],
    },
    {
        "id": "C10",
        "arquivo": "C10_ana_lopes",
        "formato": "docx",
        "layout": "cabecalho",
        "nome": "Ana Clara Barbosa Lopes",
        "titulo": "Estudante de Enfermagem - 6º período",
        "contato": ["São Luís/MA", "(98) 90000-0010", "ana.lopes@exemplo.com"],
        "objetivo": "Estágio extracurricular em enfermagem hospitalar.",
        "formacao": ["Bacharelado em Enfermagem - UNDB (2024 - 2028, 6º período)"],
        "experiencia": [
            "Estágio curricular - Hospital Municipal de São Luís (2026): aferição de sinais vitais, "
            "administração de medicamentos sob supervisão, curativos e registros em prontuário "
            "eletrônico.",
            "Monitora de Anatomia Humana - UNDB (2025).",
        ],
        "projetos": [],
        "habilidades": [
            "Sinais vitais", "Curativos", "Administração de medicamentos", "Biossegurança",
            "Humanização do atendimento", "Prontuário eletrônico", "Trabalho em equipe multiprofissional",
            "Pacote Office (básico)",
        ],
        "idiomas": ["Inglês básico"],
        "cursos": [
            "Suporte Básico de Vida (BLS) - American Heart Association (8h)",
            "Primeiros Socorros - Cruz Vermelha (16h)",
        ],
    },
]


def secoes_principais(cv: dict) -> list[tuple[str, list[str]]]:
    secoes = [
        ("Objetivo", [cv["objetivo"]]),
        ("Formação", cv["formacao"]),
        ("Experiência", cv["experiencia"]),
        ("Projetos e atividades", cv["projetos"]),
    ]
    return [(titulo, itens) for titulo, itens in secoes if itens]


def secoes_complementares(cv: dict) -> list[tuple[str, list[str]]]:
    return [("Habilidades", cv["habilidades"]), ("Idiomas", cv["idiomas"]), ("Cursos", cv["cursos"])]


# ---------- PDF ----------

def _pdf_novo() -> FPDF:
    pdf = FPDF(format="A4")
    pdf.set_creation_date(datetime(2026, 10, 30, tzinfo=timezone.utc))  # bytes estáveis entre execuções
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()
    return pdf


def _pdf_cabecalho(pdf: FPDF, cv: dict, contato_na_linha: bool) -> None:
    pdf.set_text_color(*TEXTO)
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 9, cv["nome"], new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", size=10)
    pdf.cell(0, 6, cv["titulo"], new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    if contato_na_linha:
        pdf.cell(0, 6, " | ".join(cv["contato"]), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(3)


def _pdf_bloco(pdf: FPDF, x: float, largura: float, titulo: str, itens: list[str], marcador: str) -> None:
    pdf.set_x(x)
    pdf.set_font("Helvetica", "B", 10.5)
    pdf.set_text_color(*VERDE)
    pdf.cell(largura, 7, titulo.upper(), new_x=XPos.LEFT, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", size=9.5)
    pdf.set_text_color(*TEXTO)
    for item in itens:
        pdf.set_x(x)
        pdf.multi_cell(largura, 5, marcador + item, align="L", new_x=XPos.LEFT, new_y=YPos.NEXT)
    pdf.ln(2)


def gerar_pdf_uma_coluna(cv: dict, caminho: Path) -> None:
    pdf = _pdf_novo()
    _pdf_cabecalho(pdf, cv, contato_na_linha=True)
    for titulo, itens in secoes_principais(cv):
        _pdf_bloco(pdf, pdf.l_margin, pdf.epw, titulo, itens, "- " if len(itens) > 1 else "")
    for titulo, itens in secoes_complementares(cv):
        _pdf_bloco(pdf, pdf.l_margin, pdf.epw, titulo, [", ".join(itens)], "")
    pdf.output(str(caminho))


def gerar_pdf_duas_colunas(cv: dict, caminho: Path) -> None:
    pdf = _pdf_novo()
    _pdf_cabecalho(pdf, cv, contato_na_linha=False)
    topo = pdf.get_y()
    x_lateral, largura_lateral = 15, 55
    x_principal = x_lateral + largura_lateral + 8
    largura_principal = pdf.w - pdf.r_margin - x_principal

    pdf.set_fill_color(*VERDE_CLARO)
    pdf.rect(x_lateral - 3, topo - 2, largura_lateral + 6, pdf.h - topo - 13, style="F")
    pdf.set_y(topo)
    _pdf_bloco(pdf, x_lateral, largura_lateral, "Contato", cv["contato"], "")
    for titulo, itens in secoes_complementares(cv):
        _pdf_bloco(pdf, x_lateral, largura_lateral, titulo, itens, "")

    pdf.set_y(topo)
    for titulo, itens in secoes_principais(cv):
        _pdf_bloco(pdf, x_principal, largura_principal, titulo, itens, "- " if len(itens) > 1 else "")
    pdf.output(str(caminho))


# ---------- DOCX ----------

def _docx_secao(destino, titulo: str, itens: list[str], em_linha: bool) -> None:
    destino.add_heading(titulo, level=1)
    if em_linha:
        destino.add_paragraph(", ".join(itens))
    elif len(itens) == 1:
        destino.add_paragraph(itens[0])
    else:
        for item in itens:
            destino.add_paragraph(item, style="List Bullet")


def gerar_docx_simples(cv: dict, caminho: Path, nome_no_cabecalho: bool = False) -> None:
    documento = docx.Document()
    if nome_no_cabecalho:
        cabecalho = documento.sections[0].header.paragraphs[0]
        cabecalho.add_run(cv["nome"]).bold = True
        cabecalho.add_run(f"\n{cv['titulo']}\n{' | '.join(cv['contato'])}")
    else:
        documento.add_heading(cv["nome"], level=0)
        documento.add_paragraph(f"{cv['titulo']}\n{' | '.join(cv['contato'])}")
    for titulo, itens in secoes_principais(cv):
        _docx_secao(documento, titulo, itens, em_linha=False)
    for titulo, itens in secoes_complementares(cv):
        _docx_secao(documento, titulo, itens, em_linha=titulo == "Habilidades")
    documento.save(str(caminho))


def gerar_docx_tabela(cv: dict, caminho: Path) -> None:
    """Layout de modelo do Word: título da seção à esquerda e conteúdo à direita."""
    documento = docx.Document()
    documento.add_heading(cv["nome"], level=0)
    documento.add_paragraph(f"{cv['titulo']}\n{' | '.join(cv['contato'])}")
    secoes = secoes_principais(cv) + secoes_complementares(cv)
    tabela = documento.add_table(rows=len(secoes), cols=2)
    for linha, (titulo, itens) in zip(tabela.rows, secoes):
        celula_titulo, celula_conteudo = linha.cells
        celula_titulo.paragraphs[0].add_run(titulo).bold = True
        textos = [", ".join(itens)] if titulo == "Habilidades" else itens
        celula_conteudo.paragraphs[0].text = textos[0]
        for texto in textos[1:]:
            celula_conteudo.add_paragraph(texto)
    documento.save(str(caminho))


GERADORES = {
    ("pdf", "uma_coluna"): gerar_pdf_uma_coluna,
    ("pdf", "duas_colunas"): gerar_pdf_duas_colunas,
    ("docx", "simples"): gerar_docx_simples,
    ("docx", "cabecalho"): lambda cv, caminho: gerar_docx_simples(cv, caminho, nome_no_cabecalho=True),
    ("docx", "tabela"): gerar_docx_tabela,
}


def main() -> None:
    PASTA_SAIDA.mkdir(exist_ok=True)
    for cv in CURRICULOS:
        caminho = PASTA_SAIDA / f"{cv['arquivo']}.{cv['formato']}"
        GERADORES[(cv["formato"], cv["layout"])](cv, caminho)
        print(f"{cv['id']}  {cv['layout']:<13} {caminho.name}")


if __name__ == "__main__":
    main()
