from datetime import UTC, datetime
from pathlib import Path

import pytest

from qa_kit import coleta, release
from qa_kit.config import Config, ConfigGithub

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
AGORA = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
BUGS_ZERO = {
    "criticos_abertos": 0,
    "altos_abertos_sem_contorno": 0,
    "altos_abertos_com_contorno": 0,
    "bugs_sem_triagem": 0,
}


def _junit(tmp_path, nome, casos):
    corpo = "".join(
        f'<testcase classname="{classe}" name="{teste}">{filho}</testcase>' for classe, teste, filho in casos
    )
    arquivo = tmp_path / nome
    arquivo.write_text(f"<testsuites><testsuite>{corpo}</testsuite></testsuites>", encoding="utf-8")
    return arquivo


def _resumo(tmp_path, casos):
    return coleta.ler_junit([_junit(tmp_path, "r.xml", casos)])


# --- JUnit ----------------------------------------------------------------


def test_junit_conta_passou_falhou_e_ignorado(tmp_path):
    resumo = _resumo(
        tmp_path,
        [
            ("a.T", "ok", ""),
            ("a.T", "falha", "<failure/>"),
            ("a.T", "erro", "<error/>"),
            ("a.T", "pulado", "<skipped/>"),
        ],
    )
    assert (resumo.executados, resumo.falhando, resumo.ignorados) == (3, 2, 1)
    assert resumo.taxa_flakiness == 0.0


def test_reexecucao_que_passa_depois_de_falhar_e_instavel_nao_falha(tmp_path):
    primeiro = _junit(tmp_path, "run1.xml", [("a.T", "x", "<failure/>"), ("a.T", "y", "")])
    segundo = _junit(tmp_path, "run2.xml", [("a.T", "x", ""), ("a.T", "y", "")])
    resumo = coleta.ler_junit([primeiro, segundo])
    assert resumo.resultados["a.T::x"] == coleta.INSTAVEL
    assert resumo.falhando == 0
    assert resumo.taxa_flakiness == 0.5


def test_falha_em_todas_as_reexecucoes_continua_falha(tmp_path):
    arquivos = [_junit(tmp_path, f"run{n}.xml", [("a.T", "x", "<failure/>")]) for n in (1, 2)]
    assert coleta.ler_junit(arquivos).falhando == 1


def test_marcador_flaky_do_surefire_conta_como_instavel(tmp_path):
    resumo = _resumo(tmp_path, [("a.T", "x", "<flakyFailure/>"), ("a.T", "y", "")])
    assert resumo.taxa_flakiness == 0.5


def test_junit_com_raiz_testsuite_e_aceito(tmp_path):
    arquivo = tmp_path / "r.xml"
    arquivo.write_text('<testsuite><testcase classname="a" name="b"/></testsuite>', encoding="utf-8")
    assert coleta.ler_junit([arquivo]).executados == 1


@pytest.mark.parametrize(
    "conteudo, trecho",
    [("<testsuites>", "XML inválido"), ("<html/>", "não parece JUnit"), ("<testsuites/>", "nenhum caso de teste")],
)
def test_junit_invalido_e_rejeitado(tmp_path, conteudo, trecho):
    arquivo = tmp_path / "r.xml"
    arquivo.write_text(conteudo, encoding="utf-8")
    with pytest.raises(ValueError, match=trecho):
        coleta.ler_junit([arquivo])


def test_glob_sem_arquivo_e_erro_e_nao_lista_vazia(tmp_path):
    with pytest.raises(FileNotFoundError, match="a suíte rodou"):
        coleta.expandir([str(tmp_path / "*.xml")])


def test_glob_expande_e_remove_duplicados(tmp_path):
    _junit(tmp_path, "a.xml", [("a", "b", "")])
    _junit(tmp_path, "b.xml", [("a", "c", "")])
    assert len(coleta.expandir([str(tmp_path / "*.xml"), str(tmp_path / "a.xml")])) == 2


# --- Cenários críticos ----------------------------------------------------


def test_cenarios_criticos_planejado_executado_aprovado(tmp_path):
    resumo = _resumo(tmp_path, [("c.T", "ok", ""), ("c.T", "falha", "<failure/>"), ("c.T", "pulado", "<skipped/>")])
    ids = ["c.T::ok", "c.T::falha", "c.T::pulado", "c.T::apagado"]
    assert coleta.cenarios_criticos(ids, resumo) == {
        "cenarios_criticos_planejados": 4,
        "cenarios_criticos_executados": 2,
        "cenarios_criticos_aprovados": 1,
    }


