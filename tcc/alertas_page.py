import streamlit as st
from services.alertas import criar_alerta, listar_alertas, deletar_alerta, desativar_alerta

TICKERS_DISPONIVEIS = [
    "PETR4", "VALE3", "MGLU3", "ITUB4", "BBDC4",
    "ABEV3", "WEGE3", "RENT3", "BBAS3", "EGIE3",
    "RADL3", "SUZB3", "RAIL3", "TOTS3", "HAPV3",
]


def render():
    st.header("🔔 Alertas de Preço")

    # ── Formulário de criação ─────────────────────────────────────────────────
    with st.expander("➕ Novo alerta", expanded=True):
        col1, col2, col3 = st.columns(3)

        with col1:
            ticker = st.selectbox("Ativo", options=TICKERS_DISPONIVEIS, key="alerta_ticker")
        with col2:
            condicao = st.selectbox("Condição", options=["acima", "abaixo"], key="alerta_cond",
                                    format_func=lambda x: "⬆️ Sobe acima de" if x == "acima" else "⬇️ Cai abaixo de")
        with col3:
            preco_alvo = st.number_input("Preço alvo (R$)", min_value=0.01, value=10.00,
                                         step=0.50, format="%.2f", key="alerta_preco")

        col4, col5 = st.columns(2)
        with col4:
            email = st.text_input("E-mail para notificação", placeholder="seu@email.com", key="alerta_email")
        with col5:
            whatsapp = st.text_input("WhatsApp (com DDI)", placeholder="+5511999999999", key="alerta_wpp")

        st.caption("💡 Preencha ao menos um canal de notificação (e-mail ou WhatsApp).")

        if st.button("Salvar alerta", type="primary"):
            if not email and not whatsapp:
                st.error("Informe ao menos um canal de notificação.")
            else:
                alerta_id = criar_alerta(ticker, condicao, preco_alvo, email, whatsapp)
                st.success(f"Alerta #{alerta_id} criado com sucesso!")
                st.rerun()

    st.divider()

    # ── Lista de alertas ──────────────────────────────────────────────────────
    tab_ativos, tab_historico = st.tabs(["✅ Ativos", "📋 Histórico"])

    todos = listar_alertas(apenas_ativos=False)
    ativos    = [a for a in todos if a["ativo"] == 1]
    historico = [a for a in todos if a["ativo"] == 0]

    with tab_ativos:
        if not ativos:
            st.info("Nenhum alerta ativo. Crie um acima!")
        else:
            for alerta in ativos:
                _render_card_alerta(alerta, pode_deletar=True)

    with tab_historico:
        if not historico:
            st.info("Nenhum alerta disparado ou desativado ainda.")
        else:
            for alerta in historico:
                _render_card_alerta(alerta, pode_deletar=True, historico=True)


def _render_card_alerta(alerta: dict, pode_deletar: bool = False, historico: bool = False):
    condicao_label = "⬆️ Sobe acima de" if alerta["condicao"] == "acima" else "⬇️ Cai abaixo de"
    status = "🟢 Ativo" if alerta["ativo"] else ("🔴 Disparado" if alerta.get("disparado_em") else "⚫ Desativado")

    canais = []
    if alerta.get("email_destino"):
        canais.append(f"📧 {alerta['email_destino']}")
    if alerta.get("whatsapp_destino"):
        canais.append(f"📱 {alerta['whatsapp_destino']}")

    with st.container(border=True):
        col_info, col_acoes = st.columns([4, 1])

        with col_info:
            st.markdown(
                f"**{alerta['ticker']}** — {condicao_label} **R$ {alerta['preco_alvo']:.2f}** &nbsp;&nbsp; {status}"
            )
            st.caption("  |  ".join(canais) if canais else "Sem canal configurado")

            if historico and alerta.get("disparado_em"):
                st.caption(f"Disparado em: {alerta['disparado_em']}")
            else:
                st.caption(f"Criado em: {alerta['criado_em']}")

        with col_acoes:
            if pode_deletar:
                if st.button("🗑️ Remover", key=f"del_{alerta['id']}"):
                    deletar_alerta(alerta["id"])
                    st.rerun()
            if alerta["ativo"] and not historico:
                if st.button("⏸️ Desativar", key=f"off_{alerta['id']}"):
                    desativar_alerta(alerta["id"])
                    st.rerun()
