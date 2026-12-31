"""Análise de risco: Impacto (1-5) x Probabilidade (1-5) = Risco (1-25).

Faixas e esforço seguem docs/04-analise-de-risco.md.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import List

COLUNAS = ("funcionalidade", "impacto", "probabilidade")

ESFORCO = {
    "Alto": "Teste planejado completo + exploratório + regressão automatizada",
    "Médio": "Teste planejado dos cenários principais + exploratório leve",
    "Baixo": "Smoke test e verificação de regressão básica",
}


@dataclass(frozen=True)
class ItemDeRisco:
    funcionalidade: str
    impacto: int
    probabilidade: int

    @property
    def risco(self) -> int:
        return self.impacto * self.probabilidade

    @property
    def nivel(self) -> str:
        return nivel_para(self.risco)

    @property
    def esforco(self) -> str:
        return ESFORCO[self.nivel]


def nivel_para(score: int) -> str:
    if score >= 15:
        return "Alto"
    if score >= 8:
        return "Médio"
    return "Baixo"


def _inteiro_1_a_5(valor: str, campo: str, linha: int) -> int:
    try:
        numero = int(str(valor).strip())
    except ValueError:
        raise ValueError(f"linha {linha}: '{campo}' precisa ser inteiro de 1 a 5, recebi {valor!r}") from None
    if not 1 <= numero <= 5:
        raise ValueError(f"linha {linha}: '{campo}' precisa estar entre 1 e 5, recebi {numero}")
    return numero


def ler_csv(caminho: Path) -> List[ItemDeRisco]:
    """Lê CSV com colunas funcionalidade, impacto, probabilidade."""
    with open(caminho, newline="", encoding="utf-8-sig") as arquivo:
        leitor = csv.DictReader(arquivo)
        faltando = set(COLUNAS) - set(leitor.fieldnames or [])
        if faltando:
            raise ValueError(f"colunas ausentes no CSV: {', '.join(sorted(faltando))}")
        itens: List[ItemDeRisco] = []
        for linha, registro in enumerate(leitor, start=2):
            nome = (registro["funcionalidade"] or "").strip()
            if not nome:
                raise ValueError(f"linha {linha}: 'funcionalidade' não pode ser vazia")
            itens.append(
                ItemDeRisco(
                    funcionalidade=nome,
                    impacto=_inteiro_1_a_5(registro["impacto"], "impacto", linha),
                    probabilidade=_inteiro_1_a_5(registro["probabilidade"], "probabilidade", linha),
                )
            )
    if not itens:
        raise ValueError("o CSV não tem nenhuma funcionalidade")
    return ordenar(itens)


def ordenar(itens: List[ItemDeRisco]) -> List[ItemDeRisco]:
    return sorted(itens, key=lambda i: (-i.risco, i.funcionalidade.lower()))


def para_markdown(itens: List[ItemDeRisco]) -> str:
    linhas = [
        "| Funcionalidade / fluxo | Impacto | Probabilidade | Risco | Nível | Esforço de teste |",
        "|---|---|---|---|---|---|",
    ]
    for i in ordenar(itens):
        linhas.append(
            f"| {i.funcionalidade} | {i.impacto} | {i.probabilidade} | {i.risco} | {i.nivel} | {i.esforco} |"
        )
    return "\n".join(linhas) + "\n"
