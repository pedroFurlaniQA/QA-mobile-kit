"""Interface de linha de comando: python -m qa_kit <comando>.

Códigos de saída:
  0   sucesso (release: Go)
  1   release: Go com ressalvas
  2   release: No-go
  64  entrada inválida (arquivo, JSON, CSV ou campos)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from qa_kit import bug, modelos, release, risco

SAIDA_ENTRADA_INVALIDA = 64


def _escrever(texto: str, destino: Optional[Path]) -> None:
    if destino is None:
        sys.stdout.write(texto)
    else:
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8")
        print(f"Gerado: {destino}")


def cmd_novo(args: argparse.Namespace) -> int:
    destino = Path(args.saida) if args.saida else Path(f"{args.tipo}.md")
    criado = modelos.criar(args.tipo, destino, forcar=args.forcar)
    print(f"Criado: {criado}")
    return 0


def cmd_bug(args: argparse.Namespace) -> int:
    dados = bug.carregar(Path(args.arquivo))
    erros, avisos = bug.validar(dados)
    for aviso in avisos:
        print(f"aviso: {aviso}", file=sys.stderr)
    if erros:
        for erro in erros:
            print(f"erro: {erro}", file=sys.stderr)
        return SAIDA_ENTRADA_INVALIDA
    if args.validar_apenas:
        print("Bug válido.")
        return 0
    _escrever(bug.para_markdown(dados), Path(args.saida) if args.saida else None)
    return 0


def cmd_risco(args: argparse.Namespace) -> int:
    itens = risco.ler_csv(Path(args.arquivo))
    _escrever(risco.para_markdown(itens), Path(args.saida) if args.saida else None)
    return 0


def cmd_release(args: argparse.Namespace) -> int:
    entrada = release.carregar(Path(args.arquivo))
    resultado = release.avaliar(entrada)
    _escrever(release.para_markdown(resultado), Path(args.saida) if args.saida else None)
    return resultado.codigo_saida


def montar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="qa-kit",
        description="Ferramentas de processo de QA: templates, bug report, risco e gate de release.",
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    p_novo = sub.add_parser("novo", help="cria um documento a partir de um template")
    p_novo.add_argument("tipo", choices=sorted(modelos.TIPOS))
    p_novo.add_argument("-o", "--saida", help="arquivo de destino (padrão: <tipo>.md)")
    p_novo.add_argument("--force", dest="forcar", action="store_true", help="sobrescreve se existir")
    p_novo.set_defaults(func=cmd_novo)

    p_bug = sub.add_parser("bug", help="valida um bug em JSON e gera o markdown")
    p_bug.add_argument("arquivo", help="JSON do bug (veja examples/bug.json)")
    p_bug.add_argument("-o", "--saida", help="gera o markdown neste arquivo")
    p_bug.add_argument("--validar", dest="validar_apenas", action="store_true", help="só valida")
    p_bug.set_defaults(func=cmd_bug)

    p_risco = sub.add_parser("risco", help="calcula a matriz de risco a partir de CSV")
    p_risco.add_argument("arquivo", help="CSV com funcionalidade, impacto, probabilidade")
    p_risco.add_argument("-o", "--saida", help="gera o markdown neste arquivo")
    p_risco.set_defaults(func=cmd_risco)

    p_rel = sub.add_parser("release", help="avalia critérios de release (gate)")
    p_rel.add_argument("arquivo", help="JSON com as métricas do release (veja examples/release.json)")
    p_rel.add_argument("-o", "--saida", help="gera o relatório neste arquivo")
    p_rel.set_defaults(func=cmd_release)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = montar_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError, FileExistsError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return SAIDA_ENTRADA_INVALIDA
