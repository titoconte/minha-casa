---
title: "Arquitetura de Subagentes & Como Trabalhar com o Antigravity"
vault: "Minha-Casa"
category: "arquitetura"
updated: "2026-12-11"
tags:
  - arquitetura
  - subagentes
  - workflow
  - minha-casa
---

# 05 — Arquitetura de Subagentes & Fluxo de Trabalho

## 1. Catálogo Completo de Subagentes (`.agents/skills/`)

| Subagente | Tipo | Responsabilidade Principal |
| --- | --- | --- |
| `po-orchestrator` | Obrigatório | Define escopo, contratos (*Contract-First*), prioridades, sprints, planos em `docs/plans/` (`AGUARDANDO APROVAÇÃO` em rodadas automáticas) e coordena todos os especialistas. |
| `casa-jardim-research-radar` | Obrigatório (Semanal) | Pesquisa semanal via `agy.exe --print` sobre pequenas reformas (anti-umidade/maresia SC), decoração durável e jardinagem sazonal de Florianópolis. Gera relatório em 2 camadas e encadeia no `po-orchestrator`. |
| `ux-ui-auditor` | Obrigatório (Semanal) | Auditoria exclusiva de UX/UI (Heurísticas de Nielsen, mobile na loja/obra/jardim, acessibilidade) para o hub visual/artefatos do projeto. Gera relatório em 2 camadas e encadeia no `po-orchestrator`. |
| `arquiteto-reformas-diy` | Especialista | Diagnóstico técnico por foto, ordem segura de obra, lista de materiais/ferramentas (BOM), proteção contra umidade/maresia e fronteira DIY × profissional habilitado. |
| `curador-decoracao-espacial` | Especialista | Análise de fotos/circulação, paleta 60-30-10, iluminação em camadas e **simulações visuais Antes/Depois** via `image-generator` preservando a estrutura real do cômodo. |
| `paisagista-jardim-floripa` | Especialista | Escolha de plantas para insolação/vento/umidade de Floripa, pet-safety, substrato/drenagem, horta de temperos e calendário de rega/adubação. |
| `pesquisador-precos-fornecedores` | Pesquisador sob demanda | Compara preços em 3 faixas (econômica, equilibrada, premium) em lojas/viveiros da Grande Florianópolis e e-commerce BR. |
| `qa-minha-casa` | Gate de Qualidade | Roda testes automatizados (`unittest`), valida `data/casa_estado.json`, relatórios em 2 camadas e espelhamento no Obsidian (`sync_obsidian.py --check`). |

## 2. Automação Semanal (Agendador de Tarefas do Windows)
- **Pesquisa Semanal (`MinhaCasa-CasaJardim-Research-Radar`):**
  - Runner: `scripts/run_casa_jardim_research_agent.ps1`
  - Instalador: `scripts/install_casa_jardim_research_schedule.ps1` (padrão: **Quarta-feira às 13:00**)
- **Auditoria UX/UI (`MinhaCasa-UX-UI-Auditor`):**
  - Runner: `scripts/run_ux_ui_auditor.ps1`
  - Instalador: `scripts/install_ux_ui_auditor_schedule.ps1` (padrão: **Quarta-feira às 13:35**)
- **Regra de segurança das rodadas agendadas:** ambos os agentes encadeiam automaticamente no `po-orchestrator`, que inspeciona `git branch -a` e `git log --all --oneline -n 30` e gera planos com status `AGUARDANDO APROVAÇÃO`, sem jamais alterar código ou commitar sozinho.

## 3. Como Trabalhar Melhor com o Antigravity Neste Projeto
1. **Fluxo Multimodal (Foto → Diagnóstico → Simulação → Orçamento → Execução):**
   - Solte fotos reais do cômodo/jardim em `assets/fotos-antes/<ambiente>/` (ou cole direto no chat) + medidas aproximadas (largura × comprimento × pé-direito) e horas de sol.
   - Eu leio as fotos diretamente, aciono em paralelo os especialistas (`arquiteto-reformas-diy`, `curador-decoracao-espacial`, `paisagista-jardim-floripa`) e gero **imagens de simulação Antes/Depois** com o `image-generator` mantendo a geometria do seu espaço.
2. **Estado Vivo no Repositório + Leitura no Celular via Obsidian:**
   - Tudo que decidimos vira dado estruturado em `data/casa_estado.json` e nota limpa em `docs/` espelhada no Obsidian (para você consultar lista de compras na loja de construção ou calendário de rega no celular!).
3. **Execução em Sprints de 1 Ambiente / 1 Fim de Semana:**
   - Em vez de tentar reformar a casa toda de uma vez, atacamos 1 ambiente por sprint com orçamento fechado e checklist passo a passo.
4. **Evolução Opcional para Hub Visual Web (Estilo Mesa da Ilha):**
   - Quando tivermos 2 ou 3 ambientes mapeados, podemos construir um **painel leve local/web** (comparador interativo Antes/Depois, checklist mobile de obra/compras, calculadora de tinta/orçamento e lembretes `.ics` de rega/adubação).
