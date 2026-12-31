"""Configuração por projeto (qa-kit.toml).

Os limites do gate são decisão do time, não do código. Ficam em um arquivo versionado,
revisado por quem tem autoridade (veja CODEOWNERS). Chave ou seção desconhecida é erro:
um limite digitado errado não pode virar "limite padrão" em silêncio.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

NOME_PADRAO = "qa-kit.toml"
MODOS = ("bloqueante", "relatorio")


@dataclass(frozen=True)
class ConfigGate:
    # "relatorio" calcula a recomendação real, mas nunca falha o processo (calibração).
    modo: str = "bloqueante"
    limite_flakiness: float = 0.05
    max_testes_ignorados: int = 0
    # True: dados sem origem verificável (commit, build, data, fontes) viram bloqueio.
    exigir_origem: bool = False
    # Dados coletados há mais tempo que isso viram bloqueio. 0 desliga.
    max_idade_horas: int = 0
    # Mínimo de sessões sem crash (ex.: 0.995). 0 desliga.
    min_crash_free: float = 0.0
    verificacoes_obrigatorias: tuple[str, ...] = ()


@dataclass(frozen=True)
class ConfigRisco:
    alto: int = 15
    medio: int = 8


@dataclass(frozen=True)
class ConfigGithub:
    label_bug: str = "bug"
    label_critica: str = "sev:critica"
    label_alta: str = "sev:alta"
    label_media: str = "sev:media"
    label_baixa: str = "sev:baixa"
    label_contorno: str = "contorno-aprovado"


@dataclass(frozen=True)
class Config:
    gate: ConfigGate = field(default_factory=ConfigGate)
    risco: ConfigRisco = field(default_factory=ConfigRisco)
    github: ConfigGithub = field(default_factory=ConfigGithub)
    fonte: str = "padrão (sem qa-kit.toml)"


_SECOES: dict[str, type] = {"gate": ConfigGate, "risco": ConfigRisco, "github": ConfigGithub}


def _montar(secao: str, classe: type, valores: Any) -> Any:
    if not isinstance(valores, dict):
        raise ValueError(f"[{secao}] precisa ser uma tabela")
    conhecidos = {f.name: f for f in fields(classe)}
    desconhecidos = set(valores) - set(conhecidos)
    if desconhecidos:
        raise ValueError(f"[{secao}] chaves desconhecidas: {', '.join(sorted(desconhecidos))}")
    padrao = classe()
    pronto: dict[str, Any] = {}
    for nome, valor in valores.items():
        esperado = type(getattr(padrao, nome))
        if esperado is tuple:
            if not isinstance(valor, list) or any(not isinstance(v, str) or not v.strip() for v in valor):
                raise ValueError(f"[{secao}] '{nome}' precisa ser uma lista de textos")
            valor = tuple(v.strip() for v in valor)
        elif esperado is float:
            if isinstance(valor, bool) or not isinstance(valor, (int, float)):
                raise ValueError(f"[{secao}] '{nome}' precisa ser número")
            valor = float(valor)
        elif isinstance(valor, bool) is not (esperado is bool) or not isinstance(valor, esperado):
            raise ValueError(f"[{secao}] '{nome}' precisa ser {esperado.__name__}")
        pronto[nome] = valor
    return classe(**pronto)


def _validar(config: Config) -> None:
    gate, risco = config.gate, config.risco
    if gate.modo not in MODOS:
        raise ValueError(f"[gate] 'modo' deve ser um de: {', '.join(MODOS)}")
    if not 0 <= gate.limite_flakiness <= 1:
        raise ValueError("[gate] 'limite_flakiness' precisa estar entre 0 e 1")
    if not 0 <= gate.min_crash_free <= 1:
        raise ValueError("[gate] 'min_crash_free' precisa estar entre 0 e 1")
    if gate.max_testes_ignorados < 0 or gate.max_idade_horas < 0:
        raise ValueError("[gate] limites não podem ser negativos")
    if len(set(gate.verificacoes_obrigatorias)) != len(gate.verificacoes_obrigatorias):
        raise ValueError("[gate] 'verificacoes_obrigatorias' tem item repetido")
    if not 1 <= risco.medio < risco.alto <= 25:
        raise ValueError("[risco] precisa valer 1 <= medio < alto <= 25")
    if any(not getattr(config.github, f.name).strip() for f in fields(ConfigGithub)):
        raise ValueError("[github] labels não podem ser vazias")


def carregar(caminho: Path | None = None) -> Config:
    """Lê o qa-kit.toml indicado, ou o da pasta atual. Sem arquivo, usa os padrões."""
    if caminho is None:
        caminho = Path(NOME_PADRAO)
        if not caminho.exists():
            return Config()
    elif not caminho.exists():
        raise FileNotFoundError(f"configuração não encontrada: {caminho}")
    try:
        bruto = tomllib.loads(caminho.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as erro:
        raise ValueError(f"{caminho}: TOML inválido: {erro}") from None
    desconhecidas = set(bruto) - set(_SECOES)
    if desconhecidas:
        raise ValueError(f"{caminho}: seções desconhecidas: {', '.join(sorted(desconhecidas))}")
    try:
        partes = {nome: _montar(nome, classe, bruto.get(nome, {})) for nome, classe in _SECOES.items()}
        config = Config(fonte=str(caminho), **partes)
        _validar(config)
    except ValueError as erro:
        raise ValueError(f"{caminho}: {erro}") from None
    return config
