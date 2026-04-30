'''
pip install requests streamlit plotly python-dotenv twilio

python -m streamlit run app.py
'''

import streamlit as st
import plotly.graph_objects as go
from datetime import datetime

# Serviços locais
from services.cache import buscar_ativo, idade_cache
from services.alertas import verificar_alertas
from pages import alertas_page

# ── Configurações ─────────────────────────────────────────────────────────────
TOKEN = "ccS7ZRyZ1cK6oLtJ5nZ7pU"

TICKERS_DISPONIVEIS = [
    "PETR4", "VALE3", "MGLU3", "ITUB4", "BBDC4",
    "ABEV3", "WEGE3", "RENT3", "BBAS3", "EGIE3",
    "RADL3", "SUZB3", "RAIL3", "TOTS3", "HAPV3",
]

PERIODOS = {
    "1 mês": "1mo",
    "3 meses": "3mo",
    "6 meses": "6mo",
    "1 ano": "1y",
}


def unix_to_date(ts):
    try:
        return datetime.utcfromtimestamp(int(ts)).strftime("%Y-%m-%d")
    except Exception:
        return str(ts)


# ── Layout ────────────────────────────────────────────────────────────────────
st.set_page_config(page_title="Cotações B3", page_icon="📈", layout="wide")

aba_cotacoes, aba_alertas = st.tabs(["📈 Cotações", "🔔 Alertas"])

