# QA Quality Kit

Um kit para **processos de qualidade** e para o dia a dia do QA: planejamento, testes exploratórios, reporte de bugs, gestão de risco, gate de release e métricas.

Inspirado no [mobile-agent-testers](https://github.com/pierridotite/mobile-agent-testers) (MIT), que automatiza testes exploratórios com agentes de IA. Aqui o foco é outro: **o QA pensando, decidindo e comunicando qualidade**. A automação e a IA entram como apoio, nunca como substituto do julgamento humano.

## O que tem aqui

| Peça | Para quê |
|---|---|
| **Documentos de processo** (`docs/`) | Fluxo de qualidade, exploratório, reporte, risco, release, IA no QA |
| **Templates** (`templates/`) | Plano de teste, charter, bug report, matriz de risco, checklist, relatório |
| **CLI `qa-kit`** (`qa_kit/`) | Cria documentos, valida bugs, calcula risco e avalia o gate de release |
| **Skill do Claude Code** (`.claude/skills/qa-planejamento/`) | Ajuda a planejar teste a partir de uma história ou release |
| **Workflow de uso real** (`docs/07-workflow-de-uso-real.md`) | Passo a passo do refinamento à decisão de release, com donos, gates e rotina |
| **CI** (`.github/workflows/qa-kit.yml`) | Testa o kit e roda o gate de release com métricas reais |
| **Métricas** (`metricas/metricas.md`) | Fórmulas, interpretação e o que evitar |

## Início rápido

Requisitos: Python 3.9 ou superior. Sem dependências externas para uso. `pytest` só para rodar os testes.

```powershell
cd "C:\Users\Pedro\Documents\QA\POC's\qa-quality-kit"
python -m pytest -q                                   # 43 testes do kit

python -m qa_kit novo plano -o plano-de-teste.md      # cria documento a partir de template
python -m qa_kit risco examples\riscos.csv            # matriz de risco no terminal
python -m qa_kit bug examples\bug.json --validar      # valida um bug
python -m qa_kit release examples\release.json        # gate de release
```

## Comandos

### `novo`: criar documento a partir de template

```powershell
python -m qa_kit novo {plano|charter|bug|risco|release|relatorio} [-o ARQUIVO] [--force]
```

Não sobrescreve arquivo existente sem `--force`.

### `bug`: validar e gerar o markdown de um bug

```powershell
python -m qa_kit bug BUG.json [-o BUG.md] [--validar]
```

O JSON segue [examples/bug.json](examples/bug.json). Campos obrigatórios: `titulo`, `severidade` (Crítica, Alta, Média, Baixa), `ambiente`, `versao`, `passos`, `resultado_obtido`, `resultado_esperado`. Avisos (ex.: severidade alta sem evidência) não bloqueiam.

### `risco`: matriz de risco a partir de CSV

```powershell
python -m qa_kit risco riscos.csv [-o MATRIZ.md]
```

Colunas: `funcionalidade,impacto,probabilidade` (escala 1 a 5). Risco = impacto × probabilidade. Faixas: Alto (15 a 25), Médio (8 a 14), Baixo (1 a 7).

### `release`: gate de critérios de saída

```powershell
python -m qa_kit release release.json [-o RELATORIO.md]
```

| Código | Recomendação |
|---|---|
| 0 | Go |
| 1 | Go com ressalvas |
| 2 | No-go |
| 64 | Entrada inválida |

As regras estão em [qa_kit/release.py](qa_kit/release.py) e seguem [docs/05-criterios-de-release.md](docs/05-criterios-de-release.md). Bloqueios: bug crítico aberto, bug alto sem contorno aprovado, cenário crítico não executado, teste automatizado falhando. Ressalvas: bug alto com contorno, risco aceito, flakiness acima de 5%, teste ignorado. Risco aceito precisa de responsável, mitigação e prazo.

## Estrutura

```
qa-quality-kit/
├── README.md
├── pyproject.toml
├── qa_kit/                  # CLI (sem dependências externas)
│   ├── cli.py               # comandos e códigos de saída
│   ├── bug.py               # validação e markdown de bug
│   ├── risco.py             # matriz de risco
│   ├── release.py           # gate de release
│   └── modelos.py           # criação a partir de templates
├── tests/                   # 43 testes (pytest)
├── examples/                # bug.json, riscos.csv, release.json
├── templates/               # modelos em markdown
├── docs/                    # processo, exploratório, bugs, risco, release, IA, workflow
├── metricas/metricas.md
├── .claude/skills/qa-planejamento/SKILL.md
└── .github/workflows/qa-kit.yml
```

## Limitações conhecidas

- A CLI precisa rodar a partir da pasta do repositório, porque os templates ficam em `templates/`. Instalar via `pip` funciona para o código, mas o comando `novo` não encontra os templates fora da pasta.
- O gate usa contagens que você informa. Ele não consulta Jira, GitHub nem a ferramenta de testes. Se os dados estiverem errados, a recomendação também estará.
- Os limites (5% de flakiness, faixas de risco) são pontos de partida. Calibre com o time nas duas primeiras releases.

## Princípios

- **Qualidade é responsabilidade do time.** O QA facilita, mede e comunica.
- **Risco guia o esforço.** Testar tudo com a mesma profundidade é desperdício.
- **Bug report é comunicação.** Se o dev não reproduz em 5 minutos, o reporte falhou.
- **Métrica sem contexto engana.** Número de bugs sozinho não diz nada.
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
8. [Referências](docs/referencias.md)

Ver também o [CHANGELOG](CHANGELOG.md).

## Licença

A definir pelo autor. As referências externas mantêm suas próprias licenças (veja [docs/referencias.md](docs/referencias.md)).
