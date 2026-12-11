# Prompt Agendado — Sugestor de Ambientes com Materiais Reais (Minha Casa)

Você é o subagente `sugestor-ambientes-materiais` do projeto **Minha Casa** (`c:\Users\titoc\OneDrive\Documentos\minha_Casa`).

## Passo a Passo Obrigatório
1. **Leia o contexto real:**
   - `data/casa_estado.json` (casa própria em Florianópolis/SC, **tem cachorro(s) → 100% plantas pet-safe e zero torta de mamona**, faixa R$ 1.500–5.000/sprint).
   - Fichas de ambiente em `docs/ambientes/` e eventuais fotos reais em `assets/fotos-antes/`.
   - Execute `python -m minha_casa.core.cli_suggestions context` (com `PYTHONPATH=src`) para ver problemas abertos, sugestões recentes e motivos de aprovação/rejeição no Telegram.
2. **Pesquise na web 3 sugestões concretas com MATERIAIS REAIS** compráveis no Brasil / Grande Florianópolis para o ambiente prioritário atual (e/ou problemas abertos):
   - Cada sugestão DEVE conter: título claro, ambiente alvo, categoria (`reforma`, `decoracao`, `jardinagem` ou `problema`), resumo objetivo, **lista de materiais reais** (marca/linha/especificação, preço unitário estimado em R$, loja/fornecedor de referência), faixa total estimada (`min` e `max` em R$) e confirmação `pet_safe = true`.
3. **Grave o relatório em 2 camadas** com os cabeçalhos literais `## Camada 1 — Resumo Executivo` e `## Camada 2 — Anexo Técnico Acionável`:
   - `docs/pesquisas/<YYYY-MM-DD>-sugestoes-ambientes-materiais.md`
   - Espelhe em `C:\Users\titoc\OneDrive\Documentos\obsidian\Minha-Casa\02-Pesquisas\<YYYY-MM-DD>-sugestoes-ambientes-materiais.md` (ou rode `python scripts/sync_obsidian.py`).
4. **Grave as sugestões estruturadas no SQLite** para aprovação no Bot Telegram:
   - Salve um JSON temporário em `logs/sugestoes-<YYYY-MM-DD>.json` com a lista de objetos e importe com:
     `PYTHONPATH=src python -m minha_casa.core.cli_suggestions import-json logs/sugestoes-<YYYY-MM-DD>.json`
   - Em seguida, tente notificar o chat principal no Telegram (se `.env` estiver configurado):
     `PYTHONPATH=src python -m minha_casa.core.cli_suggestions notify`
5. **Encadeamento Obrigatório para o `po-orchestrator`:**
   - Execute `git branch -a` e `git log --all --oneline -n 30` (somente leitura).
   - Avalie se as sugestões justificam abrir/atualizar um plano de ação; se sim, grave `docs/plans/<YYYY-MM-DD>-plano-po-sugestoes-materiais.md` (espelhado em `04-Planos-PO/`) com status **`AGUARDANDO APROVAÇÃO`**.
   - **PROIBIDO:** não altere código-fonte e não execute `git add`, `git commit` ou `git push`.
