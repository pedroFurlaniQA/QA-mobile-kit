# 09 · Quality gates e guard rails

Um processo de qualidade só vale em produção se as regras forem aplicadas por máquina, nos pontos certos, e se for difícil contorná-las sem deixar rastro. Este documento descreve as camadas, o que cada uma barra e quem pode mudar a régua.

## Princípios

1. **Ausência de dado nunca vira aprovação.** Campo faltando é entrada inválida. Zero cenários planejados é bloqueio. Suíte que não rodou é bloqueio.
2. **Na dúvida, bloqueia.** Bug sem severidade conta como possível crítico. Achado ambíguo do guarda continua bloqueando até alguém provar que é falso alarme.
3. **Número de teste não se digita.** Vem do JUnit e do tracker. Pessoas informam só o que só pessoas sabem, e isso fica marcado no relatório.
4. **A régua tem dono.** Limites ficam em arquivo versionado, com revisão obrigatória.
5. **O gate recomenda, a pessoa decide.** Ressalva exige aceite humano registrado.

## Camadas

| Camada | Quando roda | O que barra | Onde está |
|---|---|---|---|
| Hook da IA | Antes de cada ação do Claude Code | Ler ou escrever dados reais e segredos; pular hooks; mudar a régua sem confirmação | `.claude/hooks/guarda_ia.py` |
| pre-commit | Antes do commit | Segredo ou CPF válido, formatação, lint, tipos, arquivo de dados inválido | `.pre-commit-config.yaml` |
| pre-push | Antes do push | Teste falhando, cobertura abaixo de 90% | `.pre-commit-config.yaml` |
| CI do PR | Em cada pull request | Tudo acima, em Linux e Windows, Python 3.11 a 3.13; pacote que não instala; o próprio gate | `.github/workflows/qa-kit.yml` |
| Revisão | Antes do merge | Mudança na régua sem aprovação do dono | `.github/CODEOWNERS` |
| Gate de release | Antes de publicar | Critérios de saída não atendidos | `qa-kit release` |
| Aceite humano | Go com ressalvas | Liberar com risco sem alguém responsável aprovar | Ambiente `release-com-ressalvas` |

Instalar os hooks locais:

```powershell
pip install -e ".[dev]"
pre-commit install --hook-type pre-commit --hook-type pre-push
```

## Regras do gate de release

### Bloqueios (No-go, código 2)

- Bug crítico aberto.
- Bug alto aberto sem contorno aprovado.
- Bug aberto sem severidade (sem triagem).
- Nenhum cenário crítico planejado.
- Cenário crítico planejado e não executado.
- Cenário crítico executado e reprovado.
- Nenhum teste automatizado executado.
- Teste automatizado falhando.
- Risco aceito com prazo vencido.
- Verificação obrigatória ausente ou pendente; qualquer verificação com status `falhou`.
- Sessões sem crash abaixo do mínimo, ou não informadas quando há mínimo.
- Dados alterados depois da coleta (digest não confere).
- Dados mais velhos que `max_idade_horas`, ou com data no futuro.
- Dados sem origem, quando `exigir_origem = true`.

### Ressalvas (Go com ressalvas, código 1)

- Bug alto com contorno aprovado.
- Risco aceito dentro do prazo.
- Flakiness acima de `limite_flakiness`.
- Testes ignorados acima de `max_testes_ignorados`.
- Dados digitados à mão, quando `exigir_origem = false`.

### Entrada inválida (código 64)

Campo obrigatório ausente, campo desconhecido, tipo errado, contagens incoerentes (executados acima dos planejados, aprovados acima dos executados), risco aceito sem os quatro campos ou com prazo fora do formato `AAAA-MM-DD`, verificação `ok` sem evidência, configuração com chave desconhecida.

## Configuração: `qa-kit.toml`

| Chave | Padrão | Efeito |
|---|---|---|
| `gate.modo` | `"bloqueante"` | `"relatorio"` mostra a recomendação real, mas sai com 0. Use nas duas primeiras releases para calibrar. |
| `gate.limite_flakiness` | `0.05` | Acima disso, ressalva. |
| `gate.max_testes_ignorados` | `0` | Acima disso, ressalva. |
| `gate.exigir_origem` | `false` | `true` em pipeline: dado sem commit, build, fontes e digest bloqueia. |
| `gate.max_idade_horas` | `0` (desligado) | Dados mais velhos bloqueiam. |
| `gate.min_crash_free` | `0` (desligado) | Mínimo de sessões sem crash. |
| `gate.verificacoes_obrigatorias` | `[]` | Nomes das verificações que precisam estar `ok` ou `nao_se_aplica`. |
| `risco.alto`, `risco.medio` | `15`, `8` | Faixas da matriz de risco. |
| `github.label_*` | `bug`, `sev:critica`, `sev:alta`, `sev:media`, `sev:baixa`, `contorno-aprovado` | Labels usadas na contagem de bugs. |

