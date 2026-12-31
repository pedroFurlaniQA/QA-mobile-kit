# 07 · Workflow de uso real

Este é o fluxo para usar o kit no dia a dia, de uma história até a decisão de release. Cada etapa tem **dono**, **entrada**, **comando**, **saída** e **gate** (o ponto em que o trabalho para se não estiver pronto).

Pré-requisito: Python 3.11 ou superior. Sem dependências externas para usar.

```powershell
pip install "git+https://github.com/pedroFurlaniQA/QA-mobile-kit"
qa-kit --version
```

Os exemplos abaixo usam os arquivos de `examples/`. No repositório do produto, crie um `qa-kit.toml` na raiz a partir de [examples/qa-kit.toml](../examples/qa-kit.toml): é ele que guarda os limites do gate.

---

## Visão geral

```
 ┌─────────────┐   ┌────────────┐   ┌───────────┐   ┌────────────┐   ┌─────────────┐   ┌──────────────┐
 │ 1 Refinar   │→ │ 2 Riscos   │→ │ 3 Planejar │→ │ 4 Executar │→ │ 5 Reportar  │→ │ 6 Decidir    │
 │ (história)  │   │ (matriz)   │   │ (plano)    │   │ (sessões,  │   │ (bugs,      │   │ (release)    │
 └─────────────┘   └────────────┘   └───────────┘   │  automação)│   │  triagem)   │   └──────────────┘
                                                    └────────────┘   └─────────────┘           │
                                                                                    ┌──────────▼───────┐
                                                                                    │ 7 Pós-release    │
                                                                                    │ (escapes, lições)│
                                                                                    └──────────────────┘
```

---

## Etapa 1 · Refinar a história

- **Dono:** QA, com o PO
- **Entrada:** história com critérios de aceite
- **Ação:** levantar ambiguidades e perguntar ao PO antes de codar. Anote as perguntas em aberto.
- **Ferramenta:** skill `qa-planejamento` no Claude Code, se quiser ajuda para listar perguntas e casos de borda.
- **Gate:** critérios de aceite sem ambiguidade crítica. Se houver pergunta aberta que muda o teste, a história não entra na sprint.

## Etapa 2 · Analisar risco

- **Dono:** QA, revisado com o dev líder
- **Entrada:** lista de funcionalidades ou fluxos da release
- **Ação:** estimar impacto e probabilidade de cada item em um CSV.

```powershell
python -m qa_kit risco examples\riscos.csv -o matriz-de-risco.md
```

- **Saída:** matriz ordenada por risco com esforço sugerido.
- **Gate:** risco alto sem esforço planejado não passa do planejamento.

Revise a matriz a cada release e depois de cada escape. Ela não é fixa.

## Etapa 3 · Planejar

- **Dono:** QA
- **Entrada:** matriz de risco e critérios de aceite
- **Ação:** criar o plano para mudanças médias e grandes. Mudanças pequenas ficam com uma nota de risco.

```powershell
python -m qa_kit novo plano -o plano-de-teste.md
python -m qa_kit novo charter -o charters\sessao-pagamento-01.md
```

- **Saída:** plano aprovado, cenários críticos com critério, charters das áreas de risco alto.
- **Gate:** todo cenário crítico tem critério de aceite concreto. Fora de escopo está escrito, com motivo.

## Etapa 4 · Executar

- **Dono:** QA (exploratório e planejado), dev (unitário e integração), automação (CI)
- **Ação:**
  - Execute os cenários planejados e registre o resultado no plano.
  - Conduza sessões com charter (60 a 90 min) e registre notas em tempo real.
  - Rode a automação de regressão no CI a cada mudança.
- **Gate diário:** nenhum cenário crítico parado sem motivo. Teste instável é marcado e tratado no mesmo dia, não ignorado.

## Etapa 5 · Reportar e triar

- **Dono:** QA reporta, time tria
- **Ação:** cada bug vira um JSON com os campos do padrão e passa pela validação.

```powershell
python -m qa_kit bug examples\bug.json --validar
python -m qa_kit bug bugs\BUG-042.json -o bugs\BUG-042.md
```

- **Exit 64** = campo obrigatório faltando ou JSON inválido. Corrija antes de abrir o ticket.
- **Avisos** (ex.: severidade alta sem evidência) não bloqueiam, mas devem ser resolvidos.
- **Triagem (reunião curta, 15 min, 2 ou 3 vezes por semana):** confirmar se é bug, verificar duplicado, definir severidade e prioridade, decidir release.

**Regra:** severidade é do impacto técnico. Prioridade é decisão do PO. Não misture os dois.

## Etapa 6 · Decidir o release

