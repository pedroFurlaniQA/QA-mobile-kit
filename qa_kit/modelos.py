"""Criação de documentos a partir dos templates da pasta templates/."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Dict

RAIZ = Path(__file__).resolve().parent.parent
PASTA_TEMPLATES = RAIZ / "templates"

TIPOS: Dict[str, str] = {
    "plano": "plano-de-teste.md",
    "charter": "charter-sessao-exploratoria.md",
    "bug": "bug-report.md",
    "risco": "matriz-de-risco.md",
    "release": "checklist-release.md",
    "relatorio": "relatorio-de-qualidade.md",
}


def criar(tipo: str, destino: Path, forcar: bool = False) -> Path:
    if tipo not in TIPOS:
        raise ValueError(f"tipo desconhecido '{tipo}'. Use: {', '.join(TIPOS)}")
    origem = PASTA_TEMPLATES / TIPOS[tipo]
    if not origem.exists():
        raise FileNotFoundError(
            f"template não encontrado em {origem}. "
            "O qa-kit precisa rodar a partir da pasta do repositório."
        )
    if destino.exists() and not forcar:
        raise FileExistsError(f"{destino} já existe. Use --force para sobrescrever.")
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(origem, destino)
    return destino
