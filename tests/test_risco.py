from pathlib import Path

import pytest

from qa_kit.risco import ItemDeRisco, ler_csv, nivel_para, para_markdown

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize(
    "score, nivel",
    [(25, "Alto"), (15, "Alto"), (14, "Médio"), (8, "Médio"), (7, "Baixo"), (1, "Baixo")],
)
def test_faixas_de_nivel(score, nivel):
    assert nivel_para(score) == nivel


def test_risco_e_produto_de_impacto_e_probabilidade():
    item = ItemDeRisco("Pagamento", impacto=5, probabilidade=3)
    assert item.risco == 15
    assert item.nivel == "Alto"


def test_csv_de_exemplo_e_ordenado_por_risco_decrescente():
    itens = ler_csv(ROOT / "examples" / "riscos.csv")
    riscos = [i.risco for i in itens]
    assert riscos == sorted(riscos, reverse=True)
    # Cadastro: 4x4 = 16 (Alto) fica acima de Checkout: 5x3 = 15 (Alto)
    assert itens[0].funcionalidade == "Cadastro de cliente"
    assert itens[0].risco == 16


def test_csv_rejeita_valor_fora_da_escala(tmp_path):
    arquivo = tmp_path / "r.csv"
    arquivo.write_text("funcionalidade,impacto,probabilidade\nX,6,2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="entre 1 e 5"):
        ler_csv(arquivo)


def test_csv_rejeita_colunas_ausentes(tmp_path):
    arquivo = tmp_path / "r.csv"
    arquivo.write_text("funcionalidade,impacto\nX,3\n", encoding="utf-8")
    with pytest.raises(ValueError, match="colunas ausentes"):
        ler_csv(arquivo)


def test_csv_rejeita_numero_nao_inteiro(tmp_path):
    arquivo = tmp_path / "r.csv"
    arquivo.write_text("funcionalidade,impacto,probabilidade\nX,alto,2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="linha 2"):
        ler_csv(arquivo)


def test_markdown_tem_cabecalho_e_linha_por_item():
    md = para_markdown([ItemDeRisco("A", 2, 2), ItemDeRisco("B", 5, 5)])
    assert md.splitlines()[0].startswith("| Funcionalidade")
    assert "| B | 5 | 5 | 25 | Alto |" in md


def test_faixas_configuraveis():
    from qa_kit.config import ConfigRisco

    faixas = ConfigRisco(alto=20, medio=10)
    assert nivel_para(16, faixas) == "Médio"
    assert ItemDeRisco("A", 4, 4, faixas).nivel == "Médio"


@pytest.mark.parametrize(
    "linha, trecho",
    [
        ("X,5", "está vazio"),
        ("X,5,", "está vazio"),
        ("Checkout, cartão,5,3", "colunas demais"),
        (",5,3", "não pode ser vazia"),
    ],
)
def test_csv_com_linha_mal_formada_explica_o_problema(tmp_path, linha, trecho):
    arquivo = tmp_path / "r.csv"
    arquivo.write_text(f"funcionalidade,impacto,probabilidade\n{linha}\n", encoding="utf-8")
    with pytest.raises(ValueError, match=trecho):
        ler_csv(arquivo)


def test_csv_so_com_cabecalho_e_rejeitado(tmp_path):
    arquivo = tmp_path / "r.csv"
    arquivo.write_text("funcionalidade,impacto,probabilidade\n", encoding="utf-8")
    with pytest.raises(ValueError, match="nenhuma funcionalidade"):
        ler_csv(arquivo)


def test_markdown_escapa_barra_vertical():
    assert "| A \\| B | 2 |" in para_markdown([ItemDeRisco("A | B", 2, 2)])
