# 07 · Workflow de uso real

Este é o fluxo para usar o kit no dia a dia, de uma história até a decisão de release. Cada etapa tem **dono**, **entrada**, **comando**, **saída** e **gate** (o ponto em que o trabalho para se não estiver pronto).

Pré-requisito: Python 3.9 ou superior e a pasta do repositório. Sem dependências externas.

```powershell
cd "C:\Users\Pedro\Documents\QA\POC's\qa-quality-kit"
python -m pytest -q          # confirma que o kit está saudável antes de usar
```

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
- **Entrada:** métricas reais da release, coletadas no fim da execução
- **Ação:** preencher o JSON com contagens reais e rodar o gate.

```powershell
python -m qa_kit novo release -o checklist-release.md
python -m qa_kit release examples\release.json -o relatorio-release.md
```

| Código | Recomendação | Ação |
|---|---|---|
| 0 | Go | Libera. Registrar o relatório. |
| 1 | Go com ressalvas | Libera só se o PO aceitar os riscos listados e cada risco tiver responsável, mitigação e prazo. |
| 2 | No-go | Não libera. Corrigir os bloqueios e rodar o gate de novo. |
| 64 | Entrada inválida | O JSON tem campo desconhecido, valor negativo ou risco aceito incompleto. Corrigir. |

- **Gate:** o relatório de qualidade (`templates/relatorio-de-qualidade.md`) é anexado à decisão.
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

O workflow `.github/workflows/qa-kit.yml` faz duas coisas: roda os testes do próprio kit em cada push e, quando você fornecer o arquivo de métricas, roda o gate de release. O gate falha o job no No-go.

Para usar o gate com dados reais, gere o `release.json` a partir do seu pipeline (contagem de bugs no Jira ou GitHub, resultado dos testes, flakiness) e envie como artefato.

---

## Checklist de adoção

- [ ] `python -m pytest -q` passa na sua máquina.
- [ ] A equipe concordou com a escala de severidade e os limites de risco.
- [ ] O PO sabe que o gate existe e o que cada código significa.
- [ ] Os bugs são registrados no padrão (ou o time aceitou um equivalente).
- [ ] Dados de teste usados nos exemplos e nos bugs são fictícios ou mascarados.
- [ ] Primeiro release usado com o gate em modo de relatório (sem falhar o CI), para calibrar os limites.
- [ ] Após 2 releases, revisar os limites com base nos resultados.

## Erros comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| `template não encontrado` | Comando rodado fora da pasta do repositório | Rodar a partir de `qa-quality-kit` |
| Gate sempre No-go | Contagens erradas (ex.: bugs fechados ainda contados como abertos) | Conferir a fonte dos dados antes de culpar o gate |
| Gate sempre Ressalva por flakiness | Automação instável | Corrigir os testes instáveis; o limite de 5% não deve ser afrouxado sem decisão do time |
| Muitos avisos de evidência | Bugs registrados sem anexo | Exigir evidência no padrão da equipe |
