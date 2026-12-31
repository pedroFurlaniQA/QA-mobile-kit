"""Testa o guard rail do Claude Code (.claude/hooks/guarda_ia.py)."""

import importlib.util
import io
import json
from pathlib import Path

import pytest

CAMINHO = Path(__file__).resolve().parent.parent / ".claude" / "hooks" / "guarda_ia.py"
especificacao = importlib.util.spec_from_file_location("guarda_ia", CAMINHO)
assert especificacao and especificacao.loader
guarda_ia = importlib.util.module_from_spec(especificacao)
especificacao.loader.exec_module(guarda_ia)


def _arquivo(ferramenta, caminho):
    return guarda_ia.decidir({"tool_name": ferramenta, "tool_input": {"file_path": caminho}})[0]


def _bash(comando):
    return guarda_ia.decidir({"tool_name": "Bash", "tool_input": {"command": comando}})[0]


@pytest.mark.parametrize("ferramenta", ["Read", "Edit", "Write"])
@pytest.mark.parametrize(
    "caminho", ["dados-reais/clientes.csv", "C:\\app\\dados-reais\\x.json", ".env", "certs/app.keystore"]
)
def test_ia_nao_le_nem_escreve_dados_sensiveis(ferramenta, caminho):
    assert _arquivo(ferramenta, caminho) == "deny"


@pytest.mark.parametrize("caminho", ["qa-kit.toml", ".github/CODEOWNERS", "C:\\repo\\cenarios-criticos.txt"])
def test_mudar_a_regua_do_gate_pede_confirmacao_humana(caminho):
    assert _arquivo("Edit", caminho) == "ask"
    assert _arquivo("Read", caminho) == "allow"


@pytest.mark.parametrize(
    "caminho", ["qa_kit/release.py", "examples/qa-kit.toml.md", ".env.example", "docs/01-processo-qa.md"]
)
def test_arquivos_comuns_sao_liberados(caminho):
    assert _arquivo("Edit", caminho) == "allow"


@pytest.mark.parametrize(
    "comando",
    [
        "git commit --no-verify -m x",
        "git commit -nm x",
        "git push --no-verify",
        "pre-commit uninstall",
        "git config core.hooksPath /dev/null",
        "git push --force origin main",
        "git push -f",
        "cat dados-reais/clientes.csv",
    ],
)
def test_comandos_que_furam_os_gates_sao_bloqueados(comando):
    assert _bash(comando) == "deny"


@pytest.mark.parametrize(
    "comando",
    [
        "git commit -m 'ajusta gate'",
        "git push --force-with-lease",
        "python -m pytest -q",
        "git status -sb",
        "git commit -am x",
    ],
)
def test_comandos_normais_sao_liberados(comando):
    assert _bash(comando) == "allow"


def _executar(monkeypatch, capsys, entrada):
    monkeypatch.setattr("sys.stdin", io.StringIO(entrada))
    codigo = guarda_ia.main()
    return codigo, capsys.readouterr()


def test_protocolo_do_hook(monkeypatch, capsys):
    codigo, saida = _executar(
        monkeypatch, capsys, json.dumps({"tool_name": "Write", "tool_input": {"file_path": ".env"}})
    )
    assert codigo == 2 and "Bloqueado" in saida.err

    evento = {"tool_name": "Edit", "tool_input": {"file_path": "qa-kit.toml"}}
    codigo, saida = _executar(monkeypatch, capsys, json.dumps(evento))
    assert codigo == 0
    assert json.loads(saida.out)["hookSpecificOutput"]["permissionDecision"] == "ask"

    codigo, saida = _executar(monkeypatch, capsys, json.dumps({"tool_name": "Glob", "tool_input": {}}))
    assert (codigo, saida.out) == (0, "")

    codigo, _ = _executar(monkeypatch, capsys, "isto não é json")
    assert codigo == 2
