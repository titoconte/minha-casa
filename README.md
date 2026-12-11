# Minha Casa — Melhoria Contínua, Pequenas Reformas, Decoração & Jardinagem

Workspace estruturado para planejar, simular visualmente, orçar e executar melhorias residenciais com apoio de subagentes especializados, pesquisadores recorrentes e espelhamento automático no Segundo Cérebro (Obsidian).

## Pilares do Projeto
1. **Pequenas Reformas (`arquiteto-reformas-diy`):** reparos estruturados, pintura/umidade/maresia, iluminação, marcenaria leve, ferragens, organização de execução por sprint sem travar a casa.
2. **Decoração & Espaço (`curador-decoracao-espacial`):** paleta de cores, circulação, iluminação cênica, curadoria de móveis/objetos e simulações visuais **Antes/Depois** a partir de fotos reais dos cômodos.
3. **Jardinagem & Paisagismo (`paisagista-jardim-floripa`):** espécies adequadas ao clima de Florianópolis/SC (insolação, vento, umidade/maresia), substratos, horta/ervas, vasos e calendário de rega/adubação.

## Estrutura do Projeto
- `.agents/rules/subagent_orchestration.md` — Regras oficiais de orquestração e fluxo encadeado dos subagentes.
- `.agents/skills/` — Catálogo de 8 subagentes/skills (PO, Radar Semanal, Auditor UX/UI, Reformas DIY, Decoração, Paisagismo Floripa, Pesquisador de Preços/Fornecedores e QA).
- `data/casa_estado.json` — Fonte estruturada (*Contract-First*) de cômodos, melhorias, orçamento e catálogo de plantas.
- `assets/` — Fotos reais dos ambientes (`fotos-antes/`), conceitos visuais gerados (`simulacoes-depois/`) e medidas/plantas (`plantas-baixas/`).
- `docs/` — Documentação viva (ambientes, pesquisas em 2 camadas, auditorias UX/UI e planos do PO), espelhada no Obsidian.
- `public/` — Portal estático publicado pela **Vercel** (`vercel.json`), gerado automaticamente a partir de `docs/plans/*.html` (sem expor fotos reais, banco SQLite ou `.env`).
- `scripts/` — Espelhamento Obsidian (`sync_obsidian.py`), gerador do portal Vercel (`build_public_portal.py`), runners semanais `agy.exe --print` e instaladores no Agendador de Tarefas do Windows.
- `tests/` — Suíte automatizada de validação de contratos, estrutura de subagentes e sincronia com o Obsidian.

## Conexão com o Obsidian
- **Vault espelhado:** `C:\Users\titoc\OneDrive\Documentos\obsidian\Minha-Casa\`
- **Índice do vault:** `C:\Users\titoc\OneDrive\Documentos\obsidian\Minha-Casa\00-INDEX.md`
- **Sincronização manual:** `python scripts/sync_obsidian.py`
- **Atualizar portal estático (Vercel):** `python scripts/build_public_portal.py`
- **Validação/Testes:** `python -m unittest discover -s tests -v`
