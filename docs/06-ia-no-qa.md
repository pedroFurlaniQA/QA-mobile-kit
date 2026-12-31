# 06 · IA no QA

IA pode acelerar parte do trabalho de QA. Ela **não** deve decidir qualidade sozinha.

## Onde ajuda

- **Gerar rascunhos:** casos de teste, cenários de Gherkin, perguntas para o refinamento, checklists. O QA revisa e ajusta.
- **Revisar critérios de aceitação:** encontrar ambiguidades, lacunas e casos de borda que ficaram de fora.
- **Apoiar exploratório:** sugerir variações de dados, interrupções e cenários "e se" a partir do charter.
- **Analisar logs e crashes:** agrupar erros parecidos e sugerir causas prováveis para investigar.
- **Padronizar reportes:** transformar anotações brutas em bug report no template.
- **Resumir resultados:** montar o relatório de qualidade a partir dos dados da execução.
- **Gerar dados de teste** realistas (sem dados reais de usuários).

## Onde NÃO deve decidir sozinha

- **Go / no-go de release.** A decisão precisa de responsabilidade humana.
- **Severidade e prioridade finais.** Dependem de contexto de negócio.
- **Aceite de risco.** Precisa de quem tem autoridade.
- **Validar comportamento como correto** sem uma especificação ou critério de referência.
- **Qualquer coisa com dado sensível** colado em ferramenta externa. Não cole senhas, tokens, dados pessoais ou dados de produção.

## Limites práticos

- **Não determinismo:** a mesma pergunta pode gerar respostas diferentes. Uma execução que "não achou bug" não prova que não há bug.
- **Falso positivo:** o modelo pode apontar problemas que não existem. Todo achado precisa de reprodução humana.
- **Falso negativo:** o modelo pode deixar passar problemas. Não substitui testes planejados nem exploratório humano.
- **Contexto limitado:** a IA não conhece o histórico do time se você não fornecer.

## Princípios de uso

1. **Humano no loop.** Toda saída de IA que vira ação passa por revisão.
2. **Rastreabilidade.** Registre que parte foi gerada ou apoiada por IA, para auditoria. No bug em JSON, use `"apoio_ia": true`: o validador exige evidência, porque achado de IA é hipótese até alguém reproduzir.
3. **Dados protegidos.** Use dados fictícios ou anonimizados.
4. **Medir o ganho.** Se a IA não economiza tempo real ou não melhora a qualidade do resultado, não use por hábito.

## Guard rails para agentes de IA neste repositório

O hook `.claude/hooks/guarda_ia.py` roda antes de cada ação do Claude Code e aplica estas regras em código, não em confiança:

- **Bloqueia** leitura e escrita em `dados-reais/`, `.env` e arquivos de credencial.
- **Bloqueia** comandos que furam os gates: `--no-verify`, `pre-commit uninstall`, `git push --force`.
- **Pede confirmação humana** para editar a régua do gate: `qa-kit.toml`, `cenarios-criticos.txt` e `CODEOWNERS`.

## Automação de testes

Ferramentas de automação (Maestro, Appium, Playwright, Cypress) continuam sendo a base para regressão. Agentes de IA que exploram o app, como o [mobile-agent-testers](https://github.com/pierridotite/mobile-agent-testers), são úteis para achar o que ninguém pensou em testar, mas:

- As execuções não são determinísticas. Trate achados como hipóteses a confirmar.
- Use-os como complemento, em modo não bloqueante, até o time confiar nos resultados.
- Acompanhe a taxa de falso positivo ao longo do tempo.
