"""Gate de release: transforma métricas em recomendação Go / Go com ressalvas / No-go.

As regras espelham docs/05-criterios-de-release.md. O QA recomenda; quem decide é o time.
Códigos de saída: 0 = Go, 1 = Go com ressalvas, 2 = No-go.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

LIMITE_FLAKINESS = 0.05  # acima de 5% de instabilidade na automação vira ressalva

CAMPOS_INTEIROS = (
    "criticos_abertos",
    "altos_abertos_sem_contorno",
    "altos_abertos_com_contorno",
    "cenarios_criticos_planejados",
    "cenarios_criticos_executados",
    "testes_automatizados_falhando",
    "testes_ignorados",
)
CAMPOS_RISCO_ACEITO = ("risco", "responsavel", "mitigacao", "prazo")

GO = "Go"
RESSALVAS = "Go com ressalvas"
NO_GO = "No-go"
CODIGO_SAIDA = {GO: 0, RESSALVAS: 1, NO_GO: 2}


@dataclass
class Entrada:
    criticos_abertos: int = 0
    altos_abertos_sem_contorno: int = 0
    altos_abertos_com_contorno: int = 0
    cenarios_criticos_planejados: int = 0
    cenarios_criticos_executados: int = 0
    testes_automatizados_falhando: int = 0
    testes_ignorados: int = 0
    taxa_flakiness: float = 0.0
    riscos_aceitos: List[Dict[str, str]] = field(default_factory=list)


@dataclass(frozen=True)
class Resultado:
    recomendacao: str
    bloqueios: List[str]
    ressalvas: List[str]

    @property
    def codigo_saida(self) -> int:
        return CODIGO_SAIDA[self.recomendacao]


def carregar(caminho: Path) -> Entrada:
    with open(caminho, encoding="utf-8") as arquivo:
        try:
            dados = json.load(arquivo)
        except json.JSONDecodeError as erro:
            raise ValueError(f"JSON inválido: {erro}") from None
    return from_dict(dados)


def from_dict(dados: Dict[str, Any]) -> Entrada:
    if not isinstance(dados, dict):
        raise ValueError("o JSON de release precisa ser um objeto")

    permitidos = set(CAMPOS_INTEIROS) | {"taxa_flakiness", "riscos_aceitos"}
    desconhecidos = set(dados) - permitidos
    if desconhecidos:
        raise ValueError(f"campos desconhecidos: {', '.join(sorted(desconhecidos))}")

    valores: Dict[str, Any] = {}
    for campo in CAMPOS_INTEIROS:
        valor = dados.get(campo, 0)
        if not isinstance(valor, int) or isinstance(valor, bool) or valor < 0:
            raise ValueError(f"'{campo}' precisa ser inteiro maior ou igual a zero")
        valores[campo] = valor

    flakiness = dados.get("taxa_flakiness", 0.0)
    if not isinstance(flakiness, (int, float)) or isinstance(flakiness, bool) or not 0 <= flakiness <= 1:
        raise ValueError("'taxa_flakiness' precisa estar entre 0 e 1 (ex.: 0.03 = 3%)")
    valores["taxa_flakiness"] = float(flakiness)

    aceitos = dados.get("riscos_aceitos", [])
    if not isinstance(aceitos, list):
        raise ValueError("'riscos_aceitos' precisa ser uma lista")
    for indice, risco in enumerate(aceitos, start=1):
        if not isinstance(risco, dict):
            raise ValueError(f"risco aceito {indice}: precisa ser um objeto")
        faltando = [c for c in CAMPOS_RISCO_ACEITO if not str(risco.get(c, "")).strip()]
        if faltando:
            raise ValueError(
                f"risco aceito {indice}: faltam {', '.join(faltando)} "
                "(sem responsável, mitigação e prazo não é risco aceito)"
            )
    valores["riscos_aceitos"] = aceitos
    return Entrada(**valores)


def avaliar(entrada: Entrada) -> Resultado:
    bloqueios: List[str] = []
    ressalvas: List[str] = []

    if entrada.criticos_abertos:
        bloqueios.append(f"{entrada.criticos_abertos} bug(s) crítico(s) aberto(s)")
    if entrada.altos_abertos_sem_contorno:
        bloqueios.append(
            f"{entrada.altos_abertos_sem_contorno} bug(s) alto(s) sem contorno aprovado"
        )
    if entrada.cenarios_criticos_executados < entrada.cenarios_criticos_planejados:
        faltam = entrada.cenarios_criticos_planejados - entrada.cenarios_criticos_executados
        bloqueios.append(f"{faltam} cenário(s) crítico(s) planejado(s) não executado(s)")
    if entrada.testes_automatizados_falhando:
        bloqueios.append(f"{entrada.testes_automatizados_falhando} teste(s) automatizado(s) falhando")

    if entrada.altos_abertos_com_contorno:
        ressalvas.append(f"{entrada.altos_abertos_com_contorno} bug(s) alto(s) com contorno")
    if entrada.riscos_aceitos:
        ressalvas.append(f"{len(entrada.riscos_aceitos)} risco(s) aceito(s) pelo time")
    if entrada.taxa_flakiness > LIMITE_FLAKINESS:
        ressalvas.append(
            f"automação instável: {entrada.taxa_flakiness:.1%} (limite {LIMITE_FLAKINESS:.0%})"
        )
    if entrada.testes_ignorados:
        ressalvas.append(f"{entrada.testes_ignorados} teste(s) ignorado(s)")

    if bloqueios:
        recomendacao = NO_GO
    elif ressalvas:
        recomendacao = RESSALVAS
    else:
        recomendacao = GO
    return Resultado(recomendacao=recomendacao, bloqueios=bloqueios, ressalvas=ressalvas)


def para_markdown(resultado: Resultado) -> str:
    linhas = [f"## Recomendação: **{resultado.recomendacao}**", ""]
    if resultado.bloqueios:
        linhas += ["**Bloqueios:**"] + [f"- {b}" for b in resultado.bloqueios] + [""]
    if resultado.ressalvas:
        linhas += ["**Ressalvas:**"] + [f"- {r}" for r in resultado.ressalvas] + [""]
    if not resultado.bloqueios and not resultado.ressalvas:
        linhas += ["Todos os critérios de saída foram atendidos.", ""]
    linhas += ["_Recomendação do QA. A decisão final é do time e do dono do produto._", ""]
    return "\n".join(linhas)
