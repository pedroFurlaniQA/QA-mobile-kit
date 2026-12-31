"""Validação e renderização de bug report (padrão de docs/03-reporte-de-bugs.md)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

SEVERIDADES = ("Crítica", "Alta", "Média", "Baixa")
REPRODUTIBILIDADE = ("Sempre", "Às vezes", "Uma vez")

CAMPOS_TEXTO = ("titulo", "ambiente", "versao", "resultado_obtido", "resultado_esperado")


def carregar(caminho: Path) -> Dict[str, Any]:
    with open(caminho, encoding="utf-8") as arquivo:
        try:
            dados = json.load(arquivo)
        except json.JSONDecodeError as erro:
            raise ValueError(f"JSON inválido: {erro}") from None
    if not isinstance(dados, dict):
        raise ValueError("o JSON do bug precisa ser um objeto")
    return dados


def validar(dados: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """Retorna (erros, avisos). Erros bloqueiam o reporte; avisos são recomendações."""
    erros: List[str] = []
    avisos: List[str] = []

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

    evidencias = dados.get("evidencias", [])
    if not isinstance(evidencias, list):
        erros.append("'evidencias' precisa ser uma lista")
        evidencias = []

    if severidade in ("Crítica", "Alta") and not evidencias:
        avisos.append("severidade Crítica/Alta sem evidências: anexe print, vídeo ou log")
    if not dados.get("impacto"):
        avisos.append("'impacto' vazio: diga quem é afetado e se existe contorno")

    return erros, avisos


def para_markdown(dados: Dict[str, Any]) -> str:
    def lista(itens: Any) -> str:
        return "\n".join(f"- {i}" for i in itens) if itens else "- (nenhuma)"

    passos = "\n".join(f"{n}. {p}" for n, p in enumerate(dados.get("passos", []), start=1))
    return (
        f"# Bug: {dados['titulo']}\n\n"
        f"| Campo | Valor |\n|---|---|\n"
        f"| Severidade | {dados['severidade']} |\n"
        f"| Reprodutibilidade | {dados.get('reprodutibilidade', 'não informada')} |\n"
        f"| Área / módulo | {dados.get('area', '-')} |\n"
        f"| Versão / build | {dados['versao']} |\n"
        f"| Ambiente | {dados['ambiente']} |\n\n"
        f"## Pré-condições\n\n{lista(dados.get('pre_condicoes', []))}\n\n"
        f"## Passos para reproduzir\n\n{passos}\n\n"
        f"## Resultado obtido\n\n{dados['resultado_obtido']}\n\n"
        f"## Resultado esperado\n\n{dados['resultado_esperado']}\n\n"
        f"## Impacto\n\n{dados.get('impacto', '(não informado)')}\n\n"
        f"## Evidências\n\n{lista(dados.get('evidencias', []))}\n\n"
        f"## Observações\n\n{dados.get('observacoes', '-')}\n"
    )
