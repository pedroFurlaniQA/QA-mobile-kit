# Checklist de release

| Campo | Valor |
|---|---|
| Release / versão | |
| Data prevista | |
| Responsável QA | |
| Responsável dev | |
| Responsável PO | |

## Entrada

- [ ] Build estável disponível no ambiente de teste
- [ ] Critérios de aceitação revisados
- [ ] Plano de teste aprovado (ou nota de risco, para mudanças pequenas)
- [ ] Dados de teste e acessos disponíveis
- [ ] Dependências externas disponíveis ou mockadas (com registro)

## Funcional

- [ ] Cenários críticos da matriz de risco executados e aprovados
- [ ] Fluxo principal de ponta a ponta validado
- [ ] Regras de negócio alteradas validadas
- [ ] Sessões exploratórias concluídas para áreas de risco alto

## Regressão

- [ ] Suíte automatizada passando e estável
- [ ] Nenhum teste ignorado sem justificativa
- [ ] Bugs anteriores corrigidos continuam corrigidos

## Não funcional

- [ ] Performance dos fluxos críticos dentro do esperado
- [ ] Acessibilidade básica nos fluxos principais
- [ ] Segurança: autenticação, autorização, dados sensíveis
- [ ] Compatibilidade de dispositivos e navegadores alvo (mobile: `qa-kit novo dispositivos`)
- [ ] Mobile: sessões sem crash da versão beta acima do mínimo e critérios de loja atendidos

## Dados e operação

- [ ] Migrações de dados validadas (se aplicável)
- [ ] Plano de rollback definido e testado (se aplicável)
- [ ] Monitoramento e alertas configurados
- [ ] Feature flags definidas e testadas (se aplicável)

## Bugs

- [ ] Zero bugs abertos sem severidade (triagem em dia)
- [ ] Zero críticos abertos
- [ ] Zero altos abertos sem contorno aprovado pelo PO
- [ ] Bugs médios e baixos listados com ação decidida

## Decisão

- Dados do gate vieram do coletor (`qa-kit coletar`), com commit e build: sim / não
- Recomendação do QA: Go / Go com ressalvas / No-go
- Riscos aceitos (com responsável, mitigação e prazo):
- Decisão final (time / PO):
- Data:
