# 05 · Critérios de release

Critérios de release transformam "está pronto?" em uma decisão com base em fatos. O QA recomenda; o time decide.

## Critérios de entrada (antes de começar a testar)

- Build estável e versionado, disponível no ambiente de teste.
- Critérios de aceitação revisados.
- Dados de teste e acessos disponíveis.
- Dependências externas disponíveis (ou mockadas, com registro).

## Critérios de saída (para liberar)

Adapte os limites ao seu produto. Exemplo de base:

- [ ] Todos os cenários **críticos** da matriz de risco executados e aprovados.
- [ ] Zero bugs abertos **sem severidade** (sem triagem, pode haver crítico escondido).
- [ ] Zero bugs **críticos** abertos.
- [ ] Zero bugs **altos** abertos sem contorno aprovado pelo PO.
- [ ] Testes de regressão automatizados passando e estáveis.
- [ ] Nenhum teste automatizado marcado como "ignorado" sem justificativa.
- [ ] Performance dentro do esperado para os fluxos críticos.
- [ ] Segurança: checagens básicas (autenticação, autorização, dados sensíveis) concluídas.
- [ ] Acessibilidade: fluxos principais verificados.
- [ ] Migrações de dados e rollback validados (se aplicável).
- [ ] Monitoramento e alertas configurados para a mudança.

Template: [checklist-release.md](../qa_kit/templates/checklist-release.md).

## Decisão

| Recomendação | Quando |
|---|---|
| **Go** | Critérios de saída atendidos. Riscos residuais conhecidos e aceitos. |
| **Go com ressalvas** | Critérios atendidos com exceções documentadas e aceitas por quem tem autoridade. |
| **No-go** | Critério crítico não atendido, ou risco inaceitável sem mitigação. |

## Risco aceito

Quando o time libera com um problema conhecido, registre:

- O que é o problema e qual o impacto.
- Quem aceitou o risco (nome e papel).
- Plano de mitigação e prazo para correção.
- Monitoramento específico após o release.

Sem esses quatro itens, não é risco aceito, é risco esquecido.

O prazo é verificado pelo gate: **risco aceito com prazo vencido vira bloqueio**. Ou o problema foi corrigido, ou o risco é renegociado com quem tem autoridade.

## O que o gate verifica e o que é evidência humana

| Critério | Fonte | Quem informa |
|---|---|---|
| Testes automatizados (total, falhando, ignorados, flakiness) | JUnit XML | Coletor |
| Cenários críticos automatizados | Manifesto `cenarios-criticos.txt` × JUnit | Coletor |
| Bugs por severidade e sem triagem | Issues do tracker | Coletor |
| Cenários críticos manuais | Complemento | QA |
| Performance, segurança, acessibilidade, rollback, monitoramento | Complemento, com link de evidência | QA / dev |
| Riscos aceitos | Complemento | PO |

Cada verificação tem status `ok` (exige evidência), `nao_se_aplica` (exige justificativa), `pendente` ou `falhou`. As obrigatórias são definidas em `verificacoes_obrigatorias` no `qa-kit.toml`. Regras completas em [09 · Quality gates e guard rails](09-quality-gates-e-guard-rails.md).
