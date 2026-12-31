# Métricas de qualidade

Métrica existe para **orientar decisão**. Se ninguém muda nada com base nela, tire da lista.

Regra geral: defina a métrica, a fórmula, a fonte de dados, a frequência e **o que fazer quando ela sair do esperado**. Métricas são para o time, não para ranquear pessoas.

## Métricas recomendadas

### Eficácia (o processo encontra problemas?)

| Métrica | Fórmula | Interpretação |
|---|---|---|
| **Defect Escape Rate** (escape) | Bugs encontrados em produção ÷ (bugs em teste + bugs em produção) × 100 | Quanto menor, melhor. Principal indicador de eficácia do teste. |
| **Bugs por severidade encontrados antes do release** | Contagem por severidade no período | Tendência importa mais que valor absoluto. |
| **Densidade de bugs** | Bugs ÷ tamanho da funcionalidade (histórias, pontos, telas) | Ajuda a comparar áreas. Use com cuidado. |

### Cobertura (o que foi testado?)

| Métrica | Fórmula | Interpretação |
|---|---|---|
| **Cobertura de cenários críticos** | Cenários críticos executados ÷ cenários críticos planejados | Deve ser 100% antes do release. |
| **Cobertura de requisitos/histórias** | Histórias com teste ÷ histórias do release | Mostra lacunas de rastreabilidade. |
| **Cobertura de código** | Linhas/ramos executados ÷ total | Métrica de apoio. Alta cobertura não garante teste bom. |

### Eficiência (o processo é sustentável?)

| Métrica | Fórmula | Interpretação |
|---|---|---|
| **Taxa de bugs reabertos** | Bugs reabertos ÷ bugs corrigidos | Alta = correções incompletas ou critério mal definido. |
| **Tempo médio de correção** (por severidade) | Média do tempo entre abertura e fechamento | Indica gargalo no fluxo do time. |
| **Tempo de ciclo de teste** | Início da execução até recomendação | Indica gargalo de QA. |

### Estabilidade da automação

| Métrica | Fórmula | Interpretação |
|---|---|---|
| **Taxa de flakiness** | Execuções com resultado inconsistente ÷ total de execuções | Acima de ~5% exige ação imediata. |
| **Testes ignorados** | Quantidade de testes desabilitados | Crescendo = dívida técnica de teste. |
| **Tempo da suíte de regressão** | Duração total da execução | Crescendo sem motivo = revisar paralelização e escopo. |

### Processo exploratório

| Métrica | Fórmula | Interpretação |
|---|---|---|
| **Bugs por sessão** | Bugs ÷ sessões | Ajuda a avaliar onde explorar mais. Não é meta. |
| **Proporção de dúvidas** | Dúvidas ÷ notas da sessão | Muitas dúvidas = requisito incompleto. |

### Falso positivo (útil para ferramentas de IA e automação)

| Métrica | Fórmula | Interpretação |
|---|---|---|
| **Taxa de falso positivo** | Achados não confirmados ÷ total de achados | Acompanhe por ferramenta. Alta = não confiar no resultado sem revisão. |

### Mobile

| Métrica | Fórmula | Interpretação |
|---|---|---|
| **Sessões sem crash** (crash-free) | Sessões sem crash ÷ total de sessões da versão | Mínimo definido em `min_crash_free` no `qa-kit.toml`. Abaixo dele o gate bloqueia. |
| **Cobertura da matriz de dispositivos** | Combinações de prioridade alta testadas ÷ planejadas | Deve ser 100% antes do release. |

## De onde vêm os números

O comando `qa-kit release --historico historico-gate.jsonl` grava uma linha por avaliação e `qa-kit tendencia historico-gate.jsonl` mostra a evolução: recomendação, bloqueios, testes falhando, ignorados e flakiness por release, além de quantas avaliações usaram dados digitados à mão.

## Métricas a evitar

- **Número de bugs encontrados por QA** como meta individual. Incentiva relatar bug fraco e desencoraja testar bem.
- **Número de casos de teste executados** como indicador de qualidade. Quantidade não é qualidade.
- **Cobertura de código como meta fixa** sem olhar o que é testado.

## Frequência sugerida

- **Por sprint:** cobertura de cenários, bugs por severidade, flakiness.
- **Por release:** escape rate, bugs reabertos, tempo de ciclo, recomendação.
- **Trimestral:** tendências e revisão do processo.
