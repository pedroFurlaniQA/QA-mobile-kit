# 03 · Reporte de bugs

Um bug report bom economiza o tempo do dev e do QA. Ele precisa responder: **o que aconteceu, onde, como reproduzir, o que era esperado e qual o impacto.**

## Campos essenciais

| Campo | Pergunta que responde |
|---|---|
| Título | Qual o comportamento errado, em uma frase? |
| Ambiente | Onde aconteceu? (versão, build, SO, dispositivo, navegador, ambiente) |
| Pré-condições | Que estado ou dados são necessários? |
| Passos | Como reproduzir, do início ao fim, sem pular etapas? |
| Resultado obtido | O que aconteceu de fato? |
| Resultado esperado | O que deveria acontecer e por quê (critério, regra, referência)? |
| Evidências | Print, vídeo, log, request/response, dados usados |
| Severidade | Qual o impacto técnico? |
| Prioridade | Quando deve ser corrigido? |
| Reprodutibilidade | Sempre, às vezes, uma vez? |

## Severidade ≠ Prioridade

- **Severidade:** impacto no sistema e no usuário. Ex.: crash, perda de dados, bloqueio de fluxo.
- **Prioridade:** ordem de correção, decidida com o PO. Um bug de baixa severidade pode ser alta prioridade (ex.: erro de texto no lançamento) e vice-versa.

Escala sugerida para severidade:

- **Crítica:** perda de dados, falha de segurança, sistema fora do ar, bloqueio total de fluxo principal.
- **Alta:** fluxo principal quebrado sem contorno.
- **Média:** fluxo quebrado com contorno, ou problema visível em fluxo secundário.
- **Baixa:** problema cosmético ou pequeno, sem impacto na tarefa.

## Boas práticas

- **Um bug por reporte.** Se houver dois problemas, são dois tickets.
- **Passos reproduzíveis por outra pessoa.** Teste lendo o próprio reporte como se fosse o dev.
- **Separe fato de hipótese.** "Vi X" é fato. "Acho que é Y" é hipótese, e pode ir em comentário.
- **Não culpe pessoas nem use tom de julgamento.**
- **Evidência é obrigatória** para bugs de UI e de integração.
- **Inclua o dado usado** (sem expor dado sensível; use dado de teste ou mascarado).

Template: [bug-report.md](../qa_kit/templates/bug-report.md).

## Triagem

Na triagem, o time decide:

1. O bug é real? (reproduz? é comportamento esperado?)
2. Já existe ticket duplicado?
3. Qual a severidade e a prioridade?
4. Em qual release entra, ou fica para o backlog?
