"""Interface de linha de comando: qa-kit <comando> (ou python -m qa_kit <comando>).

Códigos de saída:
  0   sucesso (release: Go)
  1   release: Go com ressalvas
  2   release: No-go
  3   guarda: dado sensível encontrado
  64  entrada inválida (arquivo, JSON, CSV, XML, configuração ou campos)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from qa_kit import __version__, bug, coleta, config, guarda, historico, modelos, release, risco

SAIDA_DADO_SENSIVEL = 3
SAIDA_ENTRADA_INVALIDA = 64


def _escrever(texto: str, destino: Path | None) -> None:
    if destino is None:
        sys.stdout.write(texto)
    else:
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8", newline="\n")
        print(f"Gerado: {destino}", file=sys.stderr)


def _saida(args: argparse.Namespace) -> Path | None:
    return Path(args.saida) if args.saida else None


def _config(args: argparse.Namespace) -> config.Config:
    return config.carregar(Path(args.config) if args.config else None)


def cmd_novo(args: argparse.Namespace) -> int:
    destino = Path(args.saida) if args.saida else Path(f"{args.tipo}.md")
    criado = modelos.criar(args.tipo, destino, forcar=args.forcar)
    print(f"Criado: {criado}")
    return 0


def _validar_bug(caminho: Path, conferir_evidencias: bool) -> tuple[dict[str, Any], list[str]]:
    dados = bug.carregar(caminho)
    erros, avisos = bug.validar(dados)
    if conferir_evidencias and not erros:
        erros += [f"evidência não encontrada: {e}" for e in bug.evidencias_ausentes(dados, caminho.parent)]
    for aviso in avisos:
        print(f"aviso: {caminho}: {aviso}", file=sys.stderr)
    return dados, erros


def cmd_bug(args: argparse.Namespace) -> int:
    dados, erros = _validar_bug(Path(args.arquivo), args.conferir_evidencias)
    if erros:
        for erro in erros:
            print(f"erro: {erro}", file=sys.stderr)
        return SAIDA_ENTRADA_INVALIDA
    if args.validar_apenas:
        print("Bug válido.")
        return 0
    _escrever(bug.para_markdown(dados), _saida(args))
    return 0


def cmd_risco(args: argparse.Namespace) -> int:
    itens = risco.ler_csv(Path(args.arquivo), _config(args).risco)
    _escrever(risco.para_markdown(itens), _saida(args))
    return 0


def cmd_coletar(args: argparse.Namespace) -> int:
    dados = coleta.coletar(
        padroes_junit=args.junit,
        config=_config(args),
        commit=args.commit,
        build=args.build,
        criticos=Path(args.criticos) if args.criticos else None,
        repositorio=args.github,
        complemento=Path(args.complemento) if args.complemento else None,
    )
    _escrever(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", _saida(args))
    return 0


def cmd_release(args: argparse.Namespace) -> int:
    cfg = _config(args)
    resultado = release.avaliar(release.carregar(Path(args.arquivo)), cfg)
    texto = release.para_json(resultado) if args.formato == "json" else release.para_markdown(resultado)
    _escrever(texto, _saida(args))
    if args.historico:
        historico.registrar(Path(args.historico), resultado)
    if resultado.codigo_processo != resultado.codigo_saida:
        print(
            f"modo relatório: a recomendação real é '{resultado.recomendacao}' "
            f"(código {resultado.codigo_saida}), mas o processo sai com 0",
            file=sys.stderr,
        )
    return resultado.codigo_processo


def cmd_tendencia(args: argparse.Namespace) -> int:
    _escrever(historico.para_markdown(historico.ler(Path(args.arquivo)), args.ultimos), _saida(args))
    return 0


def cmd_validar(args: argparse.Namespace) -> int:
    """Valida arquivos de dados do kit, descobrindo o tipo pelo conteúdo. Usado no pre-commit."""
    falhas = 0
    for nome in args.arquivos:
        caminho = Path(nome)
        try:
            if caminho.suffix == ".toml":
                config.carregar(caminho)
            elif caminho.suffix == ".csv":
                risco.ler_csv(caminho)
            else:
                dados = json.loads(caminho.read_text(encoding="utf-8"))
                if isinstance(dados, dict) and "titulo" in dados:
                    erros = _validar_bug(caminho, conferir_evidencias=False)[1]
                    if erros:
                        raise ValueError("; ".join(erros))
                elif isinstance(dados, dict) and "origem" not in dados and set(dados) <= set(coleta.CAMPOS_COMPLEMENTO):
                    coleta.ler_complemento(caminho)
                else:
                    release.from_dict(dados)
        except (ValueError, OSError) as erro:
            falhas += 1
            print(f"erro: {caminho}: {erro}", file=sys.stderr)
    if not falhas:
        print(f"{len(args.arquivos)} arquivo(s) válido(s).")
    return SAIDA_ENTRADA_INVALIDA if falhas else 0


def cmd_guarda(args: argparse.Namespace) -> int:
    achados = guarda.verificar_arquivos([Path(a) for a in args.arquivos])
    for achado in achados:
        print(f"bloqueado: {achado}", file=sys.stderr)
    if achados:
        print(
            f"{len(achados)} achado(s). Remova o dado ou, se for comprovadamente falso alarme, "
            f"termine a linha com '{guarda.MARCADOR}'.",
            file=sys.stderr,
        )
        return SAIDA_DADO_SENSIVEL
    return 0


def montar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="qa-kit",
        description="Processo de QA executável: templates, bug report, risco, coleta de dados e gate de release.",
    )
    parser.add_argument("--version", action="version", version=f"qa-kit {__version__}")
    parser.add_argument("--config", help="arquivo de configuração (padrão: qa-kit.toml na pasta atual)")
    sub = parser.add_subparsers(dest="comando", required=True)

    p = sub.add_parser("novo", help="cria um documento a partir de um template")
    p.add_argument("tipo", choices=sorted(modelos.TIPOS))
    p.add_argument("-o", "--saida", help="arquivo de destino (padrão: <tipo>.md)")
    p.add_argument("--force", dest="forcar", action="store_true", help="sobrescreve se existir")
    p.set_defaults(func=cmd_novo)

    p = sub.add_parser("bug", help="valida um bug em JSON e gera o markdown")
    p.add_argument("arquivo", help="JSON do bug (veja examples/bug.json)")
    p.add_argument("-o", "--saida", help="gera o markdown neste arquivo")
    p.add_argument("--validar", dest="validar_apenas", action="store_true", help="só valida")
    p.add_argument(
        "--conferir-evidencias",
        action="store_true",
        help="exige que cada evidência local exista (caminho relativo ao JSON)",
    )
    p.set_defaults(func=cmd_bug)

    p = sub.add_parser("risco", help="calcula a matriz de risco a partir de CSV")
    p.add_argument("arquivo", help="CSV com funcionalidade, impacto, probabilidade")
    p.add_argument("-o", "--saida", help="gera o markdown neste arquivo")
    p.set_defaults(func=cmd_risco)

    p = sub.add_parser("coletar", help="monta o release.json a partir de JUnit, GitHub e complemento humano")
    p.add_argument("--junit", nargs="+", required=True, metavar="GLOB", help="arquivos JUnit XML (aceita glob)")
    p.add_argument("--criticos", help="manifesto de cenários críticos automatizados (um 'classname::name' por linha)")
    p.add_argument("--github", metavar="DONO/REPO", help="conta bugs abertos nas issues (token em GITHUB_TOKEN)")
    p.add_argument("--complemento", help="JSON com o que só pessoas informam (riscos aceitos, verificações)")
    p.add_argument("--commit", help="commit avaliado (padrão: GITHUB_SHA)")
    p.add_argument("--build", help="identificador da build (padrão: GITHUB_RUN_ID)")
    p.add_argument("-o", "--saida", help="grava o release.json neste arquivo")
    p.set_defaults(func=cmd_coletar)

    p = sub.add_parser("release", help="avalia critérios de release (gate)")
    p.add_argument("arquivo", help="JSON com as métricas do release (gerado por 'coletar')")
    p.add_argument("-o", "--saida", help="gera o relatório neste arquivo")
    p.add_argument("--formato", choices=("md", "json"), default="md", help="formato do relatório")
    p.add_argument("--historico", help="acrescenta o resultado a este arquivo JSONL")
    p.set_defaults(func=cmd_release)

    p = sub.add_parser("tendencia", help="resume o histórico do gate")
    p.add_argument("arquivo", help="histórico JSONL gerado por 'release --historico'")
    p.add_argument("--ultimos", type=int, default=10, help="quantas avaliações mostrar")
    p.add_argument("-o", "--saida", help="gera o markdown neste arquivo")
    p.set_defaults(func=cmd_tendencia)

    p = sub.add_parser("validar", help="valida arquivos de dados do kit (bug, release, complemento, CSV, TOML)")
    p.add_argument("arquivos", nargs="+")
    p.set_defaults(func=cmd_validar)

    p = sub.add_parser("guarda", help="procura segredos e dados pessoais nos arquivos")
    p.add_argument("arquivos", nargs="+")
    p.set_defaults(func=cmd_guarda)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = montar_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except (ValueError, OSError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return SAIDA_ENTRADA_INVALIDA


def executar() -> None:
    """Ponto de entrada do console: garante UTF-8 (o Windows usa cp1252 por padrão)."""
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
