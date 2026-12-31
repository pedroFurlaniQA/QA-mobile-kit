"""Validação e renderização de bug report (padrão de docs/03-reporte-de-bugs.md)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from qa_kit import md

SEVERIDADES = ("Crítica", "Alta", "Média", "Baixa")
REPRODUTIBILIDADE = ("Sempre", "Às vezes", "Uma vez")

CAMPOS_TEXTO = ("titulo", "ambiente", "versao", "resultado_obtido", "resultado_esperado")
CAMPOS_OPCIONAIS = (
    "id",
    "reprodutibilidade",
    "area",
    "pre_condicoes",
    "impacto",
    "evidencias",
    "observacoes",
    "apoio_ia",
)
CAMPOS_CONHECIDOS = (*CAMPOS_TEXTO, "severidade", "passos", *CAMPOS_OPCIONAIS)


def carregar(caminho: Path) -> dict[str, Any]:
    with caminho.open(encoding="utf-8") as arquivo:
        try:
            dados = json.load(arquivo)
        except json.JSONDecodeError as erro:
            raise ValueError(f"JSON inválido: {erro}") from None
    if not isinstance(dados, dict):
        raise ValueError("o JSON do bug precisa ser um objeto")
    return dados


def validar(dados: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Retorna (erros, avisos). Erros bloqueiam o reporte; avisos são recomendações."""
    erros: list[str] = []
    avisos: list[str] = []

    for campo in CAMPOS_TEXTO:
        valor = dados.get(campo)
        if not isinstance(valor, str) or not valor.strip():
            erros.append(f"'{campo}' é obrigatório (texto não vazio)")

    severidade = dados.get("severidade")
    if severidade not in SEVERIDADES:
        erros.append(f"'severidade' deve ser um de: {', '.join(SEVERIDADES)}")

    reprodutibilidade = dados.get("reprodutibilidade")
    if reprodutibilidade is not None and reprodutibilidade not in REPRODUTIBILIDADE:
        erros.append(f"'reprodutibilidade' deve ser um de: {', '.join(REPRODUTIBILIDADE)}")

    passos = dados.get("passos")
    if not isinstance(passos, list) or not passos:
        erros.append("'passos' é obrigatório (lista com pelo menos um passo)")
    elif any(not isinstance(p, str) or not p.strip() for p in passos):
        erros.append("cada item de 'passos' precisa ser texto não vazio")

    desconhecidos = sorted(set(dados) - set(CAMPOS_CONHECIDOS))
    if desconhecidos:
        erros.append(f"campos desconhecidos: {', '.join(desconhecidos)} (erro de digitação?)")

    evidencias = dados.get("evidencias", [])
    if not isinstance(evidencias, list) or any(not isinstance(e, str) or not e.strip() for e in evidencias):
        erros.append("'evidencias' precisa ser uma lista de textos")
        evidencias = []
    pre_condicoes = dados.get("pre_condicoes", [])
    if not isinstance(pre_condicoes, list) or any(not isinstance(p, str) for p in pre_condicoes):
        erros.append("'pre_condicoes' precisa ser uma lista de textos")
    for campo in ("id", "area", "impacto", "observacoes"):
        if campo in dados and not isinstance(dados[campo], str):
            erros.append(f"'{campo}' precisa ser texto")
    if "apoio_ia" in dados and not isinstance(dados["apoio_ia"], bool):
        erros.append("'apoio_ia' precisa ser true ou false")
    if dados.get("apoio_ia") is True and not evidencias:
        erros.append("bug apoiado por IA sem evidência: achado de IA é hipótese até alguém reproduzir e anexar prova")

    if severidade in ("Crítica", "Alta") and not evidencias:
        avisos.append("severidade Crítica/Alta sem evidências: anexe print, vídeo ou log")
    if not dados.get("impacto"):
        avisos.append("'impacto' vazio: diga quem é afetado e se existe contorno")

    return erros, avisos


def evidencias_ausentes(dados: dict[str, Any], base: Path) -> list[str]:
    """Evidências que são caminho local e não existem (links http/https não são conferidos)."""
    ausentes = []
    for evidencia in dados.get("evidencias", []):
        if "://" in evidencia:
            continue
        if not (base / evidencia).is_file():
            ausentes.append(evidencia)
    return ausentes


def para_markdown(dados: dict[str, Any]) -> str:
    def lista(itens: Any) -> str:
        return "\n".join(f"- {md.linha(i)}" for i in itens) if itens else "- (nenhuma)"

    passos = "\n".join(f"{n}. {md.linha(p)}" for n, p in enumerate(dados.get("passos", []), start=1))
    apoio = "Sim (reproduzido e revisado por uma pessoa)" if dados.get("apoio_ia") else "Não"
    return (
        f"# Bug: {md.linha(dados['titulo'])}\n\n"
        f"| Campo | Valor |\n|---|---|\n"
        f"| ID | {md.celula(dados.get('id', '-'))} |\n"
        f"| Severidade | {dados['severidade']} |\n"
        f"| Reprodutibilidade | {dados.get('reprodutibilidade', 'não informada')} |\n"
        f"| Área / módulo | {md.celula(dados.get('area', '-'))} |\n"
        f"| Versão / build | {md.celula(dados['versao'])} |\n"
        f"| Ambiente | {md.celula(dados['ambiente'])} |\n"
        f"| Apoio de IA | {apoio} |\n\n"
        f"## Pré-condições\n\n{lista(dados.get('pre_condicoes', []))}\n\n"
        f"## Passos para reproduzir\n\n{passos}\n\n"
        f"## Resultado obtido\n\n{dados['resultado_obtido']}\n\n"
        f"## Resultado esperado\n\n{dados['resultado_esperado']}\n\n"
        f"## Impacto\n\n{dados.get('impacto', '(não informado)')}\n\n"
        f"## Evidências\n\n{lista(dados.get('evidencias', []))}\n\n"
        f"## Observações\n\n{dados.get('observacoes', '-')}\n"
    )
