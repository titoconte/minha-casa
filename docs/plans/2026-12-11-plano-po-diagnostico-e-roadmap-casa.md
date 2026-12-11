---
title: "Plano PO — Diagnóstico da Casa & Roadmap de Sprints"
vault: "Minha-Casa"
category: "plano-po"
status: "AGUARDANDO APROVAÇÃO"
updated: "2026-12-11"
tags:
  - plano-po
  - roadmap
  - minha-casa
---

# Plano PO — Diagnóstico da Casa, Sprints por Ambiente & Evolução

- **Status:** `AGUARDANDO APROVAÇÃO`
- **Data:** 2026-12-11
- **Orquestrador:** `po-orchestrator`
- **Branch sugerida para execução:** `feat/diagnostico-inicial-e-sprint-01`

## 1. Objetivo
Sair da estrutura pronta do projeto para melhorias reais e visíveis na casa sem dispersão, priorizando os ambientes de maior ganho de bem-estar/estética por real investido (quick wins primeiro).

## 2. Fases & Subagentes Alocados

### Fase 1 — Intake & Diagnóstico Multimodal (30 min com você)
- **Subagentes:** `po-orchestrator` + `arquiteto-reformas-diy` + `curador-decoracao-espacial` + `paisagista-jardim-floripa`
- **Entradas:** respostas rápidas sobre o imóvel (próprio/alugado, pets, estilo, orçamento) + 2 a 4 fotos de 1 ou 2 ambientes prioritários (incluindo área externa/varanda para jardinagem).
- **Entregáveis:**
  - `data/casa_estado.json` e `01-Perfil-da-Casa-e-Comodos.md` preenchidos.
  - Ranking de prioridades (**Matriz Impacto × Esforço × Orçamento**).
  - Fichas individuais criadas em `docs/ambientes/<ambiente>.md` e espelhadas no Obsidian.

### Fase 2 — Simulação Visual Antes/Depois & Lista Técnica do Sprint 01
- **Subagentes:** `curador-decoracao-espacial` (`image-generator`) + `arquiteto-reformas-diy` + `paisagista-jardim-floripa` + `pesquisador-precos-fornecedores`
- **Entregáveis:**
  - 2 direções visuais **Antes/Depois** geradas sobre a foto real do ambiente escolhido (*Quick Win* vs. *Transformação*).
  - Lista BOM de materiais/ferramentas, lista de espécies/substratos adaptados a Florianópolis e comparativo de preços em 3 faixas.

### Fase 3 — Execução Guiada do Sprint 01 & Opcional Hub Visual Web
- **Subagentes:** `po-orchestrator` + `ux-ui-auditor` + `qa-minha-casa`
- **Entregáveis:**
  - Checklist de fim de semana pronto para acompanhar no celular via Obsidian.
  - *(Opcional, sob sua aprovação)* Criação de um **Hub Visual Web leve** (`minha-casa-app`, similar ao *Mesa da Ilha*) com slider Antes/Depois, checklist de compras mobile, orçamento consolidado e exportador `.ics` (Google Calendar) para rega/adubação e tarefas de fim de semana.

## 3. Critérios de Aceite
- [ ] Perfil do imóvel e primeiro ambiente prioritário registrados em `data/casa_estado.json` e espelhados no Obsidian.
- [ ] Pelo menos 1 proposta visual Antes/Depois e 1 lista de materiais/plantas cotada antes de qualquer compra.
- [ ] Suíte de testes (`qa-minha-casa`) 100% verde após cada atualização.
