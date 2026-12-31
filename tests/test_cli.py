import json
from pathlib import Path

import pytest

from qa_kit import modelos
from qa_kit.cli import main

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"


@pytest.mark.parametrize("tipo", sorted(modelos.TIPOS))
def test_novo_cria_todos_os_tipos_de_documento(tmp_path, tipo):
    destino = tmp_path / f"{tipo}.md"
    assert main(["novo", tipo, "-o", str(destino)]) == 0
    assert destino.read_text(encoding="utf-8").startswith("# ")


def test_novo_usa_nome_padrao_na_pasta_atual(tmp_path):
    assert main(["novo", "plano"]) == 0
    assert "Plano de teste" in (tmp_path / "plano.md").read_text(encoding="utf-8")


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


def test_todo_template_do_pacote_tem_um_tipo():
    arquivos = {p.name for p in (ROOT / "qa_kit" / "templates").glob("*.md")}
    assert arquivos == set(modelos.TIPOS.values())


def test_bug_de_exemplo_valida_e_gera_markdown(tmp_path):
    saida = tmp_path / "bug.md"
    assert main(["bug", str(EXAMPLES / "bug.json"), "-o", str(saida)]) == 0
    assert saida.read_text(encoding="utf-8").startswith("# Bug:")


def test_bug_no_stdout_e_modo_validar(capsys):
    assert main(["bug", str(EXAMPLES / "bug.json")]) == 0
    assert capsys.readouterr().out.startswith("# Bug:")
    assert main(["bug", str(EXAMPLES / "bug.json"), "--validar"]) == 0
    assert "Bug válido" in capsys.readouterr().out


def test_bug_invalido_retorna_64(tmp_path):
    arquivo = tmp_path / "bug.json"
    arquivo.write_text('{"titulo": "", "severidade": "x"}', encoding="utf-8")
    assert main(["bug", str(arquivo), "--validar"]) == 64


def test_bug_com_json_quebrado_retorna_64(tmp_path):
    arquivo = tmp_path / "bug.json"
    arquivo.write_text("{não é json", encoding="utf-8")
    assert main(["bug", str(arquivo), "--validar"]) == 64


def test_bug_conferir_evidencias_exige_arquivo_local(tmp_path, capsys):
    dados = json.loads((EXAMPLES / "bug.json").read_text(encoding="utf-8"))
    dados["evidencias"] = ["evidencias/video.mp4", "https://exemplo.invalid/log"]
    arquivo = tmp_path / "bug.json"
    arquivo.write_text(json.dumps(dados), encoding="utf-8")
    assert main(["bug", str(arquivo), "--validar", "--conferir-evidencias"]) == 64
    assert "evidência não encontrada: evidencias/video.mp4" in capsys.readouterr().err
    (tmp_path / "evidencias").mkdir()
    (tmp_path / "evidencias" / "video.mp4").write_bytes(b"x")
    assert main(["bug", str(arquivo), "--validar", "--conferir-evidencias"]) == 0


def test_risco_gera_tabela(tmp_path):
    saida = tmp_path / "risco.md"
    assert main(["risco", str(EXAMPLES / "riscos.csv"), "-o", str(saida)]) == 0
    assert "Checkout / pagamento" in saida.read_text(encoding="utf-8")


def test_risco_usa_faixas_da_configuracao(tmp_path, capsys):
    (tmp_path / "qa-kit.toml").write_text("[risco]\nalto = 20\nmedio = 10\n", encoding="utf-8")
    assert main(["risco", str(EXAMPLES / "riscos.csv")]) == 0
    assert "| Cadastro de cliente | 4 | 4 | 16 | Médio |" in capsys.readouterr().out


def _release(tmp_path, **mudancas):
    dados = {
        "criticos_abertos": 0,
        "altos_abertos_sem_contorno": 0,
        "altos_abertos_com_contorno": 0,
        "cenarios_criticos_planejados": 5,
        "cenarios_criticos_executados": 5,
        "cenarios_criticos_aprovados": 5,
        "testes_automatizados_total": 20,
        "testes_automatizados_falhando": 0,
        "testes_ignorados": 0,
        "taxa_flakiness": 0.0,
        **mudancas,
    }
    arquivo = tmp_path / "release.json"
    arquivo.write_text(json.dumps(dados), encoding="utf-8")
    return str(arquivo)


def _coletar(tmp_path, *extras):
    complemento = tmp_path / "bugs.json"
    complemento.write_text(
        '{"criticos_abertos": 0, "altos_abertos_sem_contorno": 0, "altos_abertos_com_contorno": 0}', encoding="utf-8"
    )
    saida = tmp_path / "coletado.json"
    argumentos = ["coletar", "--junit", str(EXAMPLES / "junit-exemplo.xml"), "--criticos"]
    argumentos += [str(EXAMPLES / "cenarios-criticos.txt"), "--complemento", str(complemento)]
    codigo = main([*argumentos, "--commit", "abc1234", "--build", "9", "-o", str(saida), *extras])
    return codigo, saida


