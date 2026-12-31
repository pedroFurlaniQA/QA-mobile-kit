# 01 · Processo de QA

Fluxo de qualidade do refinamento ao release. Cada etapa tem uma saída concreta.

```
Refinamento → Planejamento → Execução → Reporte → Decisão de release → Pós-release
```

## 1. Refinamento

**Objetivo:** entender a história antes de codar.

- Levantar critérios de aceitação ambíguos e perguntar ao PO antes, não depois.
- Identificar **riscos** (ver [análise de risco](04-analise-de-risco.md)).
- Identificar dependências: integrações, dados, ambientes, feature flags.
- Definir o que é **testável** e o que precisa de teste automatizado, exploratório ou ambos.

**Saída:** critérios de aceitação revisados e nota de risco na história.

## 2. Planejamento

**Objetivo:** decidir o que será testado, com que profundidade e em quanto tempo.

- Escrever o [plano de teste](../qa_kit/templates/plano-de-teste.md) para mudanças médias e grandes. Para mudanças pequenas, basta a nota de risco.
- Definir **escopo** e, explicitamente, **o que não será testado** e por quê.
- Montar a matriz de cobertura: quais cenários são críticos, quais são secundários.
- Combinar ambientes, dados de teste e acessos com antecedência.

**Saída:** plano de teste curto (ou nota) aprovado pelo time.

## 3. Execução

**Objetivo:** encontrar o que os critérios não previram.

- Testes **planejados**: validam o que foi especificado (critérios, regras, fluxos).
- Testes **exploratórios** em [sessões com charter](02-teste-exploratorio.md): investigam riscos e comportamentos inesperados.
- Testes **automatizados**: garantem regressão. Devem ser estáveis. Teste instável não é teste, é ruído.
- Registrar evidências (prints, logs, dados usados) durante a execução, não depois.

**Saída:** resultados por cenário e bugs registrados.

## 4. Reporte

**Objetivo:** tornar o estado da qualidade visível para o time.

- Bugs seguem o [padrão de reporte](03-reporte-de-bugs.md). Severidade e prioridade são coisas diferentes.
- Resumo diário ou por sprint com: o que foi testado, o que está bloqueado, riscos abertos.
- Bugs de regressão recorrentes viram tema de discussão, não só ticket.

**Saída:** bugs triados e relatório de qualidade atualizado.

## 5. Decisão de release

**Objetivo:** dar uma recomendação clara de go / no-go.

- Aplicar os [critérios de release](05-criterios-de-release.md).
- O QA **recomenda**. Quem decide o release é o time, com o dono do produto.
- Se houver risco aceito, registrar quem aceitou, o quê e por quê.

**Saída:** recomendação registrada no [relatório de qualidade](../qa_kit/templates/relatorio-de-qualidade.md).

## 6. Pós-release

- Monitorar erros e feedback nas primeiras horas/dias (logs, crash reports, suporte).
- Analisar **escapes**: bugs que chegaram ao usuário. Por que passaram? O que muda no processo?
- Atualizar a matriz de risco e os testes de regressão com o que aprendeu.

**Saída:** lições registradas e, quando couber, ações no processo.

## Papéis

| Papel | Responsabilidade principal em qualidade |
|---|---|
| QA | Planejar, executar, reportar e recomendar |
| Dev | Testes unitários e de integração, correção de bugs |
| PO / Produto | Critérios de aceitação, prioridade, aceite de risco |
| Time | Qualidade como responsabilidade compartilhada |
