"""Motor de IA: Groq como provedor principal e Ollama local como fallback (PRD 3.1).

Os dois recebem o schema do diagnóstico em modo estrito. Resposta fora do schema ou com
conteúdo inválido ganha 1 retentativa no mesmo provedor (RF07); se ainda falhar, ou se o
provedor estiver fora do ar, lento ou sem cota, a análise passa para o próximo provedor.
Tudo respeita um prazo total que termina antes do timeout do app.
"""

import logging
import time
from dataclasses import dataclass, field

import httpx
from openai import APIError, AsyncOpenAI, BadRequestError
from pydantic import ValidationError

from app import config
from app.esquemas import DiagnosticoIA, ErroApi
from app.prompts import SISTEMA, mensagem_usuario

log = logging.getLogger("teia.ia")


@dataclass(frozen=True)
class Provedor:
    nome: str
    modelo: str
    cliente: AsyncOpenAI
    tempo_limite_s: float
    parametros_extras: dict = field(default_factory=dict)


@dataclass(frozen=True)
class RespostaIA:
    diagnostico: DiagnosticoIA
    provedor: str
    modelo: str
    tempo_ms: int
    tokens_entrada: int | None = None
    tokens_saida: int | None = None


def _montar_provedores() -> list[Provedor]:
    provedores = []
    if config.CHAVE_API_GROQ:
        provedores.append(
            Provedor(
                nome="groq",
                modelo=config.MODELO_GROQ,
                # max_retries=0: as retentativas são controladas aqui, não pelo SDK
                cliente=AsyncOpenAI(
                    base_url=config.URL_GROQ, api_key=config.CHAVE_API_GROQ, max_retries=0
                ),
                tempo_limite_s=config.TEMPO_LIMITE_GROQ_S,
                parametros_extras={"reasoning_effort": config.ESFORCO_RACIOCINIO_GROQ},
            )
        )
    else:
        log.warning("CHAVE_API_GROQ não configurada: as análises usarão só o Ollama.")
    provedores.append(
        Provedor(
            nome="ollama",
            modelo=config.MODELO_OLLAMA,
            cliente=AsyncOpenAI(base_url=config.URL_OLLAMA, api_key="ollama", max_retries=0),
            tempo_limite_s=config.TEMPO_LIMITE_TOTAL_IA_S,
        )
    )
    return provedores


PROVEDORES = _montar_provedores()


# Restrições que o modo estrito do Groq não aceita: com elas o pedido cai no modo de
# "melhor esforço" e o JSON pode sair fora do schema. Continuam validadas pelo Pydantic.
_RESTRICOES_SEM_SUPORTE = {
    "title", "default", "minLength", "maxLength", "minimum", "maximum", "minItems", "maxItems",
}


def _schema_estrito() -> dict:
    """JSON Schema do DiagnosticoIA sem $ref e sem as restrições não suportadas."""
    schema = DiagnosticoIA.model_json_schema()
    definicoes = schema.pop("$defs", {})

    def expandir(no):
        if isinstance(no, list):
            return [expandir(item) for item in no]
        if not isinstance(no, dict):
            return no
        if "$ref" in no:
            return expandir(definicoes[no["$ref"].rsplit("/", 1)[-1]])
        resultado = {}
        for chave, valor in no.items():
            if chave == "properties":  # nomes de campos, não palavras-chave do schema
                resultado[chave] = {campo: expandir(sub) for campo, sub in valor.items()}
            elif chave not in _RESTRICOES_SEM_SUPORTE:
                resultado[chave] = expandir(valor)
        return resultado

    return expandir(schema)


FORMATO_RESPOSTA = {
    "type": "json_schema",
    "json_schema": {"name": "diagnostico_curricular", "strict": True, "schema": _schema_estrito()},
}


