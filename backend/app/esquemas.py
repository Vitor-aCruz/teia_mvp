"""Modelos Pydantic de entrada e saída da API e o erro de negócio padronizado."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app import config


class EntradaAnalise(BaseModel):
    descricao_vaga: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=config.MIN_CARACTERES_VAGA,
            max_length=config.MAX_CARACTERES_VAGA,
        ),
    ]


class _ModeloEstrito(BaseModel):
    # Gera "additionalProperties: false" no JSON Schema, exigido pelo modo estrito do Groq
    model_config = ConfigDict(extra="forbid")


class LacunaIdentificada(_ModeloEstrito):
    competencia: str = Field(min_length=1)
    impacto: Literal["ALTO", "MEDIO", "BAIXO"]
    justificativa: str = Field(min_length=1)


class EtapaRoadmapIA(_ModeloEstrito):
    """Etapa como a IA gera: sem número, a ordem da lista define a sequência. (O modelo
    às vezes escrevia o número como texto, e o Groq recusava a resposta inteira.)"""

    titulo: str = Field(min_length=1)
    foco_competencia: str = Field(min_length=1)
    acao_pratica: str = Field(min_length=1)
    tempo_estimado_semanas: int = Field(ge=1, le=52)


class EtapaRoadmap(EtapaRoadmapIA):
    etapa: int = Field(ge=1)


class DiagnosticoIA(_ModeloEstrito):
    """Saída exigida da IA; também é o schema enviado aos provedores."""

    score_compatibilidade: int = Field(ge=0, le=100)
    resumo_diagnostico: str = Field(min_length=1)
    pontos_fortes: list[str]
    lacunas_identificadas: list[LacunaIdentificada]
    roadmap_capacitacao: list[EtapaRoadmapIA] = Field(min_length=1)


class ResultadoAnalise(DiagnosticoIA):
    """Resposta da API ao app: o schema do PRD 6.2, com as etapas numeradas, mais avisos."""

    roadmap_capacitacao: list[EtapaRoadmap] = Field(min_length=1)
    avisos: list[str] = Field(
        default_factory=list,
        description="Mensagens para exibir ao aluno, como o corte de um currículo muito longo.",
    )


class RespostaSaude(BaseModel):
    status: str


class DetalheErro(BaseModel):
    codigo: str = Field(description="Identificador estável do erro, para o app tratar.")
    mensagem: str = Field(description="Texto em português pronto para exibir ao aluno.")


class RespostaErro(BaseModel):
    erro: DetalheErro


class ErroApi(Exception):
    """Erro de negócio que a API devolve como RespostaErro com o status HTTP indicado."""

    def __init__(self, status_http: int, codigo: str, mensagem: str):
        super().__init__(mensagem)
        self.status_http = status_http
        self.codigo = codigo
        self.mensagem = mensagem
