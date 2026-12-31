"""Guard rail para o Claude Code neste repositório (hook PreToolUse).

O que a IA não faz aqui, por regra de processo (docs/06-ia-no-qa.md):
  - ler ou escrever dados reais e arquivos de segredo;
  - pular os hooks de qualidade;
  - mudar a régua do gate (qa-kit.toml, CODEOWNERS, manifesto de cenários críticos)
    sem uma pessoa confirmar.

Entrada: JSON do Claude Code no stdin. Saída 2 = bloqueia e explica; JSON com "ask" = pede confirmação.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import PurePosixPath

PASTAS_PROIBIDAS = {"dados-reais"}
SUFIXOS_PROIBIDOS = (".secret", ".pem", ".p12", ".keystore", ".jks", ".mobileprovision")
REGUA_DO_GATE = {"qa-kit.toml", "CODEOWNERS", "cenarios-criticos.txt"}
COMANDOS_PROIBIDOS = (
    (r"--no-verify\b", "pular os hooks de qualidade (--no-verify)"),
    (r"\bgit\s+commit\b[^|;&]*\s-[a-mo-zA-Z]*n[a-zA-Z]*\b", "pular os hooks de qualidade (git commit -n)"),
    (r"\bpre-commit\s+uninstall\b", "desinstalar os hooks de qualidade"),
    (r"core\.hooksPath", "redirecionar os hooks do git"),
    (r"\bgit\s+push\b[^|;&]*(--force(?!-with-lease)|\s-f\b)", "forçar push sem --force-with-lease"),
    (r"dados-reais[\\/]", "acessar a pasta de dados reais"),
)


def caminho_sensivel(caminho: str) -> str | None:
    partes = PurePosixPath(caminho.replace("\\", "/")).parts
    nome = partes[-1] if partes else ""
    if PASTAS_PROIBIDAS & set(partes):
        return "pasta de dados reais"
    if nome == ".env" or (nome.startswith(".env.") and not nome.endswith((".example", ".exemplo"))):
        return "arquivo de ambiente com segredos"
    if nome.endswith(SUFIXOS_PROIBIDOS):
        return "arquivo de credencial"
    return None


def decidir(evento: dict) -> tuple[str, str]:
    """Devolve ("allow" | "ask" | "deny", motivo)."""
    ferramenta = evento.get("tool_name", "")
    entrada = evento.get("tool_input") or {}
    if ferramenta == "Bash":
        comando = str(entrada.get("command", ""))
        for padrao, motivo in COMANDOS_PROIBIDOS:
            if re.search(padrao, comando):
                return (
                    "deny",
                    f"Bloqueado pelo guard rail do qa-kit: {motivo}. Peça a uma pessoa se for mesmo necessário.",
                )
        return "allow", ""
    caminho = str(entrada.get("file_path") or entrada.get("notebook_path") or "")
    if not caminho:
        return "allow", ""
    motivo = caminho_sensivel(caminho)
    if motivo:
        return (
            "deny",
            f"Bloqueado pelo guard rail do qa-kit: {motivo} ({caminho}). A IA não lê nem escreve esses dados.",
        )
    nome = PurePosixPath(caminho.replace("\\", "/")).name
    if ferramenta != "Read" and nome in REGUA_DO_GATE:
        return "ask", f"{nome} define a régua do gate de release. Mudança de limite é decisão do time, não da IA."
    return "allow", ""


def main() -> int:
    try:
        evento = json.load(sys.stdin)
    except json.JSONDecodeError:
        print("guard rail do qa-kit: entrada do hook ilegível; bloqueando por segurança", file=sys.stderr)
        return 2
    decisao, motivo = decidir(evento)
    if decisao == "deny":
        print(motivo, file=sys.stderr)
        return 2
    if decisao == "ask":
        resposta = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "ask",
                "permissionDecisionReason": motivo,
            }
        }
        print(json.dumps(resposta, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
