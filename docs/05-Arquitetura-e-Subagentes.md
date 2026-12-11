---
title: "Arquitetura de Subagentes, Bot Telegram & Pesquisadores de Soluções"
vault: "Minha-Casa"
category: "arquitetura"
updated: "2026-12-11"
tags:
  - arquitetura
  - subagentes
  - telegram-bot
  - materiais-reais
  - minha-casa
---

# 05 — Arquitetura de Subagentes, Bot Telegram & Pesquisadores de Soluções Reais

> [!important] Princípio Central
> **Todos os subagentes operam como pesquisadores de soluções com materiais reais** compráveis no Brasil / Grande Florianópolis (marca, linha, especificação técnica, faixa de preço e onde encontrar), respeitando o clima úmido/litorâneo de SC e a trava **100% Pet-Safe para cães** (zero plantas tóxicas ao alcance, zero torta de mamona).

## 1. Catálogo Completo de Subagentes (10 agentes em `.agents/skills/`)

| Subagente | Gatilho | Responsabilidade Principal |
| --- | --- | --- |
| `po-orchestrator` | Obrigatório | Contratos (*Contract-First*), priorização de sprints, planos em `docs/plans/` (`AGUARDANDO APROVAÇÃO` em rodadas automáticas) e coordenação geral. |
| `solucionador-problemas-casa` | Telegram `/problema` ou foto / sob demanda | Diagnostica problemas reais da casa (umidade, mofo, infiltração, rachadura, piso escorregadio, pragas) e propõe 2–3 soluções/reformas com **materiais reais** e fronteira DIY × profissional. |
| `sugestor-ambientes-materiais` | Agendado (Seg/Sex `11:00`) + `/pesquisar` | Cruza ambientes reais (`casa_estado.json` + fotos + problemas abertos) com pesquisa web de **materiais reais**, grava relatório em 2 camadas + fila no SQLite e envia cards no Bot Telegram. |
| `casa-jardim-research-radar` | Agendado (Quarta `13:00`) | Pesquisa semanal de novidades em reformas anti-umidade/maresia, decoração durável e jardinagem sazonal SC (2 camadas + encadeamento PO). |
| `ux-ui-auditor` | Agendado (Quarta `13:35`) | Auditoria exclusiva de UX/UI do bot/painel/artefatos em 2 camadas + encadeamento PO. |
| `arquiteto-reformas-diy` | Sob demanda / Sprint | Ordem segura de execução, lista BOM com materiais reais e alertas de segurança (NBR 5410 / estrutural). |
| `curador-decoracao-espacial` | Sob demanda / Sprint | Análise multimodal de fotos, paleta 60-30-10, iluminação em camadas, pesquisa de peças reais e simulações **Antes/Depois**. |
| `paisagista-jardim-floripa` | Sob demanda / Sprint | Paisagismo e jardinagem *pet-safe* para Floripa, pesquisa de vasos/substratos/espécies reais e calendário de manutenção. |
| `pesquisador-precos-fornecedores` | Botão `🔍 Cotar` / sob demanda | Cotações em 3 faixas (econômica, equilibrada, premium) em lojas/viveiros da Grande Floripa e e-commerce BR. |
| `qa-minha-casa` | Gate de qualidade | Executa `python -m unittest discover -s tests -v`, valida SQLite, callbacks do Bot e sincronia com o Obsidian. |

## 2. Bot Dedicado do Telegram (`@cuidador_casa_bot` · `src/minha_casa/bot/telegram_bot.py`)
- **Link do Bot:** https://t.me/cuidador_casa_bot *(totalmente isolado dos demais bots `anty-brain`, `cabide` e `farol`; token salvo exclusivamente no `.env` local fora do Git/Obsidian).*
- **Banco local SQLite (`data/minha_casa.db`, WAL):** guarda chat autorizado, ambiente ativo, histórico de conversas, problemas abertos/resolvidos e fila de sugestões reais com feedback.
- **Padrão Global de Interatividade (`telegram_callbacks.py`):** todo clique em botão inline envia nova confirmação explícita (preservando `message_thread_id`), apaga a mensagem original com botões (fallback seguro removendo `reply_markup` se > 48h) e envia novo card limpo ao final do chat.
- **Comandos principais:** `/start`, `/menu`, `/problema <descrição>`, `/problemas`, `/ambiente`, `/sugestoes`, `/pesquisar <tema>`, `/status` + envio direto de **fotos** e **mensagens livres**.

## 3. Como Ativar o Bot em 2 Minutos
1. No Telegram, fale com `@BotFather` → `/newbot` → crie o bot (ex.: `Minha Casa Tito`) e copie o token.
2. Copie `.env.example` para `.env` na raiz `c:\Users\titoc\OneDrive\Documentos\minha_Casa\.env` e preencha `MINHA_CASA_BOT_TOKEN=<seu_token>`.
3. Rode `powershell -ExecutionPolicy Bypass -File scripts/start_minha_casa_bot.ps1` (ou deixe subir automaticamente no logon via `MinhaCasa-Telegram-Bot-AutoStart`) e mande `/start` no bot para registrar seu chat como principal.

## 4. Agendamentos Ativos no Windows Task Scheduler
1. `MinhaCasa-Sugestoes-Ambientes-Materiais` — **Segundas e Sextas às 11:00**
2. `MinhaCasa-CasaJardim-Research-Radar` — **Quartas às 13:00**
3. `MinhaCasa-UX-UI-Auditor` — **Quartas às 13:35**
4. `MinhaCasa-Telegram-Bot-AutoStart` — **No logon do Windows**
