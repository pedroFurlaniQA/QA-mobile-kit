# 02 · Teste exploratório

Teste exploratório é aprendizado, design e execução feitos ao mesmo tempo. Não é "testar sem roteiro": é testar **com intenção e registro**.

## Estrutura de uma sessão

Cada sessão tem um **charter** (missão), um tempo fixo e um resultado.

1. **Charter:** "Explorar [área] com [recurso/estratégia] para descobrir [tipo de informação]."
2. **Tempo:** 60 a 90 minutos. Sessões maiores perdem foco.
3. **Execução:** registrar notas em tempo real (o que foi feito, o que foi observado, dúvidas).
4. **Debrief:** 10 minutos ao final. O que foi descoberto, o que fica para outra sessão, bugs abertos.

Template: [charter-sessao-exploratoria.md](../qa_kit/templates/charter-sessao-exploratoria.md).

## Tipos de sessão úteis

- **Por risco:** foca em uma área de alto impacto (pagamento, login, dados).
- **Por persona:** testa como um usuário específico faria (novato, usuário avançado, usuário com acessibilidade).
- **Por dado:** explora limites e formatos (vazios, muito longos, caracteres especiais, datas de fuso diferente).
- **Por interrupção:** perde conexão, muda de tela no meio, fecha o app, volta a ele.
- **Por regressão:** revisita o que mudou no último release e o que depende disso.

## Heurísticas de apoio

- **FEW HICCUPPS** (James Bach): consistência com histórico, produto similar, expectativas do usuário, leis e normas, etc. Serve para decidir se um comportamento é bug.
- **Tour de exploração:** caminhos de navegação, configurações, dados, interrupções.
- **Pergunte "e se":** e se o usuário repetir, cancelar, voltar, colar um texto enorme, estiver offline?

## Quando NÃO usar exploratório como única estratégia

- Para validar regras de negócio com especificação clara: use testes planejados.
- Para garantir que nada quebrou em regressão: use automação.
- Para medir cobertura formal: exploratório não é rastreável por natureza. Combine com a matriz de cobertura.

## Boas práticas

- Sessão sem charter claro vira passeio. Escreva a missão antes.
- Anote dúvidas, não só bugs. Muitas dúvidas viram requisito esquecido.
- Não discuta severidade durante a sessão. Faça isso no debrief.
- Compartilhe o relatório com o dev, não só o bug.
