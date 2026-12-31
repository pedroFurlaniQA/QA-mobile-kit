import pytest


@pytest.fixture(autouse=True)
def pasta_isolada(tmp_path, monkeypatch):
    """Cada teste roda em pasta vazia: nenhum qa-kit.toml do repositório interfere no resultado."""
    monkeypatch.chdir(tmp_path)
    for variavel in ("GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_TOKEN", "GH_TOKEN", "GITHUB_API_URL"):
        monkeypatch.delenv(variavel, raising=False)