def test_release_codigos_de_saida(tmp_path):
    # Dados digitados à mão nunca são Go limpo: sempre carregam a ressalva de origem.
    assert main(["release", _release(tmp_path)]) == 1
    assert main(["release", _release(tmp_path, criticos_abertos=1)]) == 2
    assert main(["release", str(EXAMPLES / "release.json")]) == 1


def test_json_vazio_nao_e_go(tmp_path):
    vazio = tmp_path / "vazio.json"
    vazio.write_text("{}", encoding="utf-8")
    assert main(["release", str(vazio)]) == 64


def test_coletar_e_avaliar_de_ponta_a_ponta(tmp_path, capsys):
    codigo, coletado = _coletar(tmp_path)
    assert codigo == 0
    # O exemplo tem 1 teste ignorado: ressalva. Com o limite ajustado na configuração, Go.
    assert main(["release", str(coletado)]) == 1
    cfg = tmp_path / "cfg.toml"
    cfg.write_text("[gate]\nexigir_origem = true\nmax_testes_ignorados = 1\nmax_idade_horas = 1\n", encoding="utf-8")
    capsys.readouterr()
    assert main(["--config", str(cfg), "release", str(coletado), "--formato", "json"]) == 0
    saida = json.loads(capsys.readouterr().out)
    assert saida["recomendacao"] == "Go"
    assert saida["commit"] == "abc1234"


def test_editar_o_arquivo_coletado_vira_no_go(tmp_path):
    _, coletado = _coletar(tmp_path)
    dados = json.loads(coletado.read_text(encoding="utf-8"))
    dados["testes_ignorados"] = 0
    coletado.write_text(json.dumps(dados), encoding="utf-8")
    assert main(["release", str(coletado)]) == 2


def test_coletar_sem_junit_encontrado_retorna_64(tmp_path):
    assert main(["coletar", "--junit", str(tmp_path / "*.xml"), "--commit", "a", "--build", "1"]) == 64


def test_modo_relatorio_sai_com_zero_e_avisa(tmp_path, capsys):
    (tmp_path / "qa-kit.toml").write_text('[gate]\nmodo = "relatorio"\n', encoding="utf-8")
    assert main(["release", _release(tmp_path, criticos_abertos=1)]) == 0
    saida = capsys.readouterr()
    assert "**No-go**" in saida.out
    assert "recomendação real é 'No-go'" in saida.err


def test_historico_e_tendencia(tmp_path, capsys):
    historico = tmp_path / "h.jsonl"
    assert main(["release", _release(tmp_path), "--historico", str(historico)]) == 1
    assert main(["release", _release(tmp_path, criticos_abertos=1), "--historico", str(historico)]) == 2
    capsys.readouterr()
    assert main(["tendencia", str(historico)]) == 0
    assert "No-go em 1 de 2" in capsys.readouterr().out


def test_configuracao_invalida_retorna_64(tmp_path):
    (tmp_path / "qa-kit.toml").write_text("[gate]\nlimite = 1\n", encoding="utf-8")
    assert main(["release", _release(tmp_path)]) == 64
    assert main(["--config", str(tmp_path / "nao-existe.toml"), "release", _release(tmp_path)]) == 64


def test_arquivo_inexistente_retorna_64(tmp_path):
    assert main(["release", str(tmp_path / "nao-existe.json")]) == 64


def test_validar_aceita_todos_os_exemplos():
    arquivos = [str(p) for p in EXAMPLES.iterdir() if p.suffix in (".json", ".csv", ".toml")]
    assert len(arquivos) == 5
    assert main(["validar", *arquivos]) == 0


def test_validar_aponta_cada_arquivo_invalido(tmp_path, capsys):
    bug = tmp_path / "bug.json"
    bug.write_text('{"titulo": "x"}', encoding="utf-8")
    release = tmp_path / "release.json"
    release.write_text('{"criticos_abertos": 0, "taxa_flakiness": 0}', encoding="utf-8")
    quebrado = tmp_path / "x.json"
    quebrado.write_text("{", encoding="utf-8")
    assert main(["validar", str(bug), str(release), str(quebrado), str(EXAMPLES / "bug.json")]) == 64
    erros = capsys.readouterr().err
    assert erros.count("erro: ") == 3


def test_guarda_bloqueia_segredo_com_codigo_3(tmp_path, capsys):
    limpo = tmp_path / "nota.md"
    limpo.write_text("nada sensível aqui", encoding="utf-8")
    assert main(["guarda", str(limpo)]) == 0
    sujo = tmp_path / "bug.md"
    sujo.write_text("header: Bearer " + "ghp_" + "Z9" * 20, encoding="utf-8")
    assert main(["guarda", str(limpo), str(sujo)]) == 3
    assert "token do GitHub" in capsys.readouterr().err


def test_versao(capsys):
    with pytest.raises(SystemExit) as saida:
        main(["--version"])
    assert saida.value.code == 0
    assert "qa-kit 0.2.0" in capsys.readouterr().out
