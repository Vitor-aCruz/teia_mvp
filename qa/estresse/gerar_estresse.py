"""Gera os arquivos dos cenários de estresse listados em cenarios.csv.

Uso (dentro de backend/):
    uv run python ../qa/estresse/gerar_estresse.py

O cenário de arquivo acima de 5 MB não é salvo aqui (evita versionar um arquivo
grande): os testes da Fase 4 criam esse conteúdo em memória.
"""

import io
from datetime import datetime, timezone
from pathlib import Path

import docx
from fpdf import FPDF
from fpdf.enums import EncryptionMethod, XPos, YPos
from PIL import Image, ImageDraw, ImageFont

PASTA = Path(__file__).parent
DATA_FIXA = datetime(2026, 10, 30, tzinfo=timezone.utc)

TEXTO_CV = [
    "Marina Souza",
    "Estudante de Sistemas de Informação - 6º período - UNDB",
    "Habilidades: Python, SQL, Flask, Git e GitHub",
    "Projetos: sistema de biblioteca em Python com Flask e SQLite",
    "Idiomas: inglês intermediário",
]
# Bytes determinísticos (não aleatórios), para o arquivo ser idêntico a cada execução
LIXO = bytes(range(256)) * 16


def _pdf_novo() -> FPDF:
    pdf = FPDF(format="A4")
    pdf.set_creation_date(DATA_FIXA)
    pdf.add_page()
    return pdf


def pdf_escaneado() -> bytes:
    """Página só com imagem do texto, como um currículo digitalizado."""
    imagem = Image.new("RGB", (1240, 1754), "white")
    desenho = ImageDraw.Draw(imagem)
    fonte = ImageFont.load_default(size=34)
    for i, linha in enumerate(TEXTO_CV):
        desenho.text((100, 120 + i * 70), linha, fill="black", font=fonte)
    pdf = _pdf_novo()
    pdf.image(imagem, x=0, y=0, w=210)
    return bytes(pdf.output())


def pdf_protegido() -> bytes:
    """PDF com senha de abertura: não pode ser lido sem a senha."""
    pdf = _pdf_novo()
    pdf.set_encryption(
        owner_password="dono-teia",
        user_password="senha-do-aluno",
        encryption_method=EncryptionMethod.RC4,
    )
    pdf.set_font("Helvetica", size=12)
    for linha in TEXTO_CV:
        pdf.cell(0, 8, linha, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    return bytes(pdf.output())


def pdf_palavra_por_bloco() -> bytes:
    """Imita o PDF do Google Docs: cada palavra e cada espaço num bloco BT/ET próprio, com a
    origem em Tm e a posição em Td. Nesse formato a extração padrão do pypdf devolve uma
    palavra por linha. O fpdf2 não gera essa estrutura, por isso o PDF é montado à mão."""
    blocos = []
    for n, linha in enumerate(TEXTO_CV):
        x, y = 50.0, 780.0 - n * 20
        for i, palavra in enumerate(linha.split(" ")):
            for fragmento in ([" "] if i else []) + [palavra]:
                texto = fragmento.encode("cp1252")
                texto = texto.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
                blocos.append(b"BT /F1 12 Tf 1 0 0 1 0 0 Tm %.1f %.1f Td (%s) Tj ET" % (x, y, texto))
                x += 7.2 * len(fragmento)
    return _pdf_minimo(b"\n".join(blocos))


def _pdf_minimo(conteudo: bytes) -> bytes:
    """PDF de uma página com o content stream informado e a fonte Helvetica como /F1."""
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length %d >>\nstream\n" % len(conteudo) + conteudo + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    saida = bytearray(b"%PDF-1.4\n")
    posicoes = []
    for numero, objeto in enumerate(objetos, start=1):
        posicoes.append(len(saida))
        saida += b"%d 0 obj\n" % numero + objeto + b"\nendobj\n"
    inicio_xref = len(saida)
    saida += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1)
    saida += b"".join(b"%010d 00000 n \n" % posicao for posicao in posicoes)
    saida += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objetos) + 1,
        inicio_xref,
    )
    return bytes(saida)


def docx_vazio() -> bytes:
    """DOCX válido sem nenhum texto."""
    saida = io.BytesIO()
    docx.Document().save(saida)
    return saida.getvalue()


ARQUIVOS = {
    "pdf_corrompido.pdf": lambda: b"%PDF-1.7\n" + LIXO,
    "pdf_escaneado.pdf": pdf_escaneado,
    "pdf_protegido_senha.pdf": pdf_protegido,
    "pdf_palavra_por_bloco.pdf": pdf_palavra_por_bloco,
    "docx_corrompido.docx": lambda: b"PK\x03\x04" + LIXO,
    "docx_vazio.docx": docx_vazio,
    "imagem_renomeada.pdf": lambda: b"\x89PNG\r\n\x1a\n" + LIXO,
    "curriculo_word_antigo.doc": lambda: b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + LIXO,
    "curriculo_texto.txt": lambda: "\n".join(TEXTO_CV).encode("utf-8"),
    "vaga_curta.txt": lambda: "Estágio em TI. Requisitos: Python e SQL.".encode("utf-8"),
    "vaga_longa.txt": lambda: ("Requisito: conhecimento em desenvolvimento de software. " * 120).encode("utf-8"),
}


def main() -> None:
    for nome, gerar in ARQUIVOS.items():
        conteudo = gerar()
        (PASTA / nome).write_bytes(conteudo)
        print(f"{nome:28} {len(conteudo):>7} bytes")


if __name__ == "__main__":
    main()
