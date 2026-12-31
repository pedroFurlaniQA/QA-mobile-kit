import pytest

from qa_kit import release
from qa_kit.release import Entrada, avaliar, from_dict


def _limpo(**mudancas):
    base = {
        "criticos_abertos": 0,
        "altos_abertos_sem_contorno": 0,
        "altos_abertos_com_contorno": 0,
        "cenarios_criticos_planejados": 10,
        "cenarios_criticos_executados": 10,
        "testes_automatizados_falhando": 0,
        "testes_ignorados": 0,
        "taxa_flakiness": 0.0,
        "riscos_aceitos": [],
    }
    base.update(mudancas)
    return base


def test_tudo_ok_e_go():
    r = avaliar(from_dict(_limpo()))
    assert r.recomendacao == release.GO
    assert r.codigo_saida == 0


def test_bug_critico_aberto_e_no_go():
    r = avaliar(from_dict(_limpo(criticos_abertos=1)))
    assert r.recomendacao == release.NO_GO
    assert r.codigo_saida == 2


def test_cenario_critico_nao_executado_bloqueia():
    r = avaliar(from_dict(_limpo(cenarios_criticos_executados=8)))
    assert r.recomendacao == release.NO_GO
    assert any("2 cenário(s)" in b for b in r.bloqueios)


def test_teste_automatizado_falhando_bloqueia():
    r = avaliar(from_dict(_limpo(testes_automatizados_falhando=3)))
    assert r.recomendacao == release.NO_GO


def test_alto_com_contorno_e_ressalva():
    r = avaliar(from_dict(_limpo(altos_abertos_com_contorno=1)))
    assert r.recomendacao == release.RESSALVAS
    assert r.codigo_saida == 1


def test_flakiness_acima_do_limite_e_ressalva():
    r = avaliar(from_dict(_limpo(taxa_flakiness=0.06)))
    assert r.recomendacao == release.RESSALVAS


def test_flakiness_no_limite_nao_e_ressalva():
    r = avaliar(from_dict(_limpo(taxa_flakiness=0.05)))
    assert r.recomendacao == release.GO


def test_bloqueio_vence_ressalva():
    r = avaliar(from_dict(_limpo(criticos_abertos=1, altos_abertos_com_contorno=2)))
    assert r.recomendacao == release.NO_GO


def test_risco_aceito_incompleto_e_rejeitado():
    with pytest.raises(ValueError, match="faltam"):
        from_dict(_limpo(riscos_aceitos=[{"risco": "X", "responsavel": "Y"}]))


def test_risco_aceito_completo_gera_ressalva():
    completo = {"risco": "X", "responsavel": "PO", "mitigacao": "patch", "prazo": "2027-01-15"}
    r = avaliar(from_dict(_limpo(riscos_aceitos=[completo])))
    assert r.recomendacao == release.RESSALVAS


def test_campo_desconhecido_e_rejeitado():
    with pytest.raises(ValueError, match="desconhecidos"):
        from_dict(_limpo(criticos_abertoss=1))


def test_contagem_negativa_e_rejeitada():
    with pytest.raises(ValueError, match="inteiro maior"):
        from_dict(_limpo(criticos_abertos=-1))


def test_flakiness_fora_de_0_1_e_rejeitada():
    with pytest.raises(ValueError, match="entre 0 e 1"):
        from_dict(_limpo(taxa_flakiness=3))


def test_exemplo_do_repositorio_gera_ressalvas():
    from pathlib import Path

    entrada = release.carregar(Path(__file__).resolve().parent.parent / "examples" / "release.json")
    assert isinstance(entrada, Entrada)
    assert avaliar(entrada).recomendacao == release.RESSALVAS
