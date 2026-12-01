"""Validação, extração e higienização do texto de currículos PDF/DOCX, só em memória."""

import io
import re
import unicodedata
from collections.abc import Iterator
from pathlib import Path

import docx
from pypdf import PdfReader

from app import config
from app.esquemas import ErroApi

_NS_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_W_P, _W_T, _W_TAB, _W_BR, _W_CR = (_NS_W + tag for tag in ("p", "t", "tab", "br", "cr"))
_MC_FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"
_TIPO_CABECALHO = "application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"

# Acima desta fração de linhas com uma palavra só, o PDF é reextraído no modo layout
_LIMITE_FRAGMENTACAO = 0.6

# Ligaduras tipográficas que alguns PDFs devolvem como um único caractere
_LIGADURAS = str.maketrans({"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl"})


def extrair_curriculo(nome_arquivo: str | None, conteudo: bytes) -> str:
    """Valida o arquivo e devolve o texto higienizado do currículo.

    Lança ErroApi com 413 (tamanho), 415 (formato) ou 422 (arquivo corrompido ou sem
    texto legível, como um PDF escaneado).
    """
    if len(conteudo) > config.LIMITE_ARQUIVO_BYTES:
        raise ErroApi(413, "ARQUIVO_MUITO_GRANDE", "O currículo deve ter no máximo 5 MB.")

    extensao = Path(nome_arquivo or "").suffix.lower()
    _validar_formato(extensao, conteudo)

    try:
        bruto = _extrair_pdf(conteudo) if extensao == ".pdf" else _extrair_docx(conteudo)
    except Exception as erro:
        raise ErroApi(
            422,
            "ARQUIVO_CORROMPIDO",
            "Não foi possível abrir o currículo. Verifique se o arquivo não está "
            "corrompido ou protegido por senha e tente novamente.",
        ) from erro

    texto = higienizar(bruto)
    if len(texto) < config.MIN_CARACTERES_CURRICULO:
        raise ErroApi(
            422,
            "CURRICULO_ILEGIVEL",
            "Não conseguimos ler o texto do seu currículo. Envie um PDF com texto "
            "selecionável (não escaneado) ou um arquivo DOCX.",
        )
    return texto


def higienizar(texto: str) -> str:
    """Remove caracteres de controle e invisíveis e normaliza espaços e quebras de linha."""
    texto = unicodedata.normalize("NFC", texto).translate(_LIGADURAS)
    linhas = []
    for linha in texto.splitlines():
        linha = re.sub(r"\s+", " ", linha)  # tabs, espaço não separável, espaços repetidos
        # Categoria "C": controle, formatação invisível e uso privado (ícones de fontes)
        linha = "".join(c for c in linha if unicodedata.category(c)[0] != "C")
        linhas.append(linha.strip())
    return re.sub(r"\n{3,}", "\n\n", "\n".join(linhas)).strip()


def _validar_formato(extensao: str, conteudo: bytes) -> None:
    """Confere extensão e assinatura do arquivo; o tipo MIME do celular não é confiável."""
    if extensao not in (".pdf", ".docx"):
        raise ErroApi(415, "FORMATO_NAO_SUPORTADO", "Envie o currículo em PDF ou DOCX.")

    if extensao == ".pdf":
        assinatura_valida = b"%PDF" in conteudo[:1024]
    else:
        assinatura_valida = conteudo.startswith(b"PK\x03\x04")  # DOCX é um pacote ZIP
    if not assinatura_valida:
        raise ErroApi(
            415,
            "FORMATO_NAO_SUPORTADO",
            "O conteúdo do arquivo não corresponde a um PDF ou DOCX. Exporte o "
            "currículo novamente e tente outra vez.",
        )


def _extrair_pdf(conteudo: bytes) -> str:
    leitor = PdfReader(io.BytesIO(conteudo))
    if leitor.is_encrypted:
        leitor.decrypt("")  # PDFs protegidos só contra edição abrem com senha vazia
    texto = "\n".join(pagina.extract_text() or "" for pagina in leitor.pages)
    # Alguns geradores (ex.: Google Docs) gravam cada palavra num bloco de texto próprio e a
    # extração padrão devolve uma palavra por linha. O modo layout reconstrói as linhas pela
    # posição, mas mistura currículos de 2 colunas; por isso só entra nesse caso.
    if _fragmentacao(texto) > _LIMITE_FRAGMENTACAO:
        texto = "\n".join(
            pagina.extract_text(extraction_mode="layout") or "" for pagina in leitor.pages
        )
    return texto


def _fragmentacao(texto: str) -> float:
    """Fração das linhas com texto que têm no máximo uma palavra."""
    linhas = [linha for linha in texto.splitlines() if linha.strip()]
    if not linhas:
        return 0.0
    return sum(len(linha.split()) <= 1 for linha in linhas) / len(linhas)


def _extrair_docx(conteudo: bytes) -> str:
    """Lê cabeçalhos e corpo direto do XML, cobrindo tabelas e caixas de texto."""
    documento = docx.Document(io.BytesIO(conteudo))
    cabecalhos = [
        parte.element
        for parte in documento.part.package.iter_parts()
        if parte.content_type == _TIPO_CABECALHO
    ]
    paragrafos = []
    for raiz in [*cabecalhos, documento.element.body]:
        paragrafos.extend(_paragrafos_xml(raiz))
    return "\n".join(paragrafos)


def _paragrafos_xml(raiz) -> Iterator[str]:
    """Texto de cada parágrafo (w:p) na ordem do documento."""
    for paragrafo in raiz.iter(_W_P):
        # Caixas de texto aparecem duas vezes no XML; a cópia em mc:Fallback é ignorada
        if any(ancestral.tag == _MC_FALLBACK for ancestral in paragrafo.iterancestors()):
            continue
        partes = []
        for elemento in paragrafo.iter(_W_T, _W_TAB, _W_BR, _W_CR):
            # Texto de parágrafos aninhados (caixas de texto) é lido na vez deles
            if next(elemento.iterancestors(_W_P)) is not paragrafo:
                continue
            if elemento.tag == _W_T:
                partes.append(elemento.text or "")
            else:
                partes.append("\t" if elemento.tag == _W_TAB else "\n")
        yield "".join(partes)