async def gerar_diagnostico(
    vaga: str, curriculo: str, provedores: list[Provedor] | None = None
) -> RespostaIA:
    """Gera o diagnóstico do currículo frente à vaga, tentando cada provedor em ordem.

    `provedores` permite aos benchmarks medir um provedor isolado; a API usa todos.
    """
    mensagens = [
        {"role": "system", "content": SISTEMA},
        {"role": "user", "content": mensagem_usuario(vaga, curriculo)},
    ]
    inicio = time.perf_counter()
    prazo = inicio + config.TEMPO_LIMITE_TOTAL_IA_S
    algum_provedor_respondeu = False

    for provedor in provedores or PROVEDORES:
        for tentativa in (1, 2):
            restante = prazo - time.perf_counter()
            if restante < 1:
                break
            try:
                resposta = await provedor.cliente.chat.completions.create(
                    model=provedor.modelo,
                    messages=mensagens,
                    temperature=config.TEMPERATURA_IA,
                    response_format=FORMATO_RESPOSTA,
                    timeout=min(provedor.tempo_limite_s, restante),
                    **provedor.parametros_extras,
                )
            except BadRequestError as erro:
                # O Groq recusa com 400 o JSON gerado fora do schema: é resposta inválida
                # (vale a retentativa), não indisponibilidade
                if erro.code != "json_validate_failed":
                    log.warning("IA %s recusou o pedido: %s", provedor.nome, erro)
                    break
                algum_provedor_respondeu = True
                log.warning("IA %s: JSON fora do schema na tentativa %d", provedor.nome, tentativa)
                continue
            except APIError as erro:  # conexão, tempo esgotado, cota ou erro do provedor
                log.warning("IA %s indisponível (%s): %s", provedor.nome, type(erro).__name__, erro)
                break
            algum_provedor_respondeu = True
            try:
                diagnostico = DiagnosticoIA.model_validate_json(
                    _normalizar_tipografia(resposta.choices[0].message.content or "")
                )
            except ValidationError as erro:
                # Só o campo e o tipo do erro: o log não guarda conteúdo do currículo
                detalhes = "; ".join(
                    f"{'.'.join(map(str, item['loc']))}: {item['type']}" for item in erro.errors()[:3]
                )
                log.warning(
                    "IA %s: resposta inválida na tentativa %d (%s)", provedor.nome, tentativa, detalhes
                )
                continue
            uso = resposta.usage
            return RespostaIA(
                diagnostico=diagnostico,
                provedor=provedor.nome,
                modelo=provedor.modelo,
                tempo_ms=round((time.perf_counter() - inicio) * 1000),
                tokens_entrada=uso.prompt_tokens if uso else None,
                tokens_saida=uso.completion_tokens if uso else None,
            )

    if algum_provedor_respondeu:
        raise ErroApi(
            502,
            "RESPOSTA_IA_INVALIDA",
            "Não conseguimos gerar um diagnóstico válido agora. Tente novamente em instantes.",
        )
    raise ErroApi(
        503,
        "IA_INDISPONIVEL",
        "O serviço de análise está indisponível no momento. Tente novamente em alguns minutos.",
    )


# Espaços finos e hífens inseparáveis que o gpt-oss usa e que não existem nos teclados
_TIPOGRAFIA = str.maketrans({" ": " ", " ": " ", " ": " ", "‑": "-"})


def _normalizar_tipografia(texto: str) -> str:
    return texto.translate(_TIPOGRAFIA)


def _url_nativa_ollama() -> str:
    return config.URL_OLLAMA.rstrip("/").removesuffix("/v1")


async def precarregar_ollama() -> None:
    """Carrega o modelo do Ollama e o mantém na memória enquanto a API roda, para o
    fallback não pagar a carga a frio (~150 s na primeira chamada)."""
    try:
        async with httpx.AsyncClient(timeout=300) as cliente:
            await cliente.post(
                f"{_url_nativa_ollama()}/api/generate",
                json={"model": config.MODELO_OLLAMA, "keep_alive": -1},
            )
        log.info("Modelo %s do Ollama carregado na memória.", config.MODELO_OLLAMA)
    except httpx.HTTPError as erro:
        log.warning("Ollama não pré-carregado (%s): o fallback pode demorar mais.", erro)


async def liberar_ollama() -> None:
    """Descarrega o modelo do Ollama ao encerrar a API, devolvendo a memória."""
    try:
        async with httpx.AsyncClient(timeout=10) as cliente:
            await cliente.post(
                f"{_url_nativa_ollama()}/api/generate",
                json={"model": config.MODELO_OLLAMA, "keep_alive": 0},
            )
    except httpx.HTTPError:
        pass  # Ollama já encerrado: não há memória a liberar
