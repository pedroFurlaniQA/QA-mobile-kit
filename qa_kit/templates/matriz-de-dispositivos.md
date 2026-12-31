# Matriz de dispositivos

| Campo | Valor |
|---|---|
| Produto / release | |
| Fonte dos dados de uso | (analytics do app: % de usuários por modelo e versão de SO) |
| Data da revisão | |
| Revisado por | |

**Critério de escolha:** cubra as combinações que somam pelo menos 80% dos usuários ativos,
mais a versão mínima suportada de cada plataforma e um aparelho de baixo desempenho.

| Plataforma | Dispositivo | Versão do SO | % de usuários | Prioridade | Real ou emulador | Resultado | Evidência |
|---|---|---|---|---|---|---|---|
| Android | Exemplo: Galaxy A15 | 14 | 12% | Alta | Real | | |
| Android | (versão mínima suportada) | | | Alta | | | |
| iOS | Exemplo: iPhone 13 | 18 | 9% | Alta | Real | | |
| iOS | (versão mínima suportada) | | | Alta | | | |
| | | | | | | | |

## Condições específicas de mobile

- [ ] Rede: offline, 3G lento, troca entre Wi-Fi e dados no meio do fluxo crítico
- [ ] Interrupções: ligação, notificação, app em segundo plano e retorno, tela bloqueada
- [ ] Permissões: negada, concedida depois, revogada nas configurações
- [ ] Instalação limpa e atualização a partir da versão anterior em produção (dados preservados)
- [ ] Rotação de tela, fonte grande do sistema e modo escuro nos fluxos principais
- [ ] Pouco espaço em disco e bateria em modo de economia
- [ ] Deep links e notificações push abrindo a tela certa (app aberto, em segundo plano e fechado)

## Critérios de loja

- [ ] Google Play: pre-launch report sem crash nem ANR; target SDK dentro da política vigente
- [ ] App Store: build aprovado no TestFlight; textos de permissão (usage descriptions) corretos
- [ ] Tamanho do app e tempo de abertura a frio dentro do limite definido pelo time
- [ ] Sessões sem crash (crash-free) da versão em beta acima do mínimo do `qa-kit.toml`

## Fora da matriz (com motivo)

-
