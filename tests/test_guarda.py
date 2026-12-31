import shutil
import subprocess
from pathlib import Path

import pytest

from qa_kit import guarda

# Os segredos de teste são montados em pedaços para o próprio guarda não barrar este arquivo.
TOKEN_GITHUB = "ghp_" + "a1B2c3D4e5" * 4
CHAVE_AWS = "AKIA" + "ABCDEFGHIJKLMNOP"
CHAVE_PRIVADA = "-----BEGIN RSA " + "PRIVATE KEY-----"
TOKEN_SLACK = "xoxb-" + "1234567890-abcdefghij"
CPF_VALIDO = "529.982." + "247-25"


def _tipos(texto):
    return [a.tipo for a in guarda.verificar_texto(texto)]


def test_token_do_github_e_bloqueado():
    assert _tipos(f"token: {TOKEN_GITHUB}") == ["token do GitHub"]


@pytest.mark.parametrize(
    "texto, tipo",
    [
        (f"aws_key={CHAVE_AWS}", "chave de acesso AWS"),
        (CHAVE_PRIVADA, "chave privada"),
        (f"SLACK={TOKEN_SLACK}", "token do Slack"),
        ("github_pat_" + "A" * 30, "token do GitHub"),
    ],
)
def test_segredos_conhecidos_sao_bloqueados(texto, tipo):
    assert _tipos(texto) == [tipo]


def test_cpf_com_digitos_validos_e_bloqueado():
    assert any("CPF" in t for t in _tipos(f"Cliente com CPF {CPF_VALIDO} não consegue logar"))


@pytest.mark.parametrize("cpf", ["111.111.111-11", "123.456.789-00", "529.982.247-26"])
def test_cpf_ficticio_invalido_passa(cpf):
    assert _tipos(f"CPF de teste: {cpf}") == []


def test_texto_comum_de_qa_nao_gera_falso_alarme():
    texto = "Usuário teste@exemplo.com, token expirado após 30 min, build 2.3.1 (231), senha incorreta 3 vezes"
    assert _tipos(texto) == []


def test_marcador_libera_so_a_linha_marcada():
    texto = f"exemplo: {TOKEN_GITHUB}  # {guarda.MARCADOR}\nreal: {TOKEN_GITHUB}"
    achados = guarda.verificar_texto(texto, "doc.md")
    assert [(a.linha, a.tipo) for a in achados] == [(2, "token do GitHub")]
    assert str(achados[0]) == "doc.md:2: token do GitHub"


@pytest.mark.parametrize(
    "caminho",
    [
        "dados-reais/clientes.csv",
        "qa\\dados-reais\\x.json",
        ".env",
        "config/.env.producao",
        "certs/app.keystore",
        "k.pem",
    ],
)
def test_caminhos_proibidos(caminho):
    assert guarda.verificar_caminho(caminho)


@pytest.mark.parametrize("caminho", ["examples/bug.json", ".env.example", "docs/dados-reais.md", "qa_kit/guarda.py"])
def test_caminhos_permitidos(caminho):
    assert guarda.verificar_caminho(caminho) is None


def test_verificar_arquivos_le_texto_e_pula_binario_e_inexistente(tmp_path):
    texto = tmp_path / "nota.md"
    texto.write_text(f"linha limpa\n{TOKEN_GITHUB}\n", encoding="utf-8")
    binario = tmp_path / "foto.png"
    binario.write_bytes(b"\x89PNG\0" + TOKEN_GITHUB.encode())
    proibido = tmp_path / "dados-reais" / "x.csv"
    achados = guarda.verificar_arquivos([texto, binario, tmp_path / "sumiu.md", proibido])
    assert [(Path(a.arquivo).name, a.linha) for a in achados] == [("nota.md", 2), ("x.csv", 0)]


def test_o_proprio_repositorio_passa_no_guarda():
    """Tudo o que o git versionaria (rastreado ou novo, fora do .gitignore) passa no guarda."""
    raiz = Path(__file__).resolve().parent.parent
    git = shutil.which("git")
    if git is None or not (raiz / ".git").exists():
        pytest.skip("precisa do git e do repositório clonado")
    listagem = subprocess.run(  # noqa: S603 (comando fixo, sem entrada externa)
        [git, "ls-files", "-co", "--exclude-standard", "-z"], cwd=raiz, capture_output=True, check=True
    )
    arquivos = [raiz / nome for nome in listagem.stdout.decode("utf-8").split("\0") if nome]
    assert len(arquivos) > 30
    assert guarda.verificar_arquivos(arquivos) == []
