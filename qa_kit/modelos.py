"""Criação de documentos a partir dos templates embutidos no pacote."""

from __future__ import annotations

from importlib import resources
from pathlib import Path

TIPOS: dict[str, str] = {
    "plano": "plano-de-teste.md",
    "charter": "charter-sessao-exploratoria.md",
    "bug": "bug-report.md",
    "risco": "matriz-de-risco.md",
    "release": "checklist-release.md",
    "relatorio": "relatorio-de-qualidade.md",
    "dispositivos": "matriz-de-dispositivos.md",
}


def ler(tipo: str) -> str:
    if tipo not in TIPOS:
        raise ValueError(f"tipo desconhecido '{tipo}'. Use: {', '.join(TIPOS)}")
    origem = resources.files("qa_kit").joinpath("templates", TIPOS[tipo])
    if not origem.is_file():
        raise FileNotFoundError(f"template '{TIPOS[tipo]}' não está no pacote instalado (instalação corrompida)")
    return origem.read_text(encoding="utf-8")


def criar(tipo: str, destino: Path, forcar: bool = False) -> Path:
    conteudo = ler(tipo)
    if destino.exists() and not forcar:
        raise FileExistsError(f"{destino} já existe. Use --force para sobrescrever.")
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(conteudo, encoding="utf-8", newline="\n")
    return destino
