"""Guarda de dados sensíveis: barra segredo e dado pessoal antes de entrar no repositório.

Padrões precisos de propósito (pouco falso positivo). Para liberar uma linha que é
comprovadamente falso alarme, termine-a com o marcador 'qa-kit: permitir'.
Na dúvida, o achado continua bloqueando.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

MARCADOR = "qa-kit: permitir"
TAMANHO_MAXIMO = 2_000_000

PASTAS_PROIBIDAS = ("dados-reais",)
NOMES_PROIBIDOS = (".env",)
SUFIXOS_PROIBIDOS = (".secret", ".pem", ".p12", ".keystore", ".jks", ".mobileprovision")

PADROES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("token do GitHub", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,})")),
    ("chave de acesso AWS", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("chave privada", re.compile(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----")),
    ("token do Slack", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("chave de API do Google", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("token JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
)
_CPF = re.compile(r"(?<!\d)(\d{3})\.(\d{3})\.(\d{3})-(\d{2})(?!\d)")


@dataclass(frozen=True)
class Achado:
    arquivo: str
    linha: int
    tipo: str

    def __str__(self) -> str:
        local = f"{self.arquivo}:{self.linha}" if self.linha else self.arquivo
        return f"{local}: {self.tipo}"


def cpf_valido(digitos: str) -> bool:
    if len(digitos) != 11 or len(set(digitos)) == 1:
        return False
    for tamanho in (9, 10):
        soma = sum(int(d) * peso for d, peso in zip(digitos[:tamanho], range(tamanho + 1, 1, -1), strict=True))
        if (soma * 10 % 11) % 10 != int(digitos[tamanho]):
            return False
    return True


def verificar_caminho(caminho: str) -> str | None:
    partes = PurePosixPath(caminho.replace("\\", "/")).parts
    nome = partes[-1] if partes else ""
    if any(p in PASTAS_PROIBIDAS for p in partes[:-1]):
        return "arquivo dentro de pasta de dados reais"
    if nome in NOMES_PROIBIDOS or (nome.startswith(".env.") and not nome.endswith((".example", ".exemplo"))):
        return "arquivo de ambiente com segredos"
    if nome.endswith(SUFIXOS_PROIBIDOS):
        return "arquivo de credencial ou certificado"
    return None


def verificar_texto(texto: str, arquivo: str = "<texto>") -> list[Achado]:
    achados = []
    for numero, linha in enumerate(texto.splitlines(), start=1):
        if MARCADOR in linha:
            continue
        for tipo, padrao in PADROES:
            if padrao.search(linha):
                achados.append(Achado(arquivo, numero, tipo))
        if any(cpf_valido("".join(m.groups())) for m in _CPF.finditer(linha)):
            achados.append(Achado(arquivo, numero, "CPF com dígitos válidos (use dado fictício inválido ou mascarado)"))
    return achados


def verificar_arquivos(caminhos: list[Path]) -> list[Achado]:
    achados: list[Achado] = []
    for caminho in caminhos:
        motivo = verificar_caminho(str(caminho))
        if motivo:
            achados.append(Achado(str(caminho), 0, motivo))
            continue
        if not caminho.is_file() or caminho.stat().st_size > TAMANHO_MAXIMO:
            continue
        bruto = caminho.read_bytes()
        if b"\0" in bruto[:8192]:
            continue
        achados += verificar_texto(bruto.decode("utf-8", errors="replace"), str(caminho))
    return achados
