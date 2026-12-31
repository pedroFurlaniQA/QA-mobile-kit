import pytest

from qa_kit import config


def _toml(tmp_path, texto):
    arquivo = tmp_path / "qa-kit.toml"
    arquivo.write_text(texto, encoding="utf-8")
    return arquivo


def test_sem_arquivo_usa_os_padroes():
    cfg = config.carregar()
    assert cfg.gate.modo == "bloqueante"
    assert cfg.gate.limite_flakiness == 0.05
    assert (cfg.risco.alto, cfg.risco.medio) == (15, 8)


def test_le_o_arquivo_da_pasta_atual(tmp_path):
    _toml(tmp_path, '[gate]\nmodo = "relatorio"\nlimite_flakiness = 0.1\nmax_idade_horas = 12\n')
    cfg = config.carregar()
    assert cfg.gate.modo == "relatorio"
    assert cfg.gate.limite_flakiness == 0.1
    assert cfg.gate.max_idade_horas == 12
    assert cfg.fonte == "qa-kit.toml"


def test_inteiro_vale_como_numero_decimal(tmp_path):
    assert config.carregar(_toml(tmp_path, "[gate]\nlimite_flakiness = 0\n")).gate.limite_flakiness == 0.0


def test_lista_de_verificacoes_obrigatorias(tmp_path):
    cfg = config.carregar(_toml(tmp_path, '[gate]\nverificacoes_obrigatorias = ["seguranca", "rollback"]\n'))
    assert cfg.gate.verificacoes_obrigatorias == ("seguranca", "rollback")


def test_arquivo_indicado_e_inexistente_e_erro(tmp_path):
    with pytest.raises(FileNotFoundError):
        config.carregar(tmp_path / "nao-existe.toml")


@pytest.mark.parametrize(
    "texto, trecho",
    [
        ("[gate]\nlimite_flakines = 0.1\n", "chaves desconhecidas"),
        ("[gatee]\nmodo = 'relatorio'\n", "seções desconhecidas"),
        ("gate = 3\n", "tabela"),
        ("[gate]\nmodo = 'frouxo'\n", "modo"),
        ("[gate]\nlimite_flakiness = 5\n", "entre 0 e 1"),
        ("[gate]\nlimite_flakiness = '0.05'\n", "número"),
        ("[gate]\nmin_crash_free = 2\n", "entre 0 e 1"),
        ("[gate]\nexigir_origem = 1\n", "bool"),
        ("[gate]\nmax_idade_horas = true\n", "int"),
        ("[gate]\nmax_idade_horas = -1\n", "negativos"),
        ("[gate]\nverificacoes_obrigatorias = 'seguranca'\n", "lista de textos"),
        ("[gate]\nverificacoes_obrigatorias = ['a', 'a']\n", "repetido"),
        ("[risco]\nalto = 8\nmedio = 8\n", "medio < alto"),
        ("[risco]\nalto = 30\n", "medio < alto"),
        ("[github]\nlabel_bug = ' '\n", "vazias"),
        ("[gate\n", "TOML inválido"),
    ],
)
def test_configuracao_invalida_e_rejeitada(tmp_path, texto, trecho):
    with pytest.raises(ValueError, match=trecho):
        config.carregar(_toml(tmp_path, texto))


def test_configuracoes_do_repositorio_sao_validas():
    from pathlib import Path

    raiz = Path(__file__).resolve().parent.parent
    assert config.carregar(raiz / "qa-kit.toml").gate.exigir_origem is True
    assert config.carregar(raiz / "examples" / "qa-kit.toml").gate.min_crash_free == 0.995