- **Dono:** QA recomenda, PO e time decidem
- **Entrada:** resultado da suíte (JUnit XML), bugs abertos no tracker e o complemento humano (riscos aceitos, verificações, cenários manuais)
- **Ação:** coletar os dados e rodar o gate. Ninguém digita contagem de teste.

```powershell
qa-kit novo release -o checklist-release.md
qa-kit coletar --junit "reports\*.xml" --criticos cenarios-criticos.txt --github dono/app --complemento qa\complemento.json -o release.json
qa-kit release release.json -o relatorio-release.md --historico historico-gate.jsonl
```

O `release.json` coletado leva commit, build, data, fontes e um digest. Se alguém editar o arquivo depois, o gate dá No-go. Dados digitados à mão ainda funcionam para estudo, mas nunca dão Go limpo: carregam a ressalva de origem (ou bloqueio, com `exigir_origem = true`).

| Código | Recomendação | Ação |
|---|---|---|
| 0 | Go | Libera. Registrar o relatório. |
| 1 | Go com ressalvas | Libera só se o PO aceitar os riscos listados e cada risco tiver responsável, mitigação e prazo. |
| 2 | No-go | Não libera. Corrigir os bloqueios e rodar o gate de novo. |
| 64 | Entrada inválida | Campo ausente ou desconhecido, valor incoerente, risco aceito incompleto ou configuração inválida. Corrigir. |

- **Gate:** o relatório de qualidade (`qa-kit novo relatorio`) é anexado à decisão, junto com o `relatorio-release.md` gerado pelo gate.
- **Regra:** o gate não substitui julgamento. Se ele disser Go e o QA souber de um risco que não está nas métricas, o QA registra e a recomendação passa a ser ressalva.

## Etapa 7 · Pós-release

- **Dono:** QA e dev de plantão
- **Ação:**
  - Monitorar erros e feedback nas primeiras 48 horas.
  - Para cada bug que chegou ao usuário (escape), registrar a causa raiz e o que teria pego.
  - Atualizar a matriz de risco com o aprendizado.
- **Métrica chave:** escape rate (ver `metricas/metricas.md`).

---

## Rotina semanal (sugestão)

| Dia | Atividade |
|---|---|
| Segunda | Revisar matriz de risco da sprint. Refinar histórias. |
| Terça e quinta | Triagem de bugs (15 min). |
| Diária | Ver cenários críticos parados. |
| Sexta | Revisar métricas da sprint (cobertura, flakiness, bugs por severidade). |
| Fim de release | Rodar o gate, relatório de qualidade, retrospectiva de qualidade. |

---

## Automação no CI

No repositório do produto, chame o workflow reutilizável [gate-release.yml](../.github/workflows/gate-release.yml) depois do job de testes. Ele baixa o JUnit, conta os bugs nas issues, roda o gate e publica o relatório. Go com ressalvas para em um ambiente com revisores obrigatórios, para o PO aprovar. Detalhes em [09 · Quality gates e guard rails](09-quality-gates-e-guard-rails.md).

O próprio kit passa por esse gate em cada PR (`.github/workflows/qa-kit.yml`).

---

## Checklist de adoção

- [ ] `qa-kit --version` funciona na sua máquina e no pipeline.
- [ ] Existe um `qa-kit.toml` na raiz do produto, e mudanças nele exigem revisão (CODEOWNERS).
- [ ] O manifesto `cenarios-criticos.txt` lista os testes automatizados dos fluxos de risco alto.
- [ ] As labels de severidade existem no tracker e a triagem as aplica.
- [ ] A equipe concordou com a escala de severidade e os limites de risco.
- [ ] O PO sabe que o gate existe e o que cada código significa.
- [ ] Os bugs são registrados no padrão (ou o time aceitou um equivalente).
- [ ] Dados de teste usados nos exemplos e nos bugs são fictícios ou mascarados.
- [ ] Primeiro release com `modo = "relatorio"` no `qa-kit.toml` (o gate informa e não falha o CI), para calibrar os limites.
- [ ] Após 2 releases, revisar os limites com base nos resultados.

## Erros comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| `campos obrigatórios ausentes` | JSON digitado à mão e incompleto | Gerar com `qa-kit coletar`; dado ausente não é zero |
| `digest não confere` | O `release.json` foi editado depois da coleta | Coletar de novo; correção de dado se faz na fonte |
| No-go por bug sem severidade | Issue com label `bug` sem triagem | Triar: aplicar a label de severidade |
| Gate sempre No-go | Contagens erradas (ex.: bugs fechados ainda contados como abertos) | Conferir a fonte dos dados antes de culpar o gate |
| Gate sempre Ressalva por flakiness | Automação instável | Corrigir os testes instáveis; o limite de 5% não deve ser afrouxado sem decisão do time |
| Muitos avisos de evidência | Bugs registrados sem anexo | Exigir evidência no padrão da equipe |
