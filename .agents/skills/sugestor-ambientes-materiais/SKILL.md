---
name: sugestor-ambientes-materiais
description: Pesquisador agendado que cruza os ambientes reais da casa (data/casa_estado.json, fotos em assets/fotos-antes/ e problemas abertos no SQLite) com pesquisa web de materiais reais no Brasil/Florianópolis, gerando sugestões prontas para aprovação no Bot Telegram e encadeando no po-orchestrator.
---

# Sugestor de Ambientes com Materiais Reais — Minha Casa

## Frequência e Gatilho
- Executado **2x por semana** via Agendador de Tarefas do Windows (`scripts/run_sugestor_ambientes_materiais.ps1` + `scripts/install_sugestor_ambientes_materiais_schedule.ps1`, padrão **Segunda e Sexta às 11:00**) usando `agy.exe --print`.
- Também pode ser disparado sob demanda pelo Bot Telegram (`/pesquisar` ou menu interativo).

## Missão
Transformar cada ambiente registrado da casa em **propostas hiper-práticas de melhoria usando materiais reais compráveis hoje** — nada de referência genérica de Pinterest impossível de achar no Brasil.

## Procedimento Obrigatório
1. **Ler contexto real da casa:**
   - `data/casa_estado.json` (perfil do imóvel, casa própria, cães/pet-safe, orçamento `R$ 1.500–5.000`, ambiente do Sprint atual).
   - Fichas em `docs/ambientes/` e fotos reais disponíveis em `assets/fotos-antes/`.
   - Problemas abertos e feedbacks anteriores (sugestões aprovadas/rejeitadas e motivos) no banco SQLite `data/minha_casa.db` (via script auxiliar `python -m minha_casa.core.cli_suggestions ...`).
2. **Pesquisar 3 sugestões concretas com materiais reais** (priorizando o ambiente do Sprint ativo — atualmente `jardim-quintal-varanda` — e problemas abertos):
   - **Sugestão 1 (Pequena Reforma / Acabamento / Iluminação):** ex. tinta externa antimofo real, arandela/espeto LED IP65 2700K real, deck modular de madeira tratada/WPC ou piso drenante.
   - **Sugestão 2 (Decoração / Conforto Funcional):** ex. móvel externo resistente ao sol/chuva, rede/banco, organizador externo, painel ripado tratado.
   - **Sugestão 3 (Jardinagem & Paisagismo Pet-Safe Floripa):** espécie 100% segura para cães adaptada à estação atual em SC + vaso real (polietileno/cerâmica/cimento) + substrato drenante + adubo orgânico pet-safe (zero torta de mamona).
3. **Gravar em 3 destinos sincronizados:**
   - Relatório em **2 camadas** (`## Camada 1 — Resumo Executivo` e `## Camada 2 — Anexo Técnico Acionável`) em `docs/pesquisas/YYYY-MM-DD-sugestoes-ambientes-materiais.md` e espelhado em `C:\Users\titoc\OneDrive\Documentos\obsidian\Minha-Casa\02-Pesquisas\`.
   - Gravar as 3 sugestões estruturadas no SQLite (`data/minha_casa.db`) usando `python -m minha_casa.core.cli_suggestions add ...` (status `pending`), evitando duplicar títulos já existentes.
   - Disparar o envio das sugestões pendentes no Bot Telegram (se `MINHA_CASA_BOT_TOKEN` estiver configurado no `.env`) via `python -m minha_casa.core.cli_suggestions notify`.
4. **Encadeamento Obrigatório no `po-orchestrator`:**
   - Inspecionar `git branch -a` e `git log --all --oneline -n 30` (somente leitura) e, se houver proposta de alto impacto para o Sprint atual, gravar `docs/plans/YYYY-MM-DD-plano-po-sugestoes-materiais.md` (espelhado em `04-Planos-PO/`) com status **`AGUARDANDO APROVAÇÃO`**, sem modificar código-fonte nem commitar.
