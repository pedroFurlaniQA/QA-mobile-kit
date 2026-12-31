"""Coletor: monta o release.json a partir de fontes reais, em vez de números digitados.

Fontes:
  - JUnit XML (qualquer runner: pytest, Maestro, Appium, Gradle, XCTest via xcresult->junit)
  - Issues do GitHub (bugs abertos por label de severidade)
  - Complemento humano: o que só gente sabe (riscos aceitos, verificações, cenários manuais)

Regra do coletor: nunca preencher zero por omissão. Se uma fonte não foi informada,
o campo fica faltando e o gate rejeita a entrada.
"""

from __future__ import annotations

import glob
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from qa_kit import release
from qa_kit.config import Config, ConfigGithub

API_GITHUB = "https://api.github.com"
LIMITE_PAGINAS = 50
CAMPOS_BUGS = ("criticos_abertos", "altos_abertos_sem_contorno", "altos_abertos_com_contorno")
CAMPOS_CENARIOS = ("cenarios_criticos_planejados", "cenarios_criticos_executados", "cenarios_criticos_aprovados")
CAMPOS_COMPLEMENTO = (*CAMPOS_BUGS, *CAMPOS_CENARIOS, "taxa_crash_free", "riscos_aceitos", "verificacoes")

PASSOU, FALHOU, IGNORADO, INSTAVEL = "passou", "falhou", "ignorado", "instavel"


@dataclass(frozen=True)
class ResumoJUnit:
    resultados: dict[str, str]  # id do teste -> PASSOU | FALHOU | IGNORADO | INSTAVEL
    arquivos: int

    def _contar(self, *estados: str) -> int:
        return sum(1 for r in self.resultados.values() if r in estados)

    @property
    def executados(self) -> int:
        return self._contar(PASSOU, FALHOU, INSTAVEL)

    @property
    def falhando(self) -> int:
        return self._contar(FALHOU)

    @property
    def ignorados(self) -> int:
        return self._contar(IGNORADO)

    @property
    def taxa_flakiness(self) -> float:
        return round(self._contar(INSTAVEL) / self.executados, 4) if self.executados else 0.0


def _filhos(caso: ET.Element) -> set[str]:
    return {filho.tag for filho in caso}


def _resultado_de(caso: ET.Element) -> str:
    tags = _filhos(caso)
    if tags & {"failure", "error"}:
        return FALHOU
    # Formato Surefire/Gradle: falhou e passou na reexecução dentro do mesmo arquivo.
    if tags & {"flakyFailure", "flakyError"}:
        return INSTAVEL
    if "skipped" in tags:
        return IGNORADO
    return PASSOU


def _consolidar(execucoes: list[str]) -> str:
    """Resultado final de um teste que pode ter rodado várias vezes (reexecuções)."""
    vistos = set(execucoes)
    if INSTAVEL in vistos or {PASSOU, FALHOU} <= vistos:
        return INSTAVEL
    if FALHOU in vistos:
        return FALHOU
    if PASSOU in vistos:
        return PASSOU
    return IGNORADO


def expandir(padroes: Iterable[str]) -> list[Path]:
    """Expande caminhos e globs. Padrão que não acha nada é erro, não lista vazia."""
    arquivos: list[Path] = []
    for padrao in padroes:
        achados = sorted(glob.glob(padrao, recursive=True))  # noqa: PTH207 (aceita padrão absoluto)
        if not achados:
            raise FileNotFoundError(f"nenhum arquivo JUnit encontrado para '{padrao}' (a suíte rodou?)")
        arquivos += [Path(a) for a in achados]
    return list(dict.fromkeys(arquivos))


def ler_junit(arquivos: Iterable[Path]) -> ResumoJUnit:
    execucoes: dict[str, list[str]] = {}
    total = 0
    for arquivo in arquivos:
        total += 1
        try:
            raiz = ET.parse(arquivo).getroot()
        except ET.ParseError as erro:
            raise ValueError(f"{arquivo}: XML inválido: {erro}") from None
        if raiz.tag not in ("testsuites", "testsuite"):
            raise ValueError(f"{arquivo}: não parece JUnit (raiz <{raiz.tag}>)")
        for caso in raiz.iter("testcase"):
            ident = f"{caso.get('classname', '')}::{caso.get('name', '')}"
            execucoes.setdefault(ident, []).append(_resultado_de(caso))
    if not execucoes:
        raise ValueError("os arquivos JUnit não têm nenhum caso de teste")
    return ResumoJUnit({ident: _consolidar(lista) for ident, lista in execucoes.items()}, total)