def test_manifesto_ignora_comentarios_e_rejeita_repetido_ou_vazio(tmp_path):
    manifesto = tmp_path / "criticos.txt"
    manifesto.write_text("# comentário\n\na::b\n  c::d  \n", encoding="utf-8")
    assert coleta.ler_criticos(manifesto) == ["a::b", "c::d"]
    manifesto.write_text("a::b\na::b\n", encoding="utf-8")
    with pytest.raises(ValueError, match="repetido"):
        coleta.ler_criticos(manifesto)
    manifesto.write_text("# só comentário\n", encoding="utf-8")
    with pytest.raises(ValueError, match="vazio"):
        coleta.ler_criticos(manifesto)


# --- GitHub ---------------------------------------------------------------


def _issue(*labels, pr=False):
    issue = {"labels": [{"name": nome} for nome in labels]}
    if pr:
        issue["pull_request"] = {}
    return issue


def _api(paginas):
    chamadas = []

    def buscar(url, cabecalhos):
        chamadas.append((url, cabecalhos))
        return paginas[len(chamadas) - 1]

    return buscar, chamadas


def test_github_conta_bugs_por_severidade():
    buscar, chamadas = _api(
        [
            [
                _issue("bug", "sev:critica"),
                _issue("bug", "SEV:ALTA"),
                _issue("bug", "sev:alta", "contorno-aprovado"),
                _issue("bug", "sev:media"),
                _issue("bug", "sev:critica", pr=True),
            ]
        ]
    )
    contagem = coleta.contar_bugs_github("dono/app", ConfigGithub(), "segredo", buscar)
    assert contagem == {
        "criticos_abertos": 1,
        "altos_abertos_sem_contorno": 1,
        "altos_abertos_com_contorno": 1,
        "bugs_sem_triagem": 0,
    }
    url, cabecalhos = chamadas[0]
    assert url.startswith("https://api.github.com/repos/dono/app/issues?state=open&labels=bug")
    assert cabecalhos["Authorization"] == "Bearer segredo"


def test_bug_sem_severidade_conta_como_sem_triagem():
    buscar, _ = _api([[_issue("bug"), _issue("bug", "ui")]])
    assert coleta.contar_bugs_github("dono/app", ConfigGithub(), None, buscar)["bugs_sem_triagem"] == 2


def test_github_pagina_ate_acabar():
    buscar, chamadas = _api([[_issue("bug", "sev:critica")] * 100, [_issue("bug", "sev:critica")] * 3])
    assert coleta.contar_bugs_github("dono/app", ConfigGithub(), None, buscar)["criticos_abertos"] == 103
    assert len(chamadas) == 2
    assert "Authorization" not in chamadas[0][1]


def test_github_usa_labels_da_configuracao():
    labels = ConfigGithub(label_bug="tipo: defeito", label_critica="P0")
    buscar, chamadas = _api([[_issue("tipo: defeito", "p0")]])
    assert coleta.contar_bugs_github("dono/app", labels, None, buscar)["criticos_abertos"] == 1
    assert "labels=tipo%3A%20defeito" in chamadas[0][0]


@pytest.mark.parametrize("repositorio", ["app", "dono/app/extra", "dono/app?x=1", "../etc"])
def test_github_rejeita_repositorio_mal_formado(repositorio):
    with pytest.raises(ValueError, match="repositório inválido"):
        coleta.contar_bugs_github(repositorio, ConfigGithub(), None, _api([[]])[0])


def test_github_recusa_api_sem_https():
    with pytest.raises(ValueError, match="https"):
        coleta.contar_bugs_github("dono/app", ConfigGithub(), "t", _api([[]])[0], api="http://interno")


def test_github_rejeita_resposta_inesperada():
    with pytest.raises(ValueError, match="inesperada"):
        coleta.contar_bugs_github("dono/app", ConfigGithub(), None, _api([{"message": "erro"}])[0])


# --- Montagem -------------------------------------------------------------


def _montar(tmp_path, **opcoes):
    base = {
        "junit": _resumo(tmp_path, [("c.T", "ok", ""), ("c.T", "outro", "")]),
        "commit": "abc1234",
        "build": "77",
        "fonte_junit": "junit: 1 arquivo(s)",
        "criticos": ["c.T::ok"],
        "bugs": dict(BUGS_ZERO),
        "fonte_bugs": "github: dono/app",
        "agora": AGORA,
    }
    base.update(opcoes)
    return coleta.montar(**base)


def test_montagem_gera_dados_validos_com_origem_e_digest(tmp_path):
    dados = _montar(tmp_path)
    assert dados["testes_automatizados_total"] == 2
    assert dados["origem"]["fontes"] == ["junit: 1 arquivo(s)", "github: dono/app"]
    assert dados["origem"]["digest"] == release.calcular_digest(dados)
    assert release.avaliar(release.from_dict(dados), agora=AGORA).recomendacao == release.GO


