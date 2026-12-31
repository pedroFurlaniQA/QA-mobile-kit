# 08 · QA mobile

Um app mobile falha de formas que um sistema web não falha: o aparelho é do usuário, a rede cai, o sistema interrompe o app e a correção depende de revisão da loja. Este documento lista o que muda no processo.

## O que muda em cada etapa

| Etapa | O que acrescentar |
|---|---|
| Risco | Probabilidade sobe com fragmentação (muitos modelos e versões de SO), uso de sensores, permissões e execução em segundo plano. Impacto sobe porque o rollback não é imediato. |
| Planejamento | Matriz de dispositivos baseada no uso real (`qa-kit novo dispositivos`). |
| Execução | Condições de rede, interrupções, permissões, instalação limpa e atualização. |
| Release | Sessões sem crash da versão beta, critérios de loja e liberação em etapas. |
| Pós-release | Acompanhar crash e ANR por versão; pausar a liberação em etapas se piorar. |

## Matriz de dispositivos

Escolha pelo uso real, não pelo aparelho que está na mesa:

1. Combinações de modelo e versão de SO que somam pelo menos 80% dos usuários ativos.
2. A versão mínima suportada de cada plataforma.
3. Um aparelho de baixo desempenho (pouca memória, tela pequena).

Use aparelho real para os fluxos críticos. Emulador serve para regressão ampla, mas não reproduz bem câmera, biometria, notificação push, desempenho e comportamento de bateria.

## Rollback em mobile

Não existe "voltar a versão" para quem já atualizou. Planeje antes:

- **Liberação em etapas** (staged rollout no Google Play, phased release na App Store): comece com uma fração pequena e acompanhe crash-free.
- **Feature flags remotas** para desligar a funcionalidade nova sem publicar outra versão.
- **Compatibilidade da API** com a versão anterior do app, que continua em uso por semanas.
- **Migração de dados local** testada na atualização a partir da versão em produção, não só em instalação limpa.

No gate, registre isso na verificação `rollback` do complemento, com evidência.

## Gate para mobile

No `qa-kit.toml` do produto (exemplo em [examples/qa-kit.toml](../examples/qa-kit.toml)):

```toml
[gate]
min_crash_free = 0.995
verificacoes_obrigatorias = ["performance", "seguranca", "acessibilidade", "rollback", "monitoramento", "matriz_dispositivos", "criterios_loja"]
```

- `taxa_crash_free` vem do painel de crashes da versão beta (Firebase Crashlytics, App Store Connect) e entra pelo complemento. Abaixo do mínimo, ou não informada, o gate bloqueia.
- `matriz_dispositivos` e `criterios_loja` são verificações com evidência: o arquivo da matriz preenchido e o resultado do pre-launch report ou do TestFlight.

## Automação

O coletor lê JUnit XML, formato que as ferramentas de mobile exportam:

| Ferramenta | Como gerar JUnit |
|---|---|
| Maestro | `maestro test --format junit --output reports/maestro.xml fluxos/` |
| Appium (pytest, JUnit, WebdriverIO) | Relatório JUnit do runner usado |
| Espresso / testes instrumentados (Gradle) | `build/outputs/androidTest-results/**/*.xml` |
| XCUITest | Converter o `.xcresult` para JUnit (por exemplo, com `xcresultparser`) |

Testes de interface em aparelho são instáveis por natureza. Rode os que falharam de novo e entregue todos os arquivos ao coletor: teste que falha e depois passa conta como **instável**, entra na taxa de flakiness e não some da conta.
