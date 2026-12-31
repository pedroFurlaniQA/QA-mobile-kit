# Changelog

## 0.1.0

- Documentos de processo: fluxo de QA, exploratório, reporte de bugs, análise de risco, critérios de release, IA no QA, workflow de uso real.
- Templates: plano de teste, charter, bug report, matriz de risco, checklist de release, relatório de qualidade.
- CLI `qa-kit` (`python -m qa_kit`): comandos `novo`, `bug`, `risco` e `release`, com códigos de saída documentados.
- Gate de release: Go / Go com ressalvas / No-go, com regras em código e testes.
- Skill `qa-planejamento` para o Claude Code.
- Workflow de CI: testes do kit em Python 3.9 e 3.12, e gate de release opcional. Só o No-go e a entrada inválida bloqueiam o job.
- 43 testes automatizados.