Chave ou seção desconhecida é erro. Um limite digitado errado não pode virar "limite padrão" em silêncio.

## Coleta de dados

```powershell
qa-kit coletar --junit "reports\*.xml" --criticos cenarios-criticos.txt --github dono/app --complemento qa\complemento.json -o release.json
```

- **JUnit:** aceita vários arquivos. O mesmo teste em mais de um arquivo é tratado como reexecução: falhou e depois passou conta como instável; falhou em todas conta como falha.
- **Cenários críticos:** o manifesto lista os ids `classname::name`. Planejado é estar no manifesto. Se o teste for apagado, renomeado ou ignorado, ele conta como não executado e o gate bloqueia.
- **GitHub:** conta issues abertas com a label de bug, por label de severidade. O token vem de `GITHUB_TOKEN` e só precisa de leitura de issues.
- **Complemento:** riscos aceitos, verificações, sessões sem crash e cenários críticos manuais. Não aceita resultado de teste automatizado. Se houver tracker, também não aceita contagem de bugs.
- **Origem:** commit, build, data, fontes e a lista de campos informados por pessoas vão no arquivo, com um digest.

O coletor nunca preenche zero por omissão. Sem `--github` e sem bugs no complemento, a coleta falha.

Outro tracker (Jira, Linear): gere as três contagens de bugs no seu pipeline e passe pelo complemento. Elas aparecem no relatório como informadas por pessoas, o que é verdade até existir um coletor para esse tracker.

### Limite do digest

O digest detecta edição acidental ou "ajuste" manual depois da coleta. Não é assinatura: quem edita o arquivo pode recalcular o digest. A garantia forte vem do pipeline: o `release.json` é gerado e consumido no mesmo workflow, como artefato, e nunca é commitado. Por isso `/release.json` está no `.gitignore` e o gate do CI usa `max_idade_horas`.

## Gate no pipeline do produto

```yaml
jobs:
  testes:
    # roda a suíte e publica o JUnit como artefato "junit"
  gate:
    needs: testes
    permissions:
      contents: read
      issues: read
    uses: pedroFurlaniQA/QA-mobile-kit/.github/workflows/gate-release.yml@<SHA do commit do kit>
    with:
      artefato-junit: junit
      complemento: qa/complemento.json
      versao-kit: <mesmo SHA>
  publicar:
    needs: gate
    # só roda se o gate passou e, havendo ressalvas, se alguém aprovou
```

Para o aceite humano funcionar, crie o ambiente `release-com-ressalvas` em Settings > Environments e defina revisores obrigatórios (o PO ou quem decide o release). Sem revisores configurados, o job passa direto e a ressalva fica sem dono.

## Guarda de dados sensíveis

`qa-kit guarda ARQUIVOS` barra, com código 3:

- tokens do GitHub, chaves da AWS, do Google e do Slack, chaves privadas e JWT;
- CPF com dígitos verificadores válidos (dado de teste deve ser inválido ou mascarado);
- arquivos em `dados-reais/`, `.env` e arquivos de credencial (`.pem`, `.keystore`, `.p12`).

Para liberar uma linha que é comprovadamente falso alarme, termine-a com `qa-kit: permitir`. O marcador vale só para aquela linha e aparece no diff, para o revisor ver. Na dúvida, o achado continua bloqueando.

O guarda cobre padrões conhecidos. Ele não substitui um scanner de segredos no servidor (por exemplo, o secret scanning com push protection do GitHub), que deve ficar ligado.

## Configurações do repositório que completam os gates

Estas não ficam em arquivo; quem administra o repositório precisa ligar:

- [ ] Proteção da branch `main`: PR obrigatório, checks do workflow `qa-kit` obrigatórios, sem push direto.
- [ ] "Require review from Code Owners" ligado.
- [ ] Secret scanning e push protection ligados.
- [ ] Ambiente `release-com-ressalvas` com revisores obrigatórios (no repositório do produto).
- [ ] Labels de severidade criadas no tracker.

## Como mudar a régua

1. Abra um PR alterando o `qa-kit.toml` (ou o manifesto de cenários críticos) e explique o motivo com dados: o histórico do gate (`qa-kit tendencia`) mostra o efeito do limite atual.
2. O dono listado no CODEOWNERS aprova.
3. Registre a mudança no CHANGELOG do produto.

Afrouxar limite para "passar hoje" não é calibração. Se o release precisa sair com um problema conhecido, o caminho é o risco aceito, com responsável, mitigação e prazo.
