"""Escape de texto livre para markdown gerado pelo kit."""

from __future__ import annotations


def celula(valor: object) -> str:
    """Texto seguro para uma célula de tabela: sem quebrar colunas nem linhas."""
    texto = str(valor).replace("\\", "\\\\").replace("|", "\\|")
    return "<br>".join(parte.strip() for parte in texto.splitlines()) if texto else texto


def linha(valor: object) -> str:
    """Texto em uma linha só (títulos e itens de lista)."""
    return " ".join(str(valor).split())