def ler_criticos(caminho: Path) -> list[str]:
    """Manifesto de cenários críticos automatizados: um id 'classname::name' por linha."""
    ids = [linha.strip() for linha in caminho.read_text(encoding="utf-8").splitlines()]
    ids = [i for i in ids if i and not i.startswith("#")]
    repetidos = sorted({i for i in ids if ids.count(i) > 1})
    if repetidos:
        raise ValueError(f"{caminho}: cenário crítico repetido: {', '.join(repetidos)}")
    if not ids:
        raise ValueError(f"{caminho}: manifesto de cenários críticos vazio")
    return ids


def cenarios_criticos(ids: list[str], resumo: ResumoJUnit) -> dict[str, int]:
    """Planejado = está no manifesto. Executado = rodou. Aprovado = passou (ainda que instável)."""
    resultados = [resumo.resultados.get(ident) for ident in ids]
    return {
        "cenarios_criticos_planejados": len(ids),
        "cenarios_criticos_executados": sum(1 for r in resultados if r in (PASSOU, FALHOU, INSTAVEL)),
        "cenarios_criticos_aprovados": sum(1 for r in resultados if r in (PASSOU, INSTAVEL)),
    }


Buscar = Callable[[str, dict[str, str]], Any]


def _buscar_json(url: str, cabecalhos: dict[str, str]) -> Any:
    pedido = urllib.request.Request(url, headers=cabecalhos)  # noqa: S310 (https validado em contar_bugs_github)
    try:
        with urllib.request.urlopen(pedido, timeout=30) as resposta:  # noqa: S310
            return json.load(resposta)
    except urllib.error.HTTPError as erro:
        raise ValueError(
            f"GitHub respondeu {erro.code} para {url} (token sem acesso às issues ou repositório errado?)"
        ) from None
    except urllib.error.URLError as erro:
        raise ValueError(f"não consegui falar com o GitHub: {erro.reason}") from None


def contar_bugs_github(
    repositorio: str,
    labels: ConfigGithub,
    token: str | None,
    buscar: Buscar = _buscar_json,
    api: str | None = None,
) -> dict[str, int]:
    """Conta bugs abertos por severidade. Bug sem label de severidade conta como 'sem triagem'."""
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repositorio) or set(repositorio.split("/")) & {".", ".."}:
        raise ValueError(f"repositório inválido '{repositorio}'. Use dono/nome")
    api = (api or os.environ.get("GITHUB_API_URL") or API_GITHUB).rstrip("/")
    if not api.startswith("https://"):
        raise ValueError("a API do GitHub precisa ser https (o token não trafega em texto puro)")
    cabecalhos = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "qa-kit",
    }
    if token:
        cabecalhos["Authorization"] = f"Bearer {token}"

    contagem = dict.fromkeys(CAMPOS_BUGS, 0) | {"bugs_sem_triagem": 0}
    severidades = {labels.label_critica, labels.label_alta, labels.label_media, labels.label_baixa}
    severidades = {s.lower() for s in severidades}
    filtro = urllib.parse.quote(labels.label_bug)
    for pagina in range(1, LIMITE_PAGINAS + 1):
        url = f"{api}/repos/{repositorio}/issues?state=open&labels={filtro}&per_page=100&page={pagina}"
        itens = buscar(url, cabecalhos)
        if not isinstance(itens, list):
            raise ValueError("resposta inesperada do GitHub ao listar issues")
        for issue in itens:
            if "pull_request" in issue:
                continue
            nomes = {str(label.get("name", "")).lower() for label in issue.get("labels", [])}
            if labels.label_critica.lower() in nomes:
                contagem["criticos_abertos"] += 1
            elif labels.label_alta.lower() in nomes:
                com_contorno = labels.label_contorno.lower() in nomes
                contagem["altos_abertos_com_contorno" if com_contorno else "altos_abertos_sem_contorno"] += 1
            elif not nomes & severidades:
                contagem["bugs_sem_triagem"] += 1
        if len(itens) < 100:
            return contagem
    raise ValueError(f"mais de {LIMITE_PAGINAS * 100} bugs abertos: contagem interrompida, refine a label")


def ler_complemento(caminho: Path) -> dict[str, Any]:
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except json.JSONDecodeError as erro:
        raise ValueError(f"{caminho}: JSON inválido: {erro}") from None
    if not isinstance(dados, dict):
        raise ValueError(f"{caminho}: o complemento precisa ser um objeto")
    extras = set(dados) - set(CAMPOS_COMPLEMENTO)
    if extras:
        raise ValueError(
            f"{caminho}: campos não permitidos no complemento: {', '.join(sorted(extras))} "
            "(resultado de teste automatizado vem do JUnit, nunca digitado)"
        )
    return dados


