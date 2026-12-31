# Changelog

## 0.2.0

Mudanças que quebram compatibilidade:

- Python mínimo passa a ser 3.11 (leitura de TOML pela biblioteca padrão).
- O `release.json` usa o schema 2. Todos os campos de contagem são obrigatórios, e há campos novos: `cenarios_criticos_aprovados` e `testes_automatizados_total`. Um arquivo vazio ou incompleto é entrada inválida (antes, `{}` resultava em Go).
- Os templates foram para `qa_kit/templates/` e vão dentro do pacote.
- Dados de release digitados à mão não dão mais Go limpo: carregam ressalva de origem.

Correções:

- `qa-kit novo risco` falhava: o template `matriz-de-risco.md` era ignorado por uma regra do `.gitignore` e nunca entrou no repositório.
- O gate aceitava contagens incoerentes (executados acima dos planejados) e risco aceito com tipos errados ou prazo vencido.
- O workflow interpolava uma entrada do usuário direto no script (injeção de comando).
- Texto livre com `|` ou quebra de linha corrompia as tabelas geradas.
- O comando `qa-kit` instalado não configurava UTF-8 no terminal do Windows.

Novidades:

- `qa-kit coletar`: monta os dados do gate a partir de JUnit XML, issues do GitHub e um complemento humano, com commit, build, fontes e digest.
- `qa-kit.toml`: limites do gate, faixas de risco e labels por projeto. Chave desconhecida é erro.
- Gate: bloqueia cenário crítico reprovado, bug sem triagem, suíte que não rodou, risco aceito vencido, verificação obrigatória ausente, sessões sem crash abaixo do mínimo, dados alterados ou velhos. Modo `relatorio` para calibração.
- `qa-kit release --formato json` e `--historico`; `qa-kit tendencia`.
- `qa-kit guarda` (segredos e dados pessoais) e `qa-kit validar` (arquivos de dados).
- Bug report: campos `id` e `apoio_ia`, campo desconhecido é erro, `--conferir-evidencias`.
- Mobile: template de matriz de dispositivos, verificações de loja, `docs/08-mobile.md`.
- Hooks: pre-commit e pre-push, hook de guard rail para o Claude Code, CODEOWNERS, template de PR, Dependabot.
- CI: lint, formato, tipos, testes em Linux e Windows (Python 3.11 a 3.13) com cobertura mínima de 90%, teste do pacote instalado, e o kit passando pelo próprio gate. Actions fixadas por SHA. Workflow reutilizável `gate-release.yml` com aceite humano para ressalvas.
- `docs/09-quality-gates-e-guard-rails.md`.

## 0.1.0

- Documentos de processo: fluxo de QA, exploratório, reporte de bugs, análise de risco, critérios de release, IA no QA, workflow de uso real.
- Templates: plano de teste, charter, bug report, matriz de risco, checklist de release, relatório de qualidade.
- CLI `qa-kit` (`python -m qa_kit`): comandos `novo`, `bug`, `risco` e `release`, com códigos de saída documentados.
- Gate de release: Go / Go com ressalvas / No-go, com regras em código e testes.
- Skill `qa-planejamento` para o Claude Code.
- Workflow de CI: testes do kit em Python 3.9 e 3.12, e gate de release opcional. Só o No-go e a entrada inválida bloqueiam o job.
- 43 testes automatizados.
