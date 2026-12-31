import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from qa_kit import release
from qa_kit.config import Config, ConfigGate
from qa_kit.release import avaliar, calcular_digest, from_dict

AGORA = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
EXEMPLO = Path(__file__).resolve().parent.parent / "examples" / "release.json"


def _limpo(**mudancas):
    base = {
        "criticos_abertos": 0,
        "altos_abertos_sem_contorno": 0,
        "altos_abertos_com_contorno": 0,
        "cenarios_criticos_planejados": 10,
        "cenarios_criticos_executados": 10,
        "cenarios_criticos_aprovados": 10,
        "testes_automatizados_total": 50,
        "testes_automatizados_falhando": 0,
        "testes_ignorados": 0,
        "taxa_flakiness": 0.0,
    }
    base.update(mudancas)
    return base


def _com_origem(dados=None, horas_atras=1, **origem):
    dados = _limpo() if dados is None else dados
    dados["origem"] = {
        "commit": "abc1234",
        "build": "991",
        "coletado_em": (AGORA - timedelta(hours=horas_atras)).isoformat(),
        "fontes": ["junit: 1 arquivo(s)"],
        **origem,
    }
    dados["origem"]["digest"] = calcular_digest(dados)
    return dados


def _gate(**opcoes):
    return Config(gate=ConfigGate(**opcoes))


def _avaliar(dados, config=None):
    return avaliar(from_dict(dados), config, AGORA)


# --- Recomendação ---------------------------------------------------------


def test_dados_coletados_e_limpos_e_go():
    r = _avaliar(_com_origem())
    assert r.recomendacao == release.GO
    assert r.codigo_saida == 0
    assert r.bloqueios == [] and r.ressalvas == []


def test_bug_critico_aberto_e_no_go():
    r = _avaliar(_com_origem(_limpo(criticos_abertos=1)))
    assert r.recomendacao == release.NO_GO
    assert r.codigo_saida == 2


def test_alto_sem_contorno_bloqueia():
    assert _avaliar(_com_origem(_limpo(altos_abertos_sem_contorno=1))).recomendacao == release.NO_GO


def test_bug_sem_triagem_bloqueia():
    r = _avaliar(_com_origem(_limpo(bugs_sem_triagem=2)))
    assert r.recomendacao == release.NO_GO
    assert any("sem severidade" in b for b in r.bloqueios)


def test_cenario_critico_nao_executado_bloqueia():
    r = _avaliar(_com_origem(_limpo(cenarios_criticos_executados=8, cenarios_criticos_aprovados=8)))
    assert r.recomendacao == release.NO_GO
    assert any("2 cenário(s)" in b and "não executado" in b for b in r.bloqueios)


def test_cenario_critico_executado_e_reprovado_bloqueia():
    r = _avaliar(_com_origem(_limpo(cenarios_criticos_aprovados=9)))
    assert r.recomendacao == release.NO_GO
    assert any("reprovado" in b for b in r.bloqueios)


def test_zero_cenarios_planejados_bloqueia():
    dados = _limpo(cenarios_criticos_planejados=0, cenarios_criticos_executados=0, cenarios_criticos_aprovados=0)
    r = _avaliar(_com_origem(dados))
    assert r.recomendacao == release.NO_GO
    assert any("nenhum cenário crítico planejado" in b for b in r.bloqueios)


def test_teste_automatizado_falhando_bloqueia():
    assert _avaliar(_com_origem(_limpo(testes_automatizados_falhando=3))).recomendacao == release.NO_GO


def test_nenhum_teste_automatizado_executado_bloqueia():
    r = _avaliar(_com_origem(_limpo(testes_automatizados_total=0)))
    assert any("regressão não rodou" in b for b in r.bloqueios)


def test_alto_com_contorno_e_ressalva():
    r = _avaliar(_com_origem(_limpo(altos_abertos_com_contorno=1)))
    assert r.recomendacao == release.RESSALVAS
    assert r.codigo_saida == 1


def test_flakiness_acima_do_limite_e_ressalva():
    assert _avaliar(_com_origem(_limpo(taxa_flakiness=0.06))).recomendacao == release.RESSALVAS


def test_flakiness_no_limite_nao_e_ressalva():
    assert _avaliar(_com_origem(_limpo(taxa_flakiness=0.05))).recomendacao == release.GO


