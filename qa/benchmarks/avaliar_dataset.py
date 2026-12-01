"""Roda pares (currículo × vaga) do dataset num provedor de IA e compara com o gabarito.

Uso (dentro de backend/):
    uv run --env-file .env python ../qa/benchmarks/avaliar_dataset.py --provedor groq --pares calibracao --rotulo base

Gera em qa/benchmarks/resultados/ um CSV por par e um JSONL com os diagnósticos completos.
No Groq gratuito (8 mil tokens/min) as chamadas são espaçadas automaticamente.
"""

import argparse
import asyncio
import csv
import json
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from statistics import mean

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "backend"))

from app import ai_service  # noqa: E402
from app.esquemas import ErroApi  # noqa: E402
from app.extrator import extrair_curriculo  # noqa: E402

DATASET = RAIZ / "qa" / "dataset"
RESULTADOS = Path(__file__).parent / "resultados"
NIVEIS = ["nula", "baixa", "media", "alta"]

# Pares usados nas iterações do prompt: todos os de nível alta e média e alguns de baixa e
# nula. A matriz completa (50 pares) fica para a medição final, para poupar a cota diária.
PARES_CALIBRACAO = {
    ("C01", "V1"), ("C02", "V2"), ("C03", "V3"), ("C04", "V4"), ("C05", "V5"),
    ("C01", "V3"), ("C01", "V5"), ("C02", "V5"), ("C03", "V1"),
    ("C06", "V1"), ("C06", "V2"), ("C07", "V3"), ("C08", "V4"),
    ("C02", "V1"), ("C05", "V3"), ("C04", "V2"), ("C09", "V1"),
}


def nivel_do_score(score: int) -> str:
    return "alta" if score >= 75 else "media" if score >= 50 else "baixa" if score >= 25 else "nula"


def texto_vaga(vaga: dict) -> str:
    """Mesmo formato em que o app junta os campos do formulário."""
    return (
        f"Título: {vaga['titulo']}\nEmpresa: {vaga['empresa']}\n\n"
        f"Objetivo da vaga:\n{vaga['objetivo']}\n\n"
        f"Requisitos:\n{vaga['requisitos']}\n\n"
        f"Diferenciais:\n{vaga['diferenciais']}"
    )


def carregar_dataset() -> tuple[dict, dict, list[dict]]:
    vagas = {}
    for arquivo in sorted((DATASET / "vagas").glob("*.json")):
        vaga = json.loads(arquivo.read_text(encoding="utf-8"))
        vagas[vaga["id"]] = texto_vaga(vaga)
    curriculos = {
        arquivo.name[:3]: extrair_curriculo(arquivo.name, arquivo.read_bytes())
        for arquivo in sorted((DATASET / "curriculos").iterdir())
    }
    with open(DATASET / "gabarito.csv", encoding="utf-8") as f:
        gabarito = list(csv.DictReader(f))
    return vagas, curriculos, gabarito


async def avaliar_par(vaga: str, curriculo: str, provedores) -> tuple:
    """Devolve (resposta, código de erro); espera e repete quando a cota do minuto acaba."""
    for tentativa in range(3):
        try:
            return await ai_service.gerar_diagnostico(vaga, curriculo, provedores), None
        except ErroApi as erro:
            if erro.status_http == 503 and tentativa < 2:
                print("   provedor indisponível ou sem cota; aguardando 60 s...")
                await asyncio.sleep(60)
                continue
            return None, erro.codigo


async def main() -> None:
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("--provedor", choices=["groq", "ollama"], default="groq")
    argumentos.add_argument("--pares", choices=["calibracao", "todos"], default="calibracao")
    argumentos.add_argument("--rotulo", default="execucao", help="Nome curto da rodada")
    argumentos.add_argument("--tpm", type=int, default=None, help="Tokens por minuto (Groq: 8000)")
    args = argumentos.parse_args()

    provedores = [p for p in ai_service.PROVEDORES if p.nome == args.provedor]
    if not provedores:
        sys.exit(f"Provedor {args.provedor} não configurado (confira o .env).")
    tpm = args.tpm if args.tpm is not None else (8000 if args.provedor == "groq" else 0)

    vagas, curriculos, gabarito = carregar_dataset()
    if args.pares == "calibracao":
        gabarito = [p for p in gabarito if (p["curriculo"], p["vaga"]) in PARES_CALIBRACAO]

    RESULTADOS.mkdir(exist_ok=True)
    base = f"{datetime.now():%Y%m%d-%H%M}_{args.provedor}_{args.rotulo}"
    linhas = []
    with open(RESULTADOS / f"{base}.jsonl", "w", encoding="utf-8") as jsonl:
        for n, par in enumerate(gabarito, start=1):
            inicio = time.perf_counter()
            resposta, erro = await avaliar_par(vagas[par["vaga"]], curriculos[par["curriculo"]], provedores)
            linha = {
                "curriculo": par["curriculo"],
                "vaga": par["vaga"],
                "nivel_esperado": par["nivel_esperado"],
                "score": resposta.diagnostico.score_compatibilidade if resposta else "",
                "nivel_obtido": nivel_do_score(resposta.diagnostico.score_compatibilidade) if resposta else "",
                "tempo_ms": resposta.tempo_ms if resposta else "",
                "tokens_entrada": resposta.tokens_entrada if resposta else "",
                "tokens_saida": resposta.tokens_saida if resposta else "",
                "erro": erro or "",
            }
            linhas.append(linha)
            jsonl.write(json.dumps({**linha, "diagnostico": resposta.diagnostico.model_dump() if resposta else None}, ensure_ascii=False) + "\n")
            marca = "ok " if linha["nivel_obtido"] == linha["nivel_esperado"] else "-- "
            print(f"{n:2}/{len(gabarito)} {marca}{par['curriculo']}×{par['vaga']} esperado {par['nivel_esperado']:5} "
                  f"score {linha['score']!s:>3} ({linha['nivel_obtido'] or erro}) {linha['tempo_ms']} ms")

            if resposta and tpm and resposta.tokens_entrada:
                # Mantém o consumo em ~85% da cota por minuto
                tokens = resposta.tokens_entrada + (resposta.tokens_saida or 0)
                espera = tokens / (tpm * 0.85) * 60 - (time.perf_counter() - inicio)
                await asyncio.sleep(max(espera, 0))

    with open(RESULTADOS / f"{base}.csv", "w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=list(linhas[0]))
        escritor.writeheader()
        escritor.writerows(linhas)
    resumir(linhas)
    print(f"\nResultados salvos em qa/benchmarks/resultados/{base}.csv e .jsonl")


def resumir(linhas: list[dict]) -> None:
    validas = [l for l in linhas if l["nivel_obtido"]]
    if not validas:
        print("\nNenhuma resposta válida.")
        return
    exatas = sum(l["nivel_obtido"] == l["nivel_esperado"] for l in validas)
    vizinhas = sum(abs(NIVEIS.index(l["nivel_obtido"]) - NIVEIS.index(l["nivel_esperado"])) <= 1 for l in validas)
    print(f"\nRespostas válidas: {len(validas)}/{len(linhas)}")
    print(f"Nível exato: {exatas}/{len(validas)} ({exatas / len(validas):.0%}) | "
          f"até 1 nível de distância: {vizinhas}/{len(validas)} ({vizinhas / len(validas):.0%})")
    print(f"Tempo médio: {mean(l['tempo_ms'] for l in validas):.0f} ms | máximo: {max(l['tempo_ms'] for l in validas)} ms")
    print("\nScore médio por nível esperado:")
    for nivel in reversed(NIVEIS):
        scores = [l["score"] for l in validas if l["nivel_esperado"] == nivel]
        if scores:
            print(f"  {nivel:5}: {mean(scores):5.1f}  (min {min(scores)}, max {max(scores)}, n={len(scores)})")
    print("\nMatriz (linhas = esperado, colunas = obtido):")
    contagem = Counter((l["nivel_esperado"], l["nivel_obtido"]) for l in validas)
    print("        " + "".join(f"{n:>7}" for n in reversed(NIVEIS)))
    for esperado in reversed(NIVEIS):
        print(f"  {esperado:5} " + "".join(f"{contagem[(esperado, o)]:>7}" for o in reversed(NIVEIS)))


if __name__ == "__main__":
    asyncio.run(main())
