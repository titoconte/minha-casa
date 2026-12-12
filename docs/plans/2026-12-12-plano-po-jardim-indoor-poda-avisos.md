---
title: "Plano PO — Expansão Horta, Cultivo Indoor, Frutíferas, Poda/Sazonalidade & Avisos Sábado 10h (12/12/2026)"
vault: "Minha-Casa"
category: "plano-po"
status: "CONCLUIDO"
created: "2026-12-12"
updated: "2026-12-12"
branch: "feat/jardim-indoor-poda-avisos-sabado"
tags:
  - plano-po
  - jardinagem
  - indoor
  - poda
  - sazonalidade
  - telegram
  - minha-casa
---

# Plano PO — Expansão da Horta, Cultivo Indoor, Frutíferas, Poda/Sazonalidade & Avisos Sábado 10h

> [!info] Origem do Escopo
> Consolidado diretamente a partir dos alinhamentos do Tito no Bot Telegram `@cuidador_casa_bot` em `11–12/12/2026` e aprovado para implementação direta na `main`.

## 1. Escopo Aprovado
1. **Horta Externa — Distribuição de 5 plantas extras + 2 frutíferas já existentes:**
   - **Zona 1 (Parede Alta Meia-Sombra, 1,60m–1,75m):** `Vaso de 7 Ervas` (alerta pet-safe por arruda/comigo-ninguém-pode; manter alto e recolher folhas secas).
   - **Zona 3 (Sol Pleno Acesso Livre — 100% Pet-Safe):** reforço do `Tomilho` (repelente suave + consórcio com Calêndula), adição de `Calêndula`, `Mirtilo (~1m · transplante em solo ácido pH 4,5–5,2)` e `Pé de Amora (~1m · transplante vaso 50–70L ou chão)`.
   - **Zona 4 (Sol Pleno Suspenso & Protegido):** `Pimenteira` (elevada com pratinho largo) e `Citronela` (vaso exclusivo 25–30L elevado perto da varanda/janela contra mosquitos).
2. **Nova Zona 5 — Cultivos Dentro de Casa (Indoor · Casa Muito Iluminada):**
   - **15 Flores Fáceis para Vasos (100% Pet-Safe):** Orquídea Phalaenopsis, Orquídea Oncidium, Orquídea Dendrobium, Violeta-Africana, Gloxínia, Prímula-do-Cabo, Bromélia Guzmania, Bromélia Vriesea, Calathea-Açafrão, Gérbera de vaso, Beijo-Turco/Impatiens, Flor-de-Maio, Flor-de-Cera, Planta-Batom e Planta-Peixinho.
   - **Pendentes para Vasos:** 6 opções 100% Pet-Safe (Peperômia-Scandens, Clorofito/Gravatinha, Samambaia-Americana, Ripsális, Colar-de-Corações, Brilhantina) + `Jiboia` marcada com **selo vermelho de alerta pet-safe** (somente acima de 1,80m + recolher folhas secas ou trocar por Peperômia-Scandens).
   - **Temperos & Microverdes de Bancada Iluminada.**
3. **Lojas Físicas em Florianópolis & Ceramistas Autorais (Sul da Ilha & Lagoa):**
   - Priorizar compras presenciais na Grande Florianópolis (Primavera Garden, Verde e Cia, Cassol SC-401/Campeche, Junkes, Leroy Merlin São José, Cobasi SC-401) e ceramistas locais (Casa de Barro, Casa de Ana, Usina da Argila, Ateliê Kumbharipa, Ge Botelho, Ilha das Flores, MULTI Open Shopping, Levilla Cerâmica, Muryel Carvalho, Cais Ateliê, Mais Flor Ateliê, Harmonize Arte Botânica).
4. **Pacote de Funcionalidades de Jardinagem (Web + Bot Telegram):**
   - **Poda & Sazonalidade calibrada para Floripa** ("O que fazer neste mês", status de poda por planta, destaque de jul/ago para Mirtilo/Amora, canela em pó como cicatrizante pet-safe).
   - **Rotina ligada ao clima de Floripa** (chuva acumulada → drenagem/fungos em vez de rega; vento sul forte → proteger vasos e tutorar Mirtilo/Amora).
   - **Agenda de Adubação & Solo 100% Pet-Safe** (húmus de minhoca, bokashi pet-safe, Forth Flores/Frutas, controle do solo ácido do Mirtilo, zero torta de mamona).
   - **SOS Planta por Foto** (guia rápido no app + comando `/sos` no bot Telegram acionando `paisagista-jardim-floripa` com soluções 100% pet-safe).
   - **Diário de Evolução & Transplantes** (histórico por planta de "Já podei / Já adubei / Transplantei", começando com Mirtilo ~1m e Pé de Amora ~1m).
   - **Lista Rápida de Insumos** (checklist de estoque no app web + comando `/insumos` no Telegram).
   - **Avisos Automáticos aos Sábados às 10h no Telegram:** tarefa agendada `MinhaCasa-Avisos-Jardim-Sabado` com resumo sazonal/climático e botões rápidos (`✅ Já fiz` / `⏰ Adiar 1 semana`) seguindo o helper global `confirm_and_delete_callback_message`.

## 2. Critérios de Aceite
- `data/casa_estado.json` atualizado com todas as novas plantas, regra pet-safe dos cães, lojas locais e agendamento de sábado às 10h.
- `docs/plans/plano-horta-temperos-floripa.html` atualizado e sincronizado com `public/` via `python scripts/build_public_portal.py --check`.
- Bot Telegram com `/jardim`, `/sos`, `/insumos`, callbacks de conclusão/adiamento e agendamento de sábado às 10h (`MinhaCasa-Avisos-Jardim-Sabado`).
- Suíte de testes (`pytest` + `unittest`) 100% verde e Obsidian sincronizado (`sync_obsidian.py --check`).