def test_coletor_nao_preenche_zero_por_omissao(tmp_path):
    with pytest.raises(ValueError, match="contagem de bugs ausente"):
        _montar(tmp_path, bugs=None)
    with pytest.raises(ValueError, match="sem cenários críticos"):
        _montar(tmp_path, criticos=None)


def test_complemento_soma_cenarios_manuais_e_registra_o_que_e_humano(tmp_path):
    complemento = {
        "cenarios_criticos_planejados": 3,
        "cenarios_criticos_executados": 3,
        "cenarios_criticos_aprovados": 2,
        "verificacoes": {"seguranca": {"status": "ok", "evidencia": "relatório"}},
    }
    dados = _montar(tmp_path, complemento=complemento, fonte_complemento="complemento humano: c.json")
    assert (dados["cenarios_criticos_planejados"], dados["cenarios_criticos_aprovados"]) == (4, 3)
    assert dados["origem"]["campos_manuais"] == [
        "cenarios_criticos_aprovados",
        "cenarios_criticos_executados",
        "cenarios_criticos_planejados",
        "verificacoes",
    ]
    assert "complemento humano: c.json" in dados["origem"]["fontes"]


def test_bugs_do_complemento_valem_quando_nao_ha_tracker(tmp_path):
    complemento = {"criticos_abertos": 1, "altos_abertos_sem_contorno": 0, "altos_abertos_com_contorno": 0}
    dados = _montar(tmp_path, bugs=None, complemento=complemento)
    assert dados["criticos_abertos"] == 1
    assert "criticos_abertos" in dados["origem"]["campos_manuais"]


def test_complemento_nao_sobrescreve_o_tracker(tmp_path):
    with pytest.raises(ValueError, match="bugs vêm do tracker"):
        _montar(tmp_path, complemento={"criticos_abertos": 0})


def test_cenarios_manuais_incompletos_ou_invalidos_sao_rejeitados(tmp_path):
    with pytest.raises(ValueError, match="três campos"):
        _montar(tmp_path, complemento={"cenarios_criticos_planejados": 3})
    invalido = {
        "cenarios_criticos_planejados": "3",
        "cenarios_criticos_executados": 3,
        "cenarios_criticos_aprovados": 3,
    }
    with pytest.raises(ValueError, match="inteiro"):
        _montar(tmp_path, complemento=invalido)


def test_complemento_invalido_falha_na_coleta_e_nao_so_no_gate(tmp_path):
    with pytest.raises(ValueError, match="evidencia"):
        _montar(tmp_path, complemento={"verificacoes": {"seguranca": {"status": "ok"}}})


def test_complemento_nao_aceita_resultado_de_teste_automatizado(tmp_path):
    arquivo = tmp_path / "c.json"
    arquivo.write_text('{"testes_automatizados_falhando": 0}', encoding="utf-8")
    with pytest.raises(ValueError, match="nunca digitado"):
        coleta.ler_complemento(arquivo)
    arquivo.write_text("[1]", encoding="utf-8")
    with pytest.raises(ValueError, match="objeto"):
        coleta.ler_complemento(arquivo)
    arquivo.write_text("{", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON inválido"):
        coleta.ler_complemento(arquivo)


# --- Coleta de ponta a ponta ----------------------------------------------


def test_coletar_exige_bugs_e_identificacao_da_build():
    argumentos = {
        "padroes_junit": [str(EXAMPLES / "junit-exemplo.xml")],
        "config": Config(),
        "criticos": EXAMPLES / "cenarios-criticos.txt",
    }
    with pytest.raises(ValueError, match="--commit e --build"):
        coleta.coletar(commit=None, build=None, ambiente={}, **argumentos)
    with pytest.raises(ValueError, match="contagem de bugs ausente"):
        coleta.coletar(commit=None, build=None, ambiente={"GITHUB_SHA": "abc", "GITHUB_RUN_ID": "1"}, **argumentos)


def test_coletar_le_commit_e_build_do_ambiente_e_soma_o_complemento(tmp_path):
    complemento = tmp_path / "complemento.json"
    complemento.write_text(
        '{"criticos_abertos": 0, "altos_abertos_sem_contorno": 0, "altos_abertos_com_contorno": 1}', encoding="utf-8"
    )
    dados = coleta.coletar(
        padroes_junit=[str(EXAMPLES / "junit-exemplo.xml")],
        config=Config(),
        commit=None,
        build=None,
        criticos=EXAMPLES / "cenarios-criticos.txt",
        complemento=complemento,
        ambiente={"GITHUB_SHA": "abc1234", "GITHUB_RUN_ID": "88"},
    )
    assert (dados["origem"]["commit"], dados["origem"]["build"]) == ("abc1234", "88")
    assert dados["cenarios_criticos_planejados"] == 3
    assert dados["testes_ignorados"] == 1
    assert dados["altos_abertos_com_contorno"] == 1
