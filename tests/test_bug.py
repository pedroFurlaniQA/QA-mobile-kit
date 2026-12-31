import copy

from qa_kit.bug import para_markdown, validar

BASE = {
    "titulo": "Botão Salvar não responde",
    "severidade": "Média",
    "ambiente": "Android 14",
    "versao": "2.3.1",
    "passos": ["Abrir tela", "Tocar em Salvar"],
    "resultado_obtido": "Nada acontece",
    "resultado_esperado": "Salva o cadastro",
    "impacto": "Usuário não consegue salvar o cadastro",
}


def test_bug_valido_nao_tem_erros():
    erros, avisos = validar(BASE)
    assert erros == []
    assert avisos == []


def test_campo_obrigatorio_vazio_e_erro():
    dados = copy.deepcopy(BASE)
    dados["titulo"] = "   "
    erros, _ = validar(dados)
    assert any("'titulo'" in e for e in erros)


def test_severidade_fora_da_lista_e_erro():
    dados = copy.deepcopy(BASE)
    dados["severidade"] = "Urgente"
    erros, _ = validar(dados)
    assert any("'severidade'" in e for e in erros)


def test_passos_vazios_sao_erro():
    dados = copy.deepcopy(BASE)
    dados["passos"] = []
    erros, _ = validar(dados)
    assert any("'passos'" in e for e in erros)


def test_passo_em_branco_e_erro():
    dados = copy.deepcopy(BASE)
    dados["passos"] = ["Abrir tela", " "]
    erros, _ = validar(dados)
    assert any("cada item" in e for e in erros)


def test_reprodutibilidade_invalida_e_erro():
    dados = copy.deepcopy(BASE)
    dados["reprodutibilidade"] = "Talvez"
    erros, _ = validar(dados)
    assert any("'reprodutibilidade'" in e for e in erros)


def test_alta_sem_evidencia_gera_aviso_nao_erro():
    dados = copy.deepcopy(BASE)
    dados["severidade"] = "Alta"
    erros, avisos = validar(dados)
    assert erros == []
    assert any("sem evidências" in a for a in avisos)


def test_markdown_contem_passos_numerados():
    md = para_markdown(BASE)
    assert "1. Abrir tela" in md
    assert "2. Tocar em Salvar" in md
    assert md.startswith("# Bug: Botão Salvar não responde")