def test_limite_de_flakiness_vem_da_configuracao():
    r = _avaliar(_com_origem(_limpo(taxa_flakiness=0.02)), _gate(limite_flakiness=0.01))
    assert r.recomendacao == release.RESSALVAS


def test_teste_ignorado_acima_do_limite_e_ressalva():
    dados = _com_origem(_limpo(testes_ignorados=2))
    assert _avaliar(dados).recomendacao == release.RESSALVAS
    assert _avaliar(dados, _gate(max_testes_ignorados=2)).recomendacao == release.GO


def test_bloqueio_vence_ressalva():
    r = _avaliar(_com_origem(_limpo(criticos_abertos=1, altos_abertos_com_contorno=2)))
    assert r.recomendacao == release.NO_GO
    assert r.ressalvas


# --- Entrada inválida: dado ausente nunca vira aprovação -------------------


def test_json_vazio_e_entrada_invalida():
    with pytest.raises(ValueError, match="obrigatórios ausentes"):
        from_dict({})


@pytest.mark.parametrize("campo", release.CAMPOS_OBRIGATORIOS)
def test_cada_campo_obrigatorio_ausente_e_rejeitado(campo):
    dados = _limpo()
    del dados[campo]
    with pytest.raises(ValueError, match=campo):
        from_dict(dados)


def test_campo_desconhecido_e_rejeitado():
    with pytest.raises(ValueError, match="desconhecidos"):
        from_dict(_limpo(criticos_abertoss=1))


@pytest.mark.parametrize("valor", [-1, 1.5, "1", True, None])
def test_contagem_invalida_e_rejeitada(valor):
    with pytest.raises(ValueError, match="inteiro maior"):
        from_dict(_limpo(criticos_abertos=valor))


@pytest.mark.parametrize("valor", [3, -0.1, "0.1", True, float("nan")])
def test_flakiness_fora_de_0_1_e_rejeitada(valor):
    with pytest.raises(ValueError, match="entre 0 e 1"):
        from_dict(_limpo(taxa_flakiness=valor))


def test_executados_acima_dos_planejados_e_rejeitado():
    with pytest.raises(ValueError, match="maior que os planejados"):
        from_dict(_limpo(cenarios_criticos_executados=11))


def test_aprovados_acima_dos_executados_e_rejeitado():
    with pytest.raises(ValueError, match="maior que os executados"):
        from_dict(_limpo(cenarios_criticos_executados=5, cenarios_criticos_aprovados=6))


def test_falhando_acima_do_total_e_rejeitado():
    with pytest.raises(ValueError, match="maior que o total"):
        from_dict(_limpo(testes_automatizados_falhando=51))


def test_schema_desconhecido_e_rejeitado():
    with pytest.raises(ValueError, match="schema"):
        from_dict(_limpo(schema=1))


# --- Risco aceito ---------------------------------------------------------

RISCO = {"risco": "X", "responsavel": "PO", "mitigacao": "patch", "prazo": "2027-01-15"}


def test_risco_aceito_completo_gera_ressalva():
    assert _avaliar(_com_origem(_limpo(riscos_aceitos=[RISCO]))).recomendacao == release.RESSALVAS


def test_risco_aceito_incompleto_e_rejeitado():
    with pytest.raises(ValueError, match="faltam"):
        from_dict(_limpo(riscos_aceitos=[{"risco": "X", "responsavel": "Y"}]))


@pytest.mark.parametrize("campo, valor", [("risco", True), ("responsavel", 1), ("mitigacao", ["x"]), ("prazo", 2027)])
def test_risco_aceito_com_tipo_errado_e_rejeitado(campo, valor):
    with pytest.raises(ValueError, match=campo):
        from_dict(_limpo(riscos_aceitos=[{**RISCO, campo: valor}]))


@pytest.mark.parametrize("prazo", ["15/01/2027", "amanhã", "2027-13-01"])
def test_prazo_fora_do_formato_iso_e_rejeitado(prazo):
    with pytest.raises(ValueError, match="AAAA-MM-DD"):
        from_dict(_limpo(riscos_aceitos=[{**RISCO, "prazo": prazo}]))


