"""Gate de release: transforma métricas em recomendação Go / Go com ressalvas / No-go.

As regras espelham docs/05-criterios-de-release.md. O QA recomenda; quem decide é o time.
Códigos de saída: 0 = Go, 1 = Go com ressalvas, 2 = No-go.

Princípio: ausência de dado nunca vira aprovação. Campo faltando é entrada inválida,
zero cenários planejados é bloqueio, dado sem origem é (no mínimo) ressalva.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from qa_kit import md
from qa_kit.config import Config

SCHEMA = 2

CAMPOS_INTEIROS = (
    "criticos_abertos",
    "altos_abertos_sem_contorno",
    "altos_abertos_com_contorno",
    "cenarios_criticos_planejados",
    "cenarios_criticos_executados",
    "cenarios_criticos_aprovados",
    "testes_automatizados_total",
    "testes_automatizados_falhando",
    "testes_ignorados",
)
CAMPOS_OBRIGATORIOS = (*CAMPOS_INTEIROS, "taxa_flakiness")
CAMPOS_OPCIONAIS = ("schema", "bugs_sem_triagem", "taxa_crash_free", "riscos_aceitos", "verificacoes", "origem")
CAMPOS_RISCO_ACEITO = ("risco", "responsavel", "mitigacao", "prazo")
CAMPOS_ORIGEM = ("commit", "build", "coletado_em", "fontes", "campos_manuais", "digest")
STATUS_VERIFICACAO = ("ok", "falhou", "pendente", "nao_se_aplica")

GO = "Go"
RESSALVAS = "Go com ressalvas"
NO_GO = "No-go"
CODIGO_SAIDA = {GO: 0, RESSALVAS: 1, NO_GO: 2}


@dataclass(frozen=True)
class RiscoAceito:
    risco: str
    responsavel: str
    mitigacao: str
    prazo: date


@dataclass(frozen=True)
class Verificacao:
    status: str
    detalhe: str  # evidência (ok/falhou) ou justificativa (nao_se_aplica)


@dataclass(frozen=True)
class Origem:
    commit: str
    build: str
    coletado_em: datetime
    fontes: tuple[str, ...]
    campos_manuais: tuple[str, ...]
    # True/False: o digest confere ou não com os dados. None: sem digest (preenchido à mão).
    digest_confere: bool | None


@dataclass(frozen=True)
class Entrada:
    criticos_abertos: int
    altos_abertos_sem_contorno: int
    altos_abertos_com_contorno: int
    cenarios_criticos_planejados: int
    cenarios_criticos_executados: int
    cenarios_criticos_aprovados: int
    testes_automatizados_total: int
    testes_automatizados_falhando: int
    testes_ignorados: int
    taxa_flakiness: float
    bugs_sem_triagem: int = 0
    taxa_crash_free: float | None = None
    riscos_aceitos: tuple[RiscoAceito, ...] = ()
    verificacoes: dict[str, Verificacao] = field(default_factory=dict)
    origem: Origem | None = None


@dataclass(frozen=True)
class Resultado:
    recomendacao: str
    bloqueios: list[str]
    ressalvas: list[str]
    entrada: Entrada
    config: Config
    avaliado_em: datetime

    @property
    def codigo_saida(self) -> int:
        """Código da recomendação real: 0 Go, 1 ressalvas, 2 No-go."""
        return CODIGO_SAIDA[self.recomendacao]

    @property
    def codigo_processo(self) -> int:
        """Código que o processo devolve. No modo relatório o gate informa, mas não falha."""
        return 0 if self.config.gate.modo == "relatorio" else self.codigo_saida


def calcular_digest(dados: dict[str, Any]) -> str:
    """Impressão digital dos dados (sem o próprio digest).

    Detecta edição depois da coleta. Não é assinatura: quem edita pode recalcular.
    A garantia forte vem de o arquivo ser artefato do pipeline, nunca commitado à mão.
    """
    copia = json.loads(json.dumps(dados))
    if isinstance(copia.get("origem"), dict):
        copia["origem"].pop("digest", None)
    canonico = json.dumps(copia, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(canonico.encode("utf-8")).hexdigest()


def carregar(caminho: Path) -> Entrada:
    with caminho.open(encoding="utf-8") as arquivo:
        try:
            dados = json.load(arquivo)
        except json.JSONDecodeError as erro:
            raise ValueError(f"JSON inválido: {erro}") from None
    return from_dict(dados)


def _texto(valor: Any, onde: str) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{onde} precisa ser texto não vazio")
    return valor.strip()


def _inteiro(dados: dict[str, Any], campo: str) -> int:
    valor = dados[campo]
    if not isinstance(valor, int) or isinstance(valor, bool) or valor < 0:
        raise ValueError(f"'{campo}' precisa ser inteiro maior ou igual a zero")
    return valor


def _taxa(valor: Any, campo: str) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not 0 <= valor <= 1:
        raise ValueError(f"'{campo}' precisa estar entre 0 e 1 (ex.: 0.03 = 3%)")
    return float(valor)


def _riscos_aceitos(bruto: Any) -> tuple[RiscoAceito, ...]:
    if not isinstance(bruto, list):
        raise ValueError("'riscos_aceitos' precisa ser uma lista")
    prontos = []
    for indice, risco in enumerate(bruto, start=1):
        onde = f"risco aceito {indice}"
        if not isinstance(risco, dict):
            raise ValueError(f"{onde}: precisa ser um objeto")
        extras = set(risco) - set(CAMPOS_RISCO_ACEITO)
        if extras:
            raise ValueError(f"{onde}: campos desconhecidos: {', '.join(sorted(extras))}")
        faltando = [c for c in CAMPOS_RISCO_ACEITO if not isinstance(risco.get(c), str) or not risco[c].strip()]
        if faltando:
            raise ValueError(
                f"{onde}: faltam (como texto) {', '.join(faltando)} "
                "(sem responsável, mitigação e prazo não é risco aceito)"
            )
        try:
            prazo = date.fromisoformat(risco["prazo"].strip())
        except ValueError:
            raise ValueError(f"{onde}: 'prazo' precisa ser data AAAA-MM-DD, recebi {risco['prazo']!r}") from None
        prontos.append(
            RiscoAceito(risco["risco"].strip(), risco["responsavel"].strip(), risco["mitigacao"].strip(), prazo)
        )
    return tuple(prontos)


def _verificacoes(bruto: Any) -> dict[str, Verificacao]:
    if not isinstance(bruto, dict):
        raise ValueError("'verificacoes' precisa ser um objeto (nome -> status)")
    prontas: dict[str, Verificacao] = {}
    for nome, item in bruto.items():
        onde = f"verificação '{nome}'"
        if not isinstance(item, dict):
            raise ValueError(f"{onde}: precisa ser um objeto")
        extras = set(item) - {"status", "evidencia", "justificativa"}
        if extras:
            raise ValueError(f"{onde}: campos desconhecidos: {', '.join(sorted(extras))}")
        status = item.get("status")
        if status not in STATUS_VERIFICACAO:
            raise ValueError(f"{onde}: 'status' deve ser um de: {', '.join(STATUS_VERIFICACAO)}")
        if status == "ok":
            detalhe = _texto(item.get("evidencia"), f"{onde}: 'evidencia' (status ok sem evidência não vale)")
        elif status == "nao_se_aplica":
            detalhe = _texto(item.get("justificativa"), f"{onde}: 'justificativa' (diga por que não se aplica)")
        else:
            detalhe = str(item.get("evidencia") or item.get("justificativa") or "").strip()
        prontas[nome] = Verificacao(status, detalhe)
    return prontas


def _origem(bruto: Any, dados: dict[str, Any]) -> Origem:
    if not isinstance(bruto, dict):
        raise ValueError("'origem' precisa ser um objeto")
    extras = set(bruto) - set(CAMPOS_ORIGEM)
    if extras:
        raise ValueError(f"origem: campos desconhecidos: {', '.join(sorted(extras))}")
    commit = _texto(bruto.get("commit"), "origem: 'commit'")
    build = _texto(bruto.get("build"), "origem: 'build'")
    try:
        coletado_em = datetime.fromisoformat(_texto(bruto.get("coletado_em"), "origem: 'coletado_em'"))
    except ValueError as erro:
        raise ValueError(f"origem: 'coletado_em' precisa ser data e hora ISO 8601 ({erro})") from None
    if coletado_em.tzinfo is None:
        coletado_em = coletado_em.replace(tzinfo=UTC)
    listas = {}
    for campo in ("fontes", "campos_manuais"):
        valor = bruto.get(campo, [])
        if not isinstance(valor, list) or any(not isinstance(v, str) or not v.strip() for v in valor):
            raise ValueError(f"origem: '{campo}' precisa ser uma lista de textos")
        listas[campo] = tuple(valor)
    if not listas["fontes"]:
        raise ValueError("origem: 'fontes' precisa dizer de onde os números vieram")
    digest = bruto.get("digest")
    if digest is not None and not isinstance(digest, str):
        raise ValueError("origem: 'digest' precisa ser texto")
    confere = None if digest is None else digest == calcular_digest(dados)
    return Origem(commit, build, coletado_em, listas["fontes"], listas["campos_manuais"], confere)


def from_dict(dados: Any) -> Entrada:
    if not isinstance(dados, dict):
        raise ValueError("o JSON de release precisa ser um objeto")

    desconhecidos = set(dados) - set(CAMPOS_OBRIGATORIOS) - set(CAMPOS_OPCIONAIS)
    if desconhecidos:
        raise ValueError(f"campos desconhecidos: {', '.join(sorted(desconhecidos))}")
    faltando = [c for c in CAMPOS_OBRIGATORIOS if c not in dados]
    if faltando:
        raise ValueError(
            f"campos obrigatórios ausentes: {', '.join(faltando)} (dado ausente não é zero; informe o valor)"
        )
    if dados.get("schema", SCHEMA) != SCHEMA:
        raise ValueError(f"'schema' {dados['schema']!r} não suportado (esta versão lê o schema {SCHEMA})")

    valores: dict[str, Any] = {campo: _inteiro(dados, campo) for campo in CAMPOS_INTEIROS}
    valores["taxa_flakiness"] = _taxa(dados["taxa_flakiness"], "taxa_flakiness")
    if "bugs_sem_triagem" in dados:
        valores["bugs_sem_triagem"] = _inteiro(dados, "bugs_sem_triagem")
    if dados.get("taxa_crash_free") is not None:
        valores["taxa_crash_free"] = _taxa(dados["taxa_crash_free"], "taxa_crash_free")

    if valores["cenarios_criticos_executados"] > valores["cenarios_criticos_planejados"]:
        raise ValueError("'cenarios_criticos_executados' não pode ser maior que os planejados")
    if valores["cenarios_criticos_aprovados"] > valores["cenarios_criticos_executados"]:
        raise ValueError("'cenarios_criticos_aprovados' não pode ser maior que os executados")
    if valores["testes_automatizados_falhando"] > valores["testes_automatizados_total"]:
        raise ValueError("'testes_automatizados_falhando' não pode ser maior que o total executado")

    valores["riscos_aceitos"] = _riscos_aceitos(dados.get("riscos_aceitos", []))
    valores["verificacoes"] = _verificacoes(dados.get("verificacoes", {}))
    if dados.get("origem") is not None:
        valores["origem"] = _origem(dados["origem"], dados)
    return Entrada(**valores)


def _avaliar_origem(
    entrada: Entrada, config: Config, agora: datetime, bloqueios: list[str], ressalvas: list[str]
) -> None:
    origem = entrada.origem
    if origem is None:
        alvo = bloqueios if config.gate.exigir_origem else ressalvas
        alvo.append("dados sem origem verificável (commit, build, data e fontes): preenchidos à mão")
        return
    if origem.digest_confere is False:
        bloqueios.append("os dados foram alterados depois da coleta (digest não confere): colete de novo")
    elif origem.digest_confere is None:
        alvo = bloqueios if config.gate.exigir_origem else ressalvas
        alvo.append("origem sem digest: os dados não vieram do coletor (qa-kit coletar)")
    idade_horas = (agora - origem.coletado_em).total_seconds() / 3600
    if idade_horas < -1:
        bloqueios.append("data de coleta está no futuro: confira o relógio ou a origem dos dados")
    elif config.gate.max_idade_horas and idade_horas > config.gate.max_idade_horas:
        bloqueios.append(
            f"dados coletados há {idade_horas:.0f}h (limite {config.gate.max_idade_horas}h): colete de novo"
        )


def _avaliar_verificacoes(entrada: Entrada, config: Config, bloqueios: list[str]) -> None:
    for nome in config.gate.verificacoes_obrigatorias:
        verificacao = entrada.verificacoes.get(nome)
        if verificacao is None:
            bloqueios.append(f"verificação obrigatória '{nome}' não informada")
        elif verificacao.status == "pendente":
            bloqueios.append(f"verificação obrigatória '{nome}' pendente")
    for nome, verificacao in entrada.verificacoes.items():
        if verificacao.status == "falhou":
            bloqueios.append(f"verificação '{nome}' falhou")


def avaliar(entrada: Entrada, config: Config | None = None, agora: datetime | None = None) -> Resultado:
    config = config or Config()
    agora = agora or datetime.now(UTC)
    gate = config.gate
    bloqueios: list[str] = []
    ressalvas: list[str] = []

    if entrada.criticos_abertos:
        bloqueios.append(f"{entrada.criticos_abertos} bug(s) crítico(s) aberto(s)")
    if entrada.altos_abertos_sem_contorno:
        bloqueios.append(f"{entrada.altos_abertos_sem_contorno} bug(s) alto(s) sem contorno aprovado")
    if entrada.bugs_sem_triagem:
        bloqueios.append(
            f"{entrada.bugs_sem_triagem} bug(s) aberto(s) sem severidade: sem triagem, pode haver crítico escondido"
        )

    if entrada.cenarios_criticos_planejados == 0:
        bloqueios.append("nenhum cenário crítico planejado: não há evidência de teste do que importa")
    nao_executados = entrada.cenarios_criticos_planejados - entrada.cenarios_criticos_executados
    if nao_executados:
        bloqueios.append(f"{nao_executados} cenário(s) crítico(s) planejado(s) não executado(s)")
    reprovados = entrada.cenarios_criticos_executados - entrada.cenarios_criticos_aprovados
    if reprovados:
        bloqueios.append(f"{reprovados} cenário(s) crítico(s) executado(s) e reprovado(s)")

    if entrada.testes_automatizados_total == 0:
        bloqueios.append("nenhum teste automatizado executado: a regressão não rodou")
    if entrada.testes_automatizados_falhando:
        bloqueios.append(f"{entrada.testes_automatizados_falhando} teste(s) automatizado(s) falhando")

    hoje = agora.date()
    for risco in entrada.riscos_aceitos:
        if risco.prazo < hoje:
            bloqueios.append(
                f"risco aceito com prazo vencido em {risco.prazo.isoformat()} "
                f"(responsável: {md.linha(risco.responsavel)}): renegociar ou corrigir"
            )

    if gate.min_crash_free:
        if entrada.taxa_crash_free is None:
            bloqueios.append(f"taxa de sessões sem crash não informada (mínimo {gate.min_crash_free:.2%})")
        elif entrada.taxa_crash_free < gate.min_crash_free:
            bloqueios.append(f"sessões sem crash em {entrada.taxa_crash_free:.2%} (mínimo {gate.min_crash_free:.2%})")

    _avaliar_verificacoes(entrada, config, bloqueios)
    _avaliar_origem(entrada, config, agora, bloqueios, ressalvas)

    if entrada.altos_abertos_com_contorno:
        ressalvas.append(f"{entrada.altos_abertos_com_contorno} bug(s) alto(s) com contorno")
    if entrada.riscos_aceitos:
        ressalvas.append(f"{len(entrada.riscos_aceitos)} risco(s) aceito(s) pelo time")
    if entrada.taxa_flakiness > gate.limite_flakiness:
        ressalvas.append(f"automação instável: {entrada.taxa_flakiness:.1%} (limite {gate.limite_flakiness:.0%})")
    if entrada.testes_ignorados > gate.max_testes_ignorados:
        ressalvas.append(f"{entrada.testes_ignorados} teste(s) ignorado(s) (limite {gate.max_testes_ignorados})")

    if bloqueios:
        recomendacao = NO_GO
    elif ressalvas:
        recomendacao = RESSALVAS
    else:
        recomendacao = GO
    return Resultado(recomendacao, bloqueios, ressalvas, entrada, config, agora)


def para_dict(resultado: Resultado) -> dict[str, Any]:
    """Saída para máquina (--formato json) e para o histórico."""
    entrada, origem = resultado.entrada, resultado.entrada.origem
    return {
        "schema": SCHEMA,
        "avaliado_em": resultado.avaliado_em.isoformat(timespec="seconds"),
        "recomendacao": resultado.recomendacao,
        "codigo": resultado.codigo_saida,
        "modo": resultado.config.gate.modo,
        "bloqueios": resultado.bloqueios,
        "ressalvas": resultado.ressalvas,
        "commit": origem.commit if origem else None,
        "build": origem.build if origem else None,
        "config": resultado.config.fonte,
        "metricas": {
            **{campo: getattr(entrada, campo) for campo in CAMPOS_INTEIROS},
            "bugs_sem_triagem": entrada.bugs_sem_triagem,
            "taxa_flakiness": entrada.taxa_flakiness,
            "taxa_crash_free": entrada.taxa_crash_free,
            "riscos_aceitos": len(entrada.riscos_aceitos),
        },
    }


def para_json(resultado: Resultado) -> str:
    return json.dumps(para_dict(resultado), ensure_ascii=False, indent=2) + "\n"


def para_markdown(resultado: Resultado) -> str:
    entrada, origem, gate = resultado.entrada, resultado.entrada.origem, resultado.config.gate
    linhas = [f"## Recomendação: **{resultado.recomendacao}**", ""]
    if gate.modo == "relatorio":
        linhas += ["> Modo relatório (calibração): o gate informa, mas não bloqueia o pipeline.", ""]
    if resultado.bloqueios:
        linhas += ["**Bloqueios:**"] + [f"- {b}" for b in resultado.bloqueios] + [""]
    if resultado.ressalvas:
        linhas += ["**Ressalvas:**"] + [f"- {r}" for r in resultado.ressalvas] + [""]
    if not resultado.bloqueios and not resultado.ressalvas:
        linhas += ["Todos os critérios de saída foram atendidos.", ""]

    crash = "não informado" if entrada.taxa_crash_free is None else f"{entrada.taxa_crash_free:.2%}"
    linhas += [
        "### Métricas avaliadas",
        "",
        "| Métrica | Valor |",
        "|---|---|",
        f"| Bugs críticos abertos | {entrada.criticos_abertos} |",
        "| Bugs altos sem contorno / com contorno | "
        f"{entrada.altos_abertos_sem_contorno} / {entrada.altos_abertos_com_contorno} |",
        f"| Bugs sem triagem | {entrada.bugs_sem_triagem} |",
        "| Cenários críticos (planejados / executados / aprovados) | "
        f"{entrada.cenarios_criticos_planejados} / {entrada.cenarios_criticos_executados} / "
        f"{entrada.cenarios_criticos_aprovados} |",
        "| Testes automatizados (total / falhando / ignorados) | "
        f"{entrada.testes_automatizados_total} / {entrada.testes_automatizados_falhando} / "
        f"{entrada.testes_ignorados} |",
        f"| Flakiness | {entrada.taxa_flakiness:.1%} (limite {gate.limite_flakiness:.0%}) |",
        f"| Sessões sem crash | {crash} |",
        "",
    ]
    if entrada.verificacoes:
        linhas += ["### Verificações", "", "| Verificação | Status | Evidência ou justificativa |", "|---|---|---|"]
        linhas += [
            f"| {md.celula(nome)} | {v.status} | {md.celula(v.detalhe) or '-'} |"
            for nome, v in sorted(entrada.verificacoes.items())
        ]
        linhas.append("")
    if entrada.riscos_aceitos:
        linhas += ["### Riscos aceitos", "", "| Risco | Responsável | Mitigação | Prazo |", "|---|---|---|---|"]
        linhas += [
            f"| {md.celula(r.risco)} | {md.celula(r.responsavel)} | {md.celula(r.mitigacao)} | {r.prazo.isoformat()} |"
            for r in entrada.riscos_aceitos
        ]
        linhas.append("")

    linhas += ["### Origem dos dados", ""]
    if origem is None:
        linhas += ["Dados preenchidos à mão, sem commit, build ou fonte registrados.", ""]
    else:
        integridade = {True: "confere", False: "NÃO confere", None: "sem digest"}[origem.digest_confere]
        linhas += [
            f"- Commit: `{md.linha(origem.commit)}` · Build: `{md.linha(origem.build)}`",
            f"- Coletado em: {origem.coletado_em.isoformat(timespec='seconds')}",
            f"- Fontes: {', '.join(md.linha(f) for f in origem.fontes)}",
            f"- Informado por pessoas: {', '.join(md.linha(c) for c in origem.campos_manuais) or 'nada'}",
            f"- Integridade (digest): {integridade}",
            "",
        ]
    linhas += [
        f"Avaliado em {resultado.avaliado_em.isoformat(timespec='seconds')} "
        f"com a configuração `{resultado.config.fonte}`.",
        "",
        "_Recomendação do QA. A decisão final é do time e do dono do produto._",
        "",
    ]
    return "\n".join(linhas)
