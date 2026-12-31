from pathlib import Path

from qa_kit.cli import main

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"


def test_novo_cria_arquivo_a_partir_do_template(tmp_path):
    destino = tmp_path / "plano.md"
    assert main(["novo", "plano", "-o", str(destino)]) == 0
    assert "Plano de teste" in destino.read_text(encoding="utf-8")


def test_novo_nao_sobrescreve_sem_force(tmp_path):
    destino = tmp_path / "plano.md"
    destino.write_text("original", encoding="utf-8")
    assert main(["novo", "plano", "-o", str(destino)]) == 64
    assert destino.read_text(encoding="utf-8") == "original"


def test_novo_sobrescreve_com_force(tmp_path):
    destino = tmp_path / "plano.md"
    destino.write_text("original", encoding="utf-8")
    assert main(["novo", "plano", "-o", str(destino), "--force"]) == 0
    assert "Plano de teste" in destino.read_text(encoding="utf-8")


def test_bug_de_exemplo_valida_e_gera_markdown(tmp_path):
    saida = tmp_path / "bug.md"
    assert main(["bug", str(EXAMPLES / "bug.json"), "-o", str(saida)]) == 0
    assert saida.read_text(encoding="utf-8").startswith("# Bug:")


def test_bug_invalido_retorna_64(tmp_path):
    arquivo = tmp_path / "bug.json"
    arquivo.write_text('{"titulo": "", "severidade": "x"}', encoding="utf-8")
    assert main(["bug", str(arquivo), "--validar"]) == 64


def test_bug_com_json_quebrado_retorna_64(tmp_path):
    arquivo = tmp_path / "bug.json"
    arquivo.write_text("{não é json", encoding="utf-8")
    assert main(["bug", str(arquivo), "--validar"]) == 64


def test_risco_gera_tabela(tmp_path):
    saida = tmp_path / "risco.md"
    assert main(["risco", str(EXAMPLES / "riscos.csv"), "-o", str(saida)]) == 0
    assert "Checkout / pagamento" in saida.read_text(encoding="utf-8")


def test_release_codigos_de_saida(tmp_path):
    ok = tmp_path / "ok.json"
    ok.write_text('{"cenarios_criticos_planejados": 5, "cenarios_criticos_executados": 5}', encoding="utf-8")
    assert main(["release", str(ok)]) == 0

    no_go = tmp_path / "nogo.json"
    no_go.write_text('{"criticos_abertos": 1}', encoding="utf-8")
    assert main(["release", str(no_go)]) == 2

    exemplo = EXAMPLES / "release.json"
    assert main(["release", str(exemplo)]) == 1


def test_arquivo_inexistente_retorna_64(tmp_path):
    assert main(["release", str(tmp_path / "nao-existe.json")]) == 64
