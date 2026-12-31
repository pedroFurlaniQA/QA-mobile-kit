from datetime import UTC, datetime

import pytest

from qa_kit import historico, release
from tests.test_release import _com_origem, _limpo

AGORA = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)


def _resultado(**mudancas):
    return release.avaliar(release.from_dict(_com_origem(_limpo(**mudancas))), agora=AGORA)


def test_registrar_acrescenta_uma_linha_por_avaliacao(tmp_path):
    arquivo = tmp_path / "pasta" / "historico.jsonl"
    historico.registrar(arquivo, _resultado())
    historico.registrar(arquivo, _resultado(criticos_abertos=2))
    registros = historico.ler(arquivo)
    assert [r["recomendacao"] for r in registros] == [release.GO, release.NO_GO]
    assert registros[1]["metricas"]["criticos_abertos"] == 2


def test_tendencia_resume_no_go_e_dados_manuais(tmp_path):
    arquivo = tmp_path / "h.jsonl"
    historico.registrar(arquivo, _resultado())
    historico.registrar(arquivo, _resultado(criticos_abertos=1))
    historico.registrar(arquivo, release.avaliar(release.from_dict(_limpo()), agora=AGORA))
    md = historico.para_markdown(historico.ler(arquivo), ultimos=2)
    assert "últimas 2 de 3 avaliações" in md
    assert "No-go em 1 de 3 avaliações (33%)" in md
    assert "preenchidos à mão: 1 de 3" in md
    assert "| 2026-12-30 | manual |" in md


@pytest.mark.parametrize(
    "conteudo, trecho", [("", "vazio"), ("{quebrado\n", "linha 1"), ('{"x": 1}\n', "não é um registro")]
)
def test_historico_invalido_e_rejeitado(tmp_path, conteudo, trecho):
    arquivo = tmp_path / "h.jsonl"
    arquivo.write_text(conteudo, encoding="utf-8")
    with pytest.raises(ValueError, match=trecho):
        historico.ler(arquivo)