def montar(
    *,
    junit: ResumoJUnit,
    commit: str,
    build: str,
    fonte_junit: str,
    criticos: list[str] | None = None,
    bugs: dict[str, int] | None = None,
    fonte_bugs: str | None = None,
    complemento: dict[str, Any] | None = None,
    fonte_complemento: str | None = None,
    agora: datetime | None = None,
) -> dict[str, Any]:
    """Junta as fontes em um release.json com origem e digest. Valida antes de devolver."""
    complemento = dict(complemento or {})
    agora = agora or datetime.now(UTC)
    fontes = [fonte_junit]
    dados: dict[str, Any] = {
        "schema": release.SCHEMA,
        "testes_automatizados_total": junit.executados,
        "testes_automatizados_falhando": junit.falhando,
        "testes_ignorados": junit.ignorados,
        "taxa_flakiness": junit.taxa_flakiness,
    }

    if bugs is not None:
        duplicados = [c for c in CAMPOS_BUGS if c in complemento]
        if duplicados:
            raise ValueError(f"bugs vêm do tracker; remova do complemento: {', '.join(duplicados)}")
        dados.update(bugs)
        fontes.append(fonte_bugs or "tracker")

    automatizados = cenarios_criticos(criticos, junit) if criticos else dict.fromkeys(CAMPOS_CENARIOS, 0)
    manuais = {campo: complemento.pop(campo) for campo in CAMPOS_CENARIOS if campo in complemento}
    if manuais and len(manuais) != len(CAMPOS_CENARIOS):
        raise ValueError(f"cenários manuais no complemento precisam dos três campos: {', '.join(CAMPOS_CENARIOS)}")
    if not criticos and not manuais:
        raise ValueError(
            "sem cenários críticos: informe --criticos (automatizados) ou os campos no complemento (manuais)"
        )
    for campo in CAMPOS_CENARIOS:
        manual = manuais.get(campo, 0)
        if not isinstance(manual, int) or isinstance(manual, bool) or manual < 0:
            raise ValueError(f"complemento: '{campo}' precisa ser inteiro maior ou igual a zero")
        dados[campo] = automatizados[campo] + manual

    campos_manuais = sorted([*manuais, *complemento])
    dados.update(complemento)
    if fonte_complemento:
        fontes.append(fonte_complemento)

    faltando = [c for c in CAMPOS_BUGS if c not in dados]
    if faltando:
        raise ValueError(
            f"contagem de bugs ausente ({', '.join(faltando)}): informe --github ou os campos no complemento"
        )

    dados["origem"] = {
        "commit": commit,
        "build": build,
        "coletado_em": agora.isoformat(timespec="seconds"),
        "fontes": fontes,
        "campos_manuais": campos_manuais,
    }
    dados["origem"]["digest"] = release.calcular_digest(dados)
    release.from_dict(dados)  # falha aqui, na coleta, e não só na hora do gate
    return dados


def coletar(
    *,
    padroes_junit: list[str],
    config: Config,
    commit: str | None,
    build: str | None,
    criticos: Path | None = None,
    repositorio: str | None = None,
    complemento: Path | None = None,
    ambiente: dict[str, str] | None = None,
) -> dict[str, Any]:
    ambiente = dict(os.environ) if ambiente is None else ambiente
    commit = commit or ambiente.get("GITHUB_SHA")
    build = build or ambiente.get("GITHUB_RUN_ID")
    if not commit or not build:
        raise ValueError("informe --commit e --build (no GitHub Actions eles vêm de GITHUB_SHA e GITHUB_RUN_ID)")
    arquivos = expandir(padroes_junit)
    bugs = None
    if repositorio:
        bugs = contar_bugs_github(repositorio, config.github, ambiente.get("GITHUB_TOKEN") or ambiente.get("GH_TOKEN"))
    return montar(
        junit=ler_junit(arquivos),
        commit=commit,
        build=build,
        fonte_junit=f"junit: {len(arquivos)} arquivo(s)",
        criticos=ler_criticos(criticos) if criticos else None,
        bugs=bugs,
        fonte_bugs=f"github: {repositorio}" if repositorio else None,
        complemento=ler_complemento(complemento) if complemento else None,
        fonte_complemento=f"complemento humano: {complemento.name}" if complemento else None,
    )
