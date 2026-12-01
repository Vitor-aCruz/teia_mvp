# Dataset de testes — TEIA

Base para calibrar o prompt (Fase 3) e medir os provedores de IA (Fase 6).

## Conteúdo

| Pasta / arquivo | O que é |
| :--- | :--- |
| `vagas/` | 5 vagas públicas reais de estágio em TI (Backend, Front-end, Dados/BI, Infraestrutura, QA), reestruturadas a partir da fonte. Os campos `titulo`, `empresa`, `objetivo`, `requisitos` e `diferenciais` espelham o formulário do app; `metadados` (fonte, data de acesso, situação) não é enviado à IA. |
| `curriculos/` | 10 currículos **fictícios** (5 PDF e 5 DOCX) com layouts variados: 1 coluna, 2 colunas, tabela e nome no cabeçalho. |
| `gerar_curriculos.py` | Gera os currículos a partir dos perfis definidos no próprio script. |
| `gabarito.csv` | Nível esperado de compatibilidade para os 50 pares (10 currículos × 5 vagas). |

Todas as pessoas, contatos e experiências dos currículos são inventados.

## Níveis do gabarito

As faixas de score são as mesmas da tela de resultado do app.

| Nível | Score | Critério |
| :--- | :--- | :--- |
| `alta` | 75–100 | Atende os requisitos obrigatórios e boa parte dos diferenciais; perfil construído para a vaga. |
| `media` | 50–74 | Atende parte relevante dos requisitos obrigatórios, mas falta o núcleo técnico ou a experiência prática na área. |
| `baixa` | 25–49 | Curso compatível e fundamentos gerais de TI, com pouca ou nenhuma competência do núcleo técnico da vaga. |
| `nula` | 0–24 | Nenhuma competência do núcleo técnico da vaga e formação fora da área exigida. |

Distribuição: 5 `alta`, 8 `media`, 23 `baixa`, 14 `nula`.

O critério de `nula` é pela formação: estudantes de cursos de TI ficam no mínimo em `baixa`,
mesmo sem o núcleo técnico da vaga (decisão de 30/10/2026, que corrigiu C04×V2).

## Regenerar os arquivos

Dentro de `backend/` (as bibliotecas são dependências de desenvolvimento do backend):

```
uv run python ../qa/dataset/gerar_curriculos.py
uv run python ../qa/estresse/gerar_estresse.py
```