def test_risco_aceito_vencido_bloqueia():
    r = _avaliar(_com_origem(_limpo(riscos_aceitos=[{**RISCO, "prazo": "2026-12-29"}])))
    assert r.recomendacao == release.NO_GO
    assert any("prazo vencido" in b for b in r.bloqueios)


def test_risco_aceito_que_vence_hoje_ainda_vale():
    r = _avaliar(_com_origem(_limpo(riscos_aceitos=[{**RISCO, "prazo": "2026-12-30"}])))
    assert r.recomendacao == release.RESSALVAS


# --- Verificações não funcionais ------------------------------------------


def test_verificacao_obrigatoria_ausente_bloqueia():
    r = _avaliar(_com_origem(), _gate(verificacoes_obrigatorias=("seguranca",)))
    assert any("'seguranca' não informada" in b for b in r.bloqueios)


def test_verificacao_obrigatoria_pendente_bloqueia():
    dados = _com_origem(_limpo(verificacoes={"seguranca": {"status": "pendente"}}))
    r = _avaliar(dados, _gate(verificacoes_obrigatorias=("seguranca",)))
    assert any("pendente" in b for b in r.bloqueios)


def test_verificacao_que_falhou_bloqueia_mesmo_sem_ser_obrigatoria():
    r = _avaliar(_com_origem(_limpo(verificacoes={"performance": {"status": "falhou", "evidencia": "p95 4s"}})))
    assert any("'performance' falhou" in b for b in r.bloqueios)


def test_verificacoes_ok_e_nao_se_aplica_liberam():
    verificacoes = {
        "seguranca": {"status": "ok", "evidencia": "relatório 12"},
        "rollback": {"status": "nao_se_aplica", "justificativa": "sem migração"},
    }
    r = _avaliar(
        _com_origem(_limpo(verificacoes=verificacoes)), _gate(verificacoes_obrigatorias=("seguranca", "rollback"))
    )
    assert r.recomendacao == release.GO


@pytest.mark.parametrize(
    "item, trecho",
    [
        ({"status": "ok"}, "evidencia"),
        ({"status": "ok", "evidencia": "  "}, "evidencia"),
        ({"status": "nao_se_aplica"}, "justificativa"),
        ({"status": "talvez"}, "status"),
        ({"status": "ok", "evidencia": "x", "nota": "y"}, "desconhecidos"),
        ("ok", "objeto"),
    ],
)
def test_verificacao_mal_formada_e_rejeitada(item, trecho):
    with pytest.raises(ValueError, match=trecho):
        from_dict(_limpo(verificacoes={"seguranca": item}))


# --- Crash-free (mobile) --------------------------------------------------


def test_crash_free_abaixo_do_minimo_bloqueia():
    r = _avaliar(_com_origem(_limpo(taxa_crash_free=0.99)), _gate(min_crash_free=0.995))
    assert any("sem crash" in b for b in r.bloqueios)


def test_crash_free_exigido_e_nao_informado_bloqueia():
    r = _avaliar(_com_origem(), _gate(min_crash_free=0.995))
    assert any("não informada" in b for b in r.bloqueios)


def test_crash_free_no_minimo_libera():
    assert _avaliar(_com_origem(_limpo(taxa_crash_free=0.995)), _gate(min_crash_free=0.995)).recomendacao == release.GO


# --- Origem e integridade -------------------------------------------------


def test_dados_sem_origem_sao_ressalva_por_padrao():
    r = _avaliar(_limpo())
    assert r.recomendacao == release.RESSALVAS
    assert any("à mão" in x for x in r.ressalvas)


def test_dados_sem_origem_bloqueiam_quando_origem_e_exigida():
    assert _avaliar(_limpo(), _gate(exigir_origem=True)).recomendacao == release.NO_GO


def test_origem_sem_digest_bloqueia_quando_origem_e_exigida():
    dados = _com_origem()
    del dados["origem"]["digest"]
    assert _avaliar(dados).recomendacao == release.RESSALVAS
    assert _avaliar(dados, _gate(exigir_origem=True)).recomendacao == release.NO_GO


def test_dados_alterados_depois_da_coleta_bloqueiam():
    dados = _com_origem(_limpo(criticos_abertos=1))
    dados["criticos_abertos"] = 0  # alguém "ajustou" o número depois da coleta
    r = _avaliar(dados)
    assert r.recomendacao == release.NO_GO
    assert any("digest não confere" in b for b in r.bloqueios)


