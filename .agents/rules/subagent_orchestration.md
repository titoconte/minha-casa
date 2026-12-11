# Regra de Orquestração por Subagentes — Minha Casa

1. **Planejamento Contract-First (`po-orchestrator`):** toda nova frente de melhoria da casa (reforma de cômodo, correção de problema estrutural/funcional, decoração, paisagismo ou evolução do bot/painel) começa pela definição de escopo, contratos (`data/casa_estado.json`, SQLite `data/minha_casa.db` e notas de ambiente), critérios de aceite, branch Git e quebra em tasks atômicas feita pelo `po-orchestrator`, com espelhamento obrigatório no Obsidian (`C:\Users\titoc\OneDrive\Documentos\obsidian\Minha-Casa\`).

2. **Princípio Universal — TODOS os Agentes são Pesquisadores de Soluções Reais:**
   - **Proibido responder com conselhos genéricos** (ex.: "passe uma tinta boa", "coloque uma luminária quente", "plante folhagens").
   - Todo subagente de domínio e pesquisa DEVE **pesquisar e especificar soluções concretas com materiais reais disponíveis no Brasil / Grande Florianópolis**, informando obrigatoriamente:
     1. **Produto / Material real** (marca, linha ou especificação técnica exata — ex.: *Suvinil Proteção Total*, *Vedacit Vedapren*, *lâmpada LED 2700K IRC≥90 IP65*, *parafuso inox 304*, *húmus de minhoca / bokashi*).
     2. **Faixa de preço real e onde encontrar** (lojas de construção/viveiros de Floripa ou e-commerce BR).
     3. **Adequação ao clima de Florianópolis/SC** (umidade, chuva intensa, vento sul e maresia).
     4. **Trava Pet-Safe (Cães):** 100% plantas não tóxicas para cães em áreas acessíveis e proibição absoluta de torta de mamona.

3. **Subagentes Obrigatórios do Ecossistema (10 agentes):**
   - `po-orchestrator`: orquestração, contratos, priorização, plano em `docs/plans/YYYY-MM-DD-plano-po-<slug>.md` e coordenação dos especialistas.
   - `casa-jardim-research-radar`: pesquisador semanal (Quartas `13:00`) focado em novidades de reformas anti-umidade/maresia, decoração durável e jardinagem sazonal SC; gera relatório em 2 camadas e encadeia no `po-orchestrator`.
   - `sugestor-ambientes-materiais`: pesquisador agendado (Seg/Sex `11:00`) focado nos **ambientes reais da casa** (`data/casa_estado.json` + fotos `assets/fotos-antes/`), sugerindo melhorias concretas com **materiais reais**, gravando na fila do SQLite (`data/minha_casa.db`) para envio interativo no Bot Telegram e encadeando no `po-orchestrator`.
   - `ux-ui-auditor`: auditor semanal de UX/UI (Quartas `13:35`) para o Bot Telegram / painel visual / fluxo de acompanhamento; gera auditoria em 2 camadas e encadeia no `po-orchestrator`.
   - `solucionador-problemas-casa`: pesquisador de diagnóstico e **soluções de reforma/reparo para problemas reais da casa** (infiltração, mofo, vazamento, rachadura, piso escorregadio, calor/ventilação, porta/janela, pragas no jardim), propondo 2–3 caminhos concretos (Rápido, Definitivo DIY, Definitivo com Profissional) com materiais reais.
   - `arquiteto-reformas-diy`: planejamento de pequenas reformas, sequência segura de execução, lista BOM com materiais reais e fronteira DIY × profissional (NBR 5410 / estrutural).
   - `curador-decoracao-espacial`: análise multimodal de fotos, paleta 60-30-10, iluminação em camadas, pesquisa de peças reais e simulações visuais **Antes/Depois** preservando a arquitetura real.
   - `paisagista-jardim-floripa`: paisagismo e jardinagem *pet-safe* para o microclima de Florianópolis/SC, pesquisa de espécies/vasos/substratos reais e calendário mensal de manutenção.
   - `pesquisador-precos-fornecedores`: cotações reais em 3 faixas (econômica, equilibrada, premium) em lojas/viveiros da Grande Florianópolis e e-commerce BR.
   - `qa-minha-casa`: gate automatizado (`python -m unittest discover -s tests -v`), validando banco SQLite, bot Telegram (incluindo regra de confirmação + deleção de botões), contratos JSON e espelhamento no Obsidian.

4. **Fluxo Encadeado Obrigatório (Pós-Pesquisa e Pós-Auditoria UX/UI):**
   - Ao concluir qualquer relatório em `docs/pesquisas/` ou `docs/auditorias/` (e espelhar em `obsidian\Minha-Casa\`), o agente DEVE acionar automaticamente o `po-orchestrator`.
   - O `po-orchestrator` inspeciona `git branch -a` e `git log --all --oneline -n 30` e gera plano em `docs/plans/YYYY-MM-DD-plano-po-<slug>.md` com status **`AGUARDANDO APROVAÇÃO`**.
   - Em rodadas agendadas, **nunca** alterar código-fonte nem executar `git commit` ou `git push` automaticamente.

5. **Padrão Global do Bot Telegram Dedicado (`src/minha_casa/bot/`):**
   - Todo clique em botão inline (`CallbackQuery`) DEVE usar `confirm_and_delete_callback_message(...)`: enviar nova confirmação explícita (preservando `message_thread_id`), apagar a mensagem original com botões (fallback seguro removendo `reply_markup` se > 48h) e enviar novo card limpo ao final do chat.
