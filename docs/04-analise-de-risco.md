# 04 · Análise de risco

Não dá para testar tudo com a mesma profundidade. A análise de risco define **onde colocar o esforço**.

## Como calcular

Para cada funcionalidade ou fluxo:

- **Impacto** (1 a 5): o que acontece com o usuário ou negócio se falhar?
- **Probabilidade** (1 a 5): quão provável é uma falha? (complexidade, mudança recente, integração, histórico de bugs)
- **Risco = Impacto × Probabilidade**

| Risco | Faixa | Esforço de teste sugerido |
|---|---|---|
| Alto | 15 a 25 | Teste planejado completo + sessão exploratória + automação de regressão |
| Médio | 8 a 14 | Teste planejado dos cenários principais + exploratório leve |
| Baixo | 1 a 7 | Smoke test e verificação de regressão básica |

Template: [matriz-de-risco.md](../qa_kit/templates/matriz-de-risco.md).

## Fatores que aumentam a probabilidade

- Código novo ou reescrito recentemente.
- Muitas dependências (APIs, serviços, terceiros).
- Regras de negócio complexas ou pouco documentadas.
- Alta frequência de mudança.
- Histórico de bugs na área.
- Pouca cobertura de teste automatizado.

## Fatores que aumentam o impacto

- Dinheiro, dados pessoais, segurança, autenticação.
- Fluxo principal do produto (a "jornada crítica").
- Compliance e obrigações legais.
- Muitos usuários afetados.
- Reputação e confiança.

## Revisão

A matriz não é fixa. Revise:

- A cada release (o que mudou?).
- Depois de cada bug em produção (o que escapou e por quê?).
- Quando o time entrar em uma área nova.