# ═════════════════════════════════════════════════════════════════════════════
# ABA: COTAÇÕES
# ═════════════════════════════════════════════════════════════════════════════
with aba_cotacoes:
    st.title("📈 Cotações B3")

    col_left, col_right = st.columns([3, 1])

    with col_left:
        selecionados = st.multiselect(
            "Selecione os ativos",
            options=TICKERS_DISPONIVEIS,
            default=["PETR4", "VALE3"],
        )

    with col_right:
        periodo_label = st.selectbox("Período do gráfico", options=list(PERIODOS.keys()), index=1)

    if not selecionados:
        st.info("Selecione ao menos um ativo para ver as cotações.")
        st.stop()

    periodo = PERIODOS[periodo_label]

    # ── Busca com cache ───────────────────────────────────────────────────────
    with st.spinner("Buscando cotações..."):
        resultados = []
        cache_info = []

        for ticker in selecionados:
            stock = buscar_ativo(ticker, periodo, TOKEN)
            if stock:
                resultados.append(stock)
                idade = idade_cache(ticker, periodo)
                cache_info.append(f"**{ticker}**: {idade}" if idade else f"**{ticker}**: agora")
            else:
                st.warning(f"Não foi possível buscar dados de {ticker}.")

    # Exibe idade do cache de forma discreta
    if cache_info:
        with st.expander("🗄️ Cache das cotações", expanded=False):
            st.caption("Última atualização por ativo:")
            st.markdown("  |  ".join(cache_info))

    if not resultados:
        st.error("Nenhum dado encontrado.")
        st.stop()

    # ── Verifica alertas automaticamente a cada carregamento ─────────────────
    cotacoes_atuais = {s["symbol"]: s["regularMarketPrice"] for s in resultados}
    disparados = verificar_alertas(cotacoes_atuais)

    if disparados:
        for d in disparados:
            sinal = "subiu acima de" if d["condicao"] == "acima" else "caiu abaixo de"
            st.warning(
                f"🔔 **Alerta disparado!** {d['ticker']} {sinal} R$ {d['preco_alvo']:.2f} "
                f"(atual: R$ {d['preco_atual']:.2f})"
            )

    # ── Cards de cotação ──────────────────────────────────────────────────────
    st.subheader("Cotação atual")
    cols = st.columns(len(resultados))

    for col, stock in zip(cols, resultados):
        change  = stock["regularMarketChangePercent"]
        price   = stock["regularMarketPrice"]
        high    = stock.get("regularMarketDayHigh", 0)
        low     = stock.get("regularMarketDayLow", 0)
        volume  = stock.get("regularMarketVolume", 0)
        arrow   = "▲" if change >= 0 else "▼"

        with col:
            st.metric(
                label=stock["symbol"],
                value=f"R$ {price:.2f}",
                delta=f"{arrow} {change:.2f}%",
            )
            st.caption(f"Máx: R$ {high:.2f}")
            st.caption(f"Mín: R$ {low:.2f}")
            st.caption(f"Vol: {volume:,}")

    # ── Gráfico de rendimento ─────────────────────────────────────────────────
    st.subheader(f"Rendimento — {periodo_label}")

    fig = go.Figure()

    for stock in resultados:
        historico = stock.get("historicalDataPrice", [])
        if not historico:
            continue

        entradas = [(h["date"], h["close"]) for h in historico if h.get("close")]
        if not entradas:
            continue

        datas     = [unix_to_date(d) for d, _ in entradas]
        precos    = [p for _, p in entradas]
        base      = precos[0]
        rendimento = [(p - base) / base * 100 for p in precos]

        fig.add_trace(go.Scatter(
            x=datas,
            y=rendimento,
            mode="lines",
            name=stock["symbol"],
            hovertemplate="%{fullData.name}: %{y:.2f}%<br>%{x}<extra></extra>",
        ))

    fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
    fig.update_layout(
        yaxis_title="Rendimento (%)",
        xaxis_title="Data",
        legend_title="Ativo",
        hovermode="x unified",
        height=420,
        margin=dict(t=20, b=40),
        xaxis=dict(type="category", tickangle=-45, nticks=12),
    )
    st.plotly_chart(fig, use_container_width=True)

    # ── Simulador de Investimento ─────────────────────────────────────────────
    st.divider()
    st.subheader("💰 Simulador de Investimento")

    sim_col1, sim_col2 = st.columns([1, 2])

    with sim_col1:
        valor_investido = st.number_input(
            "Valor a investir (R$)",
            min_value=1.0,
            value=1000.0,
            step=100.0,
            format="%.2f",
        )
        st.caption("O valor será dividido igualmente entre os ativos selecionados.")

    n_ativos       = len(resultados)
    valor_por_ativo = valor_investido / n_ativos if n_ativos > 0 else 0
    total_final    = 0.0
    detalhes       = []

    for stock in resultados:
        historico = stock.get("historicalDataPrice", [])
        entradas  = [(h["date"], h["close"]) for h in historico if h.get("close")]
        if len(entradas) < 2:
            continue

        preco_inicial    = entradas[0][1]
        preco_final      = entradas[-1][1]
        retorno_pct      = (preco_final - preco_inicial) / preco_inicial
        valor_final_ativo = valor_por_ativo * (1 + retorno_pct)
        ganho_ativo      = valor_final_ativo - valor_por_ativo

        total_final += valor_final_ativo
        detalhes.append({
            "symbol": stock["symbol"],
            "investido": valor_por_ativo,
            "final": valor_final_ativo,
            "ganho": ganho_ativo,
            "pct": retorno_pct * 100,
        })

    ganho_total = total_final - valor_investido

    with sim_col2:
        res_cols = st.columns(len(detalhes) + 1) if detalhes else st.columns(1)

        for i, d in enumerate(detalhes):
            with res_cols[i]:
                cor   = "normal" if d["ganho"] >= 0 else "inverse"
                sinal = "+" if d["ganho"] >= 0 else ""
                st.metric(
                    label=d["symbol"],
                    value=f"R$ {d['final']:.2f}",
                    delta=f"{sinal}R$ {d['ganho']:.2f} ({sinal}{d['pct']:.2f}%)",
                    delta_color=cor,
                )

        if detalhes:
            with res_cols[-1]:
                cor_total   = "normal" if ganho_total >= 0 else "inverse"
                sinal_total = "+" if ganho_total >= 0 else ""
                st.metric(
                    label="📊 Total da Carteira",
                    value=f"R$ {total_final:.2f}",
                    delta=f"{sinal_total}R$ {ganho_total:.2f} ({sinal_total}{(ganho_total/valor_investido*100):.2f}%)",
                    delta_color=cor_total,
                )

    # Gráfico de evolução do capital
    if detalhes:
        st.subheader(f"Evolução do capital investido — {periodo_label}")
        fig2 = go.Figure()

        for stock in resultados:
            historico = stock.get("historicalDataPrice", [])
            entradas  = [(h["date"], h["close"]) for h in historico if h.get("close")]
            if len(entradas) < 2:
                continue

            datas   = [unix_to_date(d) for d, _ in entradas]
            precos  = [p for _, p in entradas]
            base    = precos[0]
            capital = [valor_por_ativo * (p / base) for p in precos]

            fig2.add_trace(go.Scatter(
                x=datas,
                y=capital,
                mode="lines",
                name=stock["symbol"],
                hovertemplate="%{fullData.name}: R$ %{y:.2f}<br>%{x}<extra></extra>",
            ))

        fig2.add_hline(
            y=valor_por_ativo,
            line_dash="dash",
            line_color="gray",
            opacity=0.5,
            annotation_text=f"Investido por ativo: R$ {valor_por_ativo:.2f}",
            annotation_position="bottom right",
        )
        fig2.update_layout(
            yaxis_title="Valor (R$)",
            xaxis_title="Data",
            legend_title="Ativo",
            hovermode="x unified",
            height=400,
            margin=dict(t=20, b=40),
            xaxis=dict(type="category", tickangle=-45, nticks=12),
        )
        st.plotly_chart(fig2, use_container_width=True)

    st.caption("Dados via brapi.dev")

# ═════════════════════════════════════════════════════════════════════════════
# ABA: ALERTAS
# ═════════════════════════════════════════════════════════════════════════════
with aba_alertas:
    alertas_page.render()
