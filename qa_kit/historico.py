"""Histórico do gate: uma linha JSON por avaliação, para enxergar tendência entre releases."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from qa_kit import md, release


def registrar(caminho: Path, resultado: release.Resultado) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("a", encoding="utf-8", newline="\n") as arquivo:
        arquivo.write(json.dumps(release.para_dict(resultado), ensure_ascii=False) + "\n")


def ler(caminho: Path) -> list[dict[str, Any]]:
    registros = []
    for numero, linha in enumerate(caminho.read_text(encoding="utf-8").splitlines(), start=1):
        if not linha.strip():
            continue
        try:
            registro = json.loads(linha)
        except json.JSONDecodeError as erro:
            raise ValueError(f"{caminho}, linha {numero}: JSON inválido: {erro}") from None
        if not isinstance(registro, dict) or "recomendacao" not in registro or "metricas" not in registro:
            raise ValueError(f"{caminho}, linha {numero}: não é um registro do gate")
        registros.append(registro)
    if not registros:
        raise ValueError(f"{caminho}: histórico vazio")
    return registros


def para_markdown(registros: list[dict[str, Any]], ultimos: int = 10) -> str:
    recorte = registros[-ultimos:]
    linhas = [
        f"## Tendência do gate (últimas {len(recorte)} de {len(registros)} avaliações)",
        "",
        "| Data | Commit | Recomendação | Bloqueios | Ressalvas | Críticos | Falhando | Ignorados | Flakiness |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in recorte:
        m = r["metricas"]
        linhas.append(
            f"| {md.celula(str(r.get('avaliado_em', '?'))[:10])} | {md.celula(str(r.get('commit') or 'manual')[:8])} "
            f"| {md.celula(r['recomendacao'])} | {len(r.get('bloqueios', []))} | {len(r.get('ressalvas', []))} "
            f"| {m.get('criticos_abertos', '?')} | {m.get('testes_automatizados_falhando', '?')} "
            f"| {m.get('testes_ignorados', '?')} | {float(m.get('taxa_flakiness', 0)):.1%} |"
        )
    total = len(registros)
    no_go = sum(1 for r in registros if r["recomendacao"] == release.NO_GO)
    manuais = sum(1 for r in registros if not r.get("commit"))
    linhas += [
        "",
        f"- No-go em {no_go} de {total} avaliações ({no_go / total:.0%}).",
        f"- Avaliações com dados preenchidos à mão: {manuais} de {total}.",
        "",
    ]
    return "\n".join(linhas)