def test_dados_velhos_bloqueiam():
    r = _avaliar(_com_origem(horas_atras=30), _gate(max_idade_horas=24))
    assert any("colete de novo" in b for b in r.bloqueios)
    assert _avaliar(_com_origem(horas_atras=30)).recomendacao == release.GO


def test_coleta_no_futuro_bloqueia():
    assert _avaliar(_com_origem(horas_atras=-5)).recomendacao == release.NO_GO


@pytest.mark.parametrize(
    "mudanca, trecho",
    [
        ({"commit": ""}, "commit"),
        ({"build": 7}, "build"),
        ({"coletado_em": "ontem"}, "ISO 8601"),
        ({"fontes": []}, "fontes"),
        ({"fontes": "junit"}, "fontes"),
        ({"extra": 1}, "desconhecidos"),
        ({"digest": 5}, "digest"),
    ],
)
def test_origem_mal_formada_e_rejeitada(mudanca, trecho):
    dados = _com_origem()
    dados["origem"].update(mudanca)
    with pytest.raises(ValueError, match=trecho):
        from_dict(dados)


def test_digest_ignora_ordem_das_chaves():
    dados = _com_origem()
    invertido = dict(reversed(list(dados.items())))
    assert calcular_digest(dados) == calcular_digest(invertido)


# --- Modo relatório e saídas ----------------------------------------------


def test_modo_relatorio_nao_falha_o_processo_mas_mantem_a_recomendacao():
    r = _avaliar(_com_origem(_limpo(criticos_abertos=1)), _gate(modo="relatorio"))
    assert r.recomendacao == release.NO_GO
    assert r.codigo_saida == 2
    assert r.codigo_processo == 0
    assert "Modo relatório" in release.para_markdown(r)


def test_modo_bloqueante_devolve_o_codigo_da_recomendacao():
    r = _avaliar(_com_origem(_limpo(criticos_abertos=1)))
    assert r.codigo_processo == 2


def test_markdown_escapa_texto_livre_e_mostra_origem():
    risco = {**RISCO, "risco": "quebra | a tabela\ne a linha"}
    md = release.para_markdown(_avaliar(_com_origem(_limpo(riscos_aceitos=[risco]))))
    assert "quebra \\| a tabela<br>e a linha" in md
    assert "Commit: `abc1234`" in md
    assert "Integridade (digest): confere" in md


def test_markdown_de_dados_manuais_avisa_que_nao_ha_origem():
    assert "preenchidos à mão" in release.para_markdown(_avaliar(_limpo()))


def test_saida_json_e_legivel_por_maquina():
    saida = json.loads(release.para_json(_avaliar(_com_origem(_limpo(criticos_abertos=1)))))
    assert saida["recomendacao"] == release.NO_GO
    assert saida["codigo"] == 2
    assert saida["commit"] == "abc1234"
    assert saida["metricas"]["criticos_abertos"] == 1


def test_carregar_rejeita_json_quebrado_e_nao_objeto(tmp_path):
    arquivo = tmp_path / "r.json"
    arquivo.write_text("{quebrado", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON inválido"):
        release.carregar(arquivo)
    arquivo.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="objeto"):
        release.carregar(arquivo)


def test_exemplo_do_repositorio_gera_ressalvas():
    entrada = release.carregar(EXEMPLO)
    r = avaliar(entrada, agora=AGORA)
    assert r.recomendacao == release.RESSALVAS
    assert r.bloqueios == []


def test_exemplo_passa_na_configuracao_de_exemplo_exceto_pela_origem():
    from qa_kit import config

    cfg = config.carregar(EXEMPLO.parent / "qa-kit.toml")
    entrada = release.carregar(EXEMPLO)
    r = avaliar(entrada, cfg, AGORA)
    # O exemplo é preenchido à mão e não traz as verificações de mobile: o gate de produção barra.
    assert r.recomendacao == release.NO_GO
    assert any("à mão" in b for b in r.bloqueios)
    relaxado = replace(cfg, gate=replace(cfg.gate, exigir_origem=False, verificacoes_obrigatorias=()))
    assert avaliar(entrada, relaxado, AGORA).recomendacao == release.RESSALVAS
