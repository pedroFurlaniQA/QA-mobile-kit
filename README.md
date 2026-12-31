# QA Quality Kit

Um kit para **processos de qualidade** em produtos reais, com foco em mobile: planejamento, testes exploratórios, reporte de bugs, gestão de risco, gate de release e métricas. O processo está escrito em `docs/` e é aplicado por código: coletor de dados, quality gates, hooks e guard rails.

Inspirado no [mobile-agent-testers](https://github.com/pierridotite/mobile-agent-testers) (MIT), que automatiza testes exploratórios com agentes de IA. Aqui o foco é outro: **o QA pensando, decidindo e comunicando qualidade**. A automação e a IA entram como apoio, nunca como substituto do julgamento humano.

## O que tem aqui

| Peça | Para quê |
|---|---|
| **CLI `qa-kit`** (`qa_kit/`) | Cria documentos, valida bugs, calcula risco, coleta dados reais e avalia o gate de release |
| **Coletor** (`qa-kit coletar`) | Monta os dados do gate a partir de JUnit XML e das issues do GitHub, com origem e digest |
| **Gate de release** (`qa-kit release`) | Go / Go com ressalvas / No-go, com limites por projeto em `qa-kit.toml` |
| **Hooks e guard rails** | pre-commit, pre-push, guarda de segredos, hook para agentes de IA, CODEOWNERS |
| **CI** (`.github/workflows/`) | Lint, tipos, testes em Linux e Windows, pacote, e o kit passando pelo próprio gate. Workflow reutilizável para o pipeline do produto |
| **Documentos de processo** (`docs/`) | Fluxo de qualidade, exploratório, reporte, risco, release, IA, mobile, gates |
| **Templates** (`qa_kit/templates/`) | Plano de teste, charter, bug report, matriz de risco, matriz de dispositivos, checklist, relatório |
| **Skill do Claude Code** (`.claude/skills/qa-planejamento/`) | Ajuda a planejar teste a partir de uma história ou release |
| **Métricas** (`metricas/metricas.md`) | Fórmulas, interpretação e o que evitar |

## Início rápido

Requisitos: Python 3.11 ou superior. Sem dependências externas para uso.

```powershell
pip install "git+https://github.com/pedroFurlaniQA/QA-mobile-kit"
```

```powershell
qa-kit novo plano -o plano-de-teste.md
```

Para desenvolver o kit:

```powershell
pip install -e ".[dev]"
```

```powershell
pre-commit install --hook-type pre-commit --hook-type pre-push
```

```powershell
python -m pytest -q --cov
```

## Do teste ao gate, com dados reais

```powershell
qa-kit coletar --junit "reports\*.xml" --criticos cenarios-criticos.txt --github dono/app --complemento qa\complemento.json -o release.json
```

```powershell
qa-kit release release.json -o relatorio-release.md --historico historico-gate.jsonl
```

O coletor lê o resultado da suíte e os bugs abertos. Pessoas informam só o que só pessoas sabem (riscos aceitos, verificações de performance, segurança, acessibilidade, rollback, cenários manuais), em um arquivo de complemento. O gate aplica os limites do `qa-kit.toml` do projeto e devolve:

| Código | Recomendação | No pipeline |
|---|---|---|
| 0 | Go | Segue |
| 1 | Go com ressalvas | Para até alguém com autoridade aprovar |
| 2 | No-go | Falha |
| 64 | Entrada inválida | Falha |

Regras completas, configuração e como ligar no pipeline do produto: [docs/09-quality-gates-e-guard-rails.md](docs/09-quality-gates-e-guard-rails.md).

## Comandos

| Comando | O que faz |
|---|---|
| `qa-kit novo {plano,charter,bug,risco,dispositivos,release,relatorio} [-o ARQ] [--force]` | Cria documento a partir de template. Funciona de qualquer pasta |
| `qa-kit bug BUG.json [--validar] [--conferir-evidencias] [-o BUG.md]` | Valida o bug e gera o markdown. Campos em [examples/bug.json](examples/bug.json) |
| `qa-kit risco riscos.csv [-o MATRIZ.md]` | Matriz de risco: impacto × probabilidade (1 a 5), faixas configuráveis |
| `qa-kit coletar --junit GLOB... [--criticos ARQ] [--github DONO/REPO] [--complemento ARQ] -o release.json` | Monta os dados do gate a partir de fontes reais |
| `qa-kit release release.json [-o REL] [--formato md\|json] [--historico ARQ]` | Avalia o gate |
| `qa-kit tendencia historico-gate.jsonl` | Evolução do gate entre releases |
| `qa-kit validar ARQUIVOS...` | Valida bugs, release, complemento, CSV de risco e `qa-kit.toml` |
| `qa-kit guarda ARQUIVOS...` | Barra segredos e dados pessoais (código 3) |

A opção global `--config ARQ` escolhe a configuração. Sem ela, o kit usa o `qa-kit.toml` da pasta atual, ou os padrões.

## Estrutura

```
qa-quality-kit/
├── qa_kit/
│   ├── cli.py               # comandos e códigos de saída
│   ├── config.py            # qa-kit.toml: limites por projeto
│   ├── coleta.py            # JUnit + GitHub + complemento -> release.json
│   ├── release.py           # gate de release
│   ├── historico.py         # histórico e tendência do gate
│   ├── guarda.py            # segredos e dados pessoais
│   ├── bug.py, risco.py     # validação de bug e matriz de risco
│   ├── modelos.py           # criação a partir de templates
│   └── templates/           # modelos em markdown (vão dentro do pacote)
├── tests/                   # pytest, cobertura mínima de 90%
├── examples/                # bug, release, complemento, JUnit, manifesto, qa-kit.toml
├── docs/                    # processo, de 01 a 09
├── metricas/metricas.md
├── qa-kit.toml              # gate do próprio kit
├── cenarios-criticos.txt    # cenários críticos do próprio kit
├── .pre-commit-config.yaml
├── .claude/                 # skill de planejamento e hook de guard rail para IA
└── .github/                 # CI, gate reutilizável, CODEOWNERS, template de PR
```

## Limitações conhecidas

- O coletor de bugs fala com as issues do GitHub. Para Jira ou outro tracker, as contagens entram pelo complemento e aparecem no relatório como informadas por pessoas.
- O digest do `release.json` detecta edição depois da coleta, mas não é assinatura. A garantia forte é o arquivo ser gerado e consumido no mesmo pipeline.
- Verificações de performance, segurança e acessibilidade são evidência informada por pessoas, com link. O kit confere que existem, não o conteúdo.
- O guarda de dados sensíveis cobre padrões conhecidos. Mantenha o secret scanning do servidor ligado.
- Os limites são pontos de partida. Calibre com o time nas duas primeiras releases, com `modo = "relatorio"`.
- Parte dos gates depende de configuração do repositório (proteção de branch, revisores do ambiente). A lista está em [docs/09](docs/09-quality-gates-e-guard-rails.md).

## Princípios

- **Qualidade é responsabilidade do time.** O QA facilita, mede e comunica.
- **Risco guia o esforço.** Testar tudo com a mesma profundidade é desperdício.
- **Bug report é comunicação.** Se o dev não reproduz em 5 minutos, o reporte falhou.
- **Métrica sem contexto engana.** Número de bugs sozinho não diz nada.
- **Ausência de dado nunca vira aprovação.** Na dúvida, o gate bloqueia.
- **O gate recomenda, não decide.** Quem decide é o time e o dono do produto.
- **Automação e IA são ferramentas.** Resultados não determinísticos precisam de revisão humana.

## Documentação

1. [Processo de QA](docs/01-processo-qa.md)
2. [Teste exploratório](docs/02-teste-exploratorio.md)
3. [Reporte de bugs](docs/03-reporte-de-bugs.md)
4. [Análise de risco](docs/04-analise-de-risco.md)
5. [Critérios de release](docs/05-criterios-de-release.md)
6. [IA no QA](docs/06-ia-no-qa.md)
7. [Workflow de uso real](docs/07-workflow-de-uso-real.md)
8. [QA mobile](docs/08-mobile.md)
9. [Quality gates e guard rails](docs/09-quality-gates-e-guard-rails.md)
10. [Referências](docs/referencias.md)

Ver também o [CHANGELOG](CHANGELOG.md).

## Licença

A definir pelo autor. As referências externas mantêm suas próprias licenças (veja [docs/referencias.md](docs/referencias.md)).
