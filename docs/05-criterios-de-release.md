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
- [ ] Zero bugs **críticos** abertos.
- [ ] Zero bugs **altos** abertos sem contorno aprovado pelo PO.
- [ ] Testes de regressão automatizados passando e estáveis.
- [ ] Nenhum teste automatizado marcado como "ignorado" sem justificativa.
- [ ] Performance dentro do esperado para os fluxos críticos.
- [ ] Segurança: checagens básicas (autenticação, autorização, dados sensíveis) concluídas.
- [ ] Acessibilidade: fluxos principais verificados.
- [ ] Migrações de dados e rollback validados (se aplicável).
- [ ] Monitoramento e alertas configurados para a mudança.

Template: [checklist-release.md](../templates/checklist-release.md).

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
