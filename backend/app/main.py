"""API do TEIA: diagnóstico curricular com IA (PRD, seção 6).

Para rodar (dentro de backend/):
    uv run --env-file .env uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, File, Form, Request, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.formparsers import MultiPartParser

from app import ai_service, config
from app.esquemas import (
    DetalheErro,
    EntradaAnalise,
    ErroApi,
    RespostaErro,
    RespostaSaude,
    ResultadoAnalise,
)
from app.extrator import extrair_curriculo, higienizar

logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(name)s - %(message)s")
log = logging.getLogger("teia.api")

# Por padrão o Starlette grava em arquivo temporário uploads acima de 1 MB. Elevar o
# limite mantém currículos válidos (até 5 MB) só em memória (PRD 2.1 e RNF04).
MultiPartParser.spool_max_size = config.LIMITE_ARQUIVO_BYTES + 1


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    # Em segundo plano: a API já atende enquanto o modelo do Ollama carrega
    precarga = asyncio.create_task(ai_service.precarregar_ollama())
    yield
    precarga.cancel()
    await ai_service.liberar_ollama()


app = FastAPI(
    title="TEIA — Diagnóstico Curricular",
    description="Compara um currículo (PDF/DOCX) com a descrição de uma vaga usando IA.",
    version="0.3.0",
    lifespan=ciclo_de_vida,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
    expose_headers=["X-Provedor-IA", "X-Modelo-IA", "X-Tempo-IA-Ms"],
)

_RESPOSTAS_ERRO = {
    413: {"model": RespostaErro, "description": "Currículo acima de 5 MB."},
    415: {"model": RespostaErro, "description": "Arquivo que não é PDF nem DOCX."},
    422: {
        "model": RespostaErro,
        "description": "Descrição fora do limite, campos ausentes ou currículo ilegível.",
    },
    502: {"model": RespostaErro, "description": "A IA respondeu, mas sem um diagnóstico válido."},
    503: {"model": RespostaErro, "description": "Nenhum provedor de IA disponível."},
}


@app.get("/api/health", response_model=RespostaSaude)
async def verificar_saude() -> RespostaSaude:
    return RespostaSaude(status="ok")


@app.post("/api/analisar", response_model=ResultadoAnalise, responses=_RESPOSTAS_ERRO)
async def analisar(
    descricao_vaga: Annotated[
        str, Form(description="Texto da vaga, de 100 a 6.000 caracteres.")
    ],
    curriculo: Annotated[UploadFile, File(description="Currículo em PDF ou DOCX, até 5 MB.")],
    resposta: Response,
) -> ResultadoAnalise:
    vaga = _validar_descricao(descricao_vaga)
    # Lê no máximo 1 byte além do limite: o suficiente para detectar arquivo grande demais
    conteudo = await curriculo.read(config.LIMITE_ARQUIVO_BYTES + 1)
    texto_curriculo = await run_in_threadpool(extrair_curriculo, curriculo.filename, conteudo)

    avisos = []
    if len(texto_curriculo) > config.MAX_CARACTERES_CURRICULO_IA:
        avisos.append(
            f"Seu currículo tem {_milhar(len(texto_curriculo))} caracteres e analisamos os "
            f"primeiros {_milhar(config.MAX_CARACTERES_CURRICULO_IA)}. A IA gratuita que usamos "
            "tem um limite de texto por análise; para um diagnóstico completo, envie uma "
            "versão mais enxuta do currículo."
        )
        log.info("Currículo cortado: %d caracteres", len(texto_curriculo))
        texto_curriculo = texto_curriculo[: config.MAX_CARACTERES_CURRICULO_IA]

    resultado_ia = await ai_service.gerar_diagnostico(vaga, texto_curriculo)
    resposta.headers["X-Provedor-IA"] = resultado_ia.provedor
    resposta.headers["X-Modelo-IA"] = resultado_ia.modelo
    resposta.headers["X-Tempo-IA-Ms"] = str(resultado_ia.tempo_ms)

    dados = resultado_ia.diagnostico.model_dump()
    # A IA devolve as etapas em ordem; a numeração do PRD (1, 2, 3...) é feita aqui
    dados["roadmap_capacitacao"] = [
        {**etapa, "etapa": numero}
        for numero, etapa in enumerate(dados["roadmap_capacitacao"], start=1)
    ]
    return ResultadoAnalise(**dados, avisos=avisos)


def _validar_descricao(descricao: str) -> str:
    try:
        entrada = EntradaAnalise(descricao_vaga=descricao)
    except ValidationError:
        tamanho = len(descricao.strip())
        if tamanho == 0:
            mensagem = "Preencha a descrição da vaga."
        elif tamanho < config.MIN_CARACTERES_VAGA:
            mensagem = (
                f"A descrição da vaga precisa ter pelo menos {config.MIN_CARACTERES_VAGA} "
                f"caracteres (atual: {tamanho})."
            )
        else:
            mensagem = (
                f"A descrição da vaga pode ter no máximo {_milhar(config.MAX_CARACTERES_VAGA)} "
                f"caracteres (atual: {_milhar(tamanho)})."
            )
        raise ErroApi(422, "DESCRICAO_INVALIDA", mensagem) from None
    return higienizar(entrada.descricao_vaga)


def _milhar(numero: int) -> str:
    return f"{numero:,}".replace(",", ".")


def _resposta_erro(status_http: int, codigo: str, mensagem: str) -> JSONResponse:
    corpo = RespostaErro(erro=DetalheErro(codigo=codigo, mensagem=mensagem))
    return JSONResponse(status_code=status_http, content=corpo.model_dump())


@app.exception_handler(ErroApi)
async def tratar_erro_api(_: Request, erro: ErroApi) -> JSONResponse:
    return _resposta_erro(erro.status_http, erro.codigo, erro.mensagem)


@app.exception_handler(RequestValidationError)
async def tratar_requisicao_invalida(_: Request, erro: RequestValidationError) -> JSONResponse:
    # O FastAPI trata campo de formulário vazio como ausente, antes de _validar_descricao
    campos = {item["loc"][-1] for item in erro.errors() if item.get("loc")}
    if "descricao_vaga" in campos:
        return _resposta_erro(422, "DESCRICAO_INVALIDA", "Preencha a descrição da vaga.")
    return _resposta_erro(
        422, "REQUISICAO_INVALIDA", "Envie o arquivo do currículo (campo curriculo)."
    )


_ERROS_HTTP = {
    404: ("ROTA_NAO_ENCONTRADA", "Rota não encontrada."),
    405: ("METODO_NAO_PERMITIDO", "Método HTTP não permitido nesta rota."),
}


@app.exception_handler(StarletteHTTPException)
async def tratar_erro_http(_: Request, erro: StarletteHTTPException) -> JSONResponse:
    codigo, mensagem = _ERROS_HTTP.get(erro.status_code, ("ERRO_HTTP", str(erro.detail)))
    return _resposta_erro(erro.status_code, codigo, mensagem)


@app.exception_handler(Exception)
async def tratar_erro_inesperado(_: Request, __: Exception) -> JSONResponse:
    return _resposta_erro(
        500, "ERRO_INTERNO", "Ocorreu um erro inesperado. Tente novamente em instantes."
    )
