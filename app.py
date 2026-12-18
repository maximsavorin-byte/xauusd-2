"""
XAUUSD Multi-Timeframe Signal Dashboard
Deployable on Render • Powered by Twelve Data
"""
import os
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timezone
import pytz

from config import TIMEFRAMES, TWELVEDATA_API_KEY
from data_fetcher import TwelveDataFetcher
from indicators import add_all_indicators
from signal_engine import analyze_timeframe, generate_overall_signal, calculate_tp_sl

# Page config
st.set_page_config(
    page_title="XAUUSD Signal Engine",
    page_icon="🥇",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown(
    """
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        background: linear-gradient(90deg, #FFD700, #FFA500);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }
    .signal-buy {
        background: linear-gradient(135deg, #0f9b0f, #00b09b);
        color: white;
        padding: 1.2rem 1.5rem;
        border-radius: 12px;
        text-align: center;
        font-size: 1.8rem;
        font-weight: 700;
        box-shadow: 0 4px 15px rgba(15, 155, 15, 0.4);
    }
    .signal-sell {
        background: linear-gradient(135deg, #c31432, #240b36);
        color: white;
        padding: 1.2rem 1.5rem;
        border-radius: 12px;
        text-align: center;
        font-size: 1.8rem;
        font-weight: 700;
        box-shadow: 0 4px 15px rgba(195, 20, 50, 0.4);
    }
    .signal-neutral {
        background: linear-gradient(135deg, #4b6cb7, #182848);
        color: white;
        padding: 1.2rem 1.5rem;
        border-radius: 12px;
        text-align: center;
        font-size: 1.8rem;
        font-weight: 700;
    }
    .metric-card {
        background: #1e1e2f;
        border-radius: 10px;
        padding: 1rem;
        border: 1px solid #333;
    }
    .stMetric > div {
        background: #1a1a2e;
        border-radius: 8px;
        padding: 0.5rem;
    }
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data(ttl=60, show_spinner=False)
def load_multi_tf(api_key: str, selected_tfs: tuple):
    fetcher = TwelveDataFetcher(api_key=api_key)
    intervals = {tf: TIMEFRAMES[tf] for tf in selected_tfs}
    return fetcher.get_multi_timeframe(intervals)


def create_candlestick_chart(df: pd.DataFrame, tf_label: str, tp_sl: dict = None):
    if df.empty:
        return go.Figure()

    df_ind = add_all_indicators(df)
    # Keep last N candles for clarity
    plot_df = df_ind.tail(120).copy()

    fig = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.55, 0.25, 0.20],
        subplot_titles=(f"XAU/USD — {tf_label}", "RSI (14)", "MACD"),
    )

    # Candles
    fig.add_trace(
        go.Candlestick(
            x=plot_df.index,
            open=plot_df["open"],
            high=plot_df["high"],
            low=plot_df["low"],
            close=plot_df["close"],
            name="Price",
            increasing_line_color="#26a69a",
            decreasing_line_color="#ef5350",
        ),
        row=1,
        col=1,
    )

    # EMAs
    for col, color, name in [
        ("ema_fast", "#f5c542", "EMA 9"),
        ("ema_slow", "#42a5f5", "EMA 21"),
        ("ema_50", "#ab47bc", "EMA 50"),
    ]:
        if col in plot_df.columns:
            fig.add_trace(
                go.Scatter(
                    x=plot_df.index,
                    y=plot_df[col],
                    mode="lines",
                    name=name,
                    line=dict(width=1.2, color=color),
                ),
                row=1,
                col=1,
            )

    # Bollinger (flexible column names from pandas_ta)
    bbu = next((c for c in plot_df.columns if str(c).startswith("BBU_")), None)
    bbl = next((c for c in plot_df.columns if str(c).startswith("BBL_")), None)
    if bbu and bbl:
        fig.add_trace(
            go.Scatter(
                x=plot_df.index,
                y=plot_df[bbu],
                mode="lines",
                name="BB Upper",
                line=dict(width=1, color="rgba(255,255,255,0.3)", dash="dot"),
            ),
            row=1,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=plot_df.index,
                y=plot_df[bbl],
                mode="lines",
                name="BB Lower",
                line=dict(width=1, color="rgba(255,255,255,0.3)", dash="dot"),
                fill="tonexty",
                fillcolor="rgba(128,128,128,0.1)",
            ),
            row=1,
            col=1,
        )

    # TP / SL lines
    if tp_sl and tp_sl.get("entry"):
        for level, color, label in [
            (tp_sl.get("entry"), "#ffffff", "Entry"),
            (tp_sl.get("sl"), "#ef5350", "Stop Loss"),
            (tp_sl.get("tp"), "#26a69a", "Take Profit"),
        ]:
            if level:
                fig.add_hline(
                    y=level,
                    line_dash="dash",
                    line_color=color,
                    annotation_text=f"{label}: {level}",
                    annotation_position="right",
                    row=1,
                    col=1,
                )

    # RSI
    if "rsi" in plot_df.columns:
        fig.add_trace(
            go.Scatter(
                x=plot_df.index,
                y=plot_df["rsi"],
                mode="lines",
                name="RSI",
                line=dict(color="#ffa726", width=1.5),
            ),
            row=2,
            col=1,
        )
        fig.add_hline(y=70, line_dash="dot", line_color="red", row=2, col=1)
        fig.add_hline(y=30, line_dash="dot", line_color="green", row=2, col=1)
        fig.add_hline(y=50, line_dash="dot", line_color="gray", row=2, col=1)

    # MACD (flexible column names)
    macd_c = next((c for c in plot_df.columns if str(c).startswith("MACD_") and "MACDs" not in str(c) and "MACDh" not in str(c)), None)
    macds_c = next((c for c in plot_df.columns if str(c).startswith("MACDs_")), None)
    macdh_c = next((c for c in plot_df.columns if str(c).startswith("MACDh_")), None)
    if macd_c:
        fig.add_trace(
            go.Scatter(
                x=plot_df.index,
                y=plot_df[macd_c],
                mode="lines",
                name="MACD",
                line=dict(color="#42a5f5", width=1.3),
            ),
            row=3,
            col=1,
        )
        if macds_c:
            fig.add_trace(
                go.Scatter(
                    x=plot_df.index,
                    y=plot_df[macds_c],
                    mode="lines",
                    name="Signal",
                    line=dict(color="#ef5350", width=1.1),
                ),
                row=3,
                col=1,
            )
        if macdh_c:
            colors = [
                "#26a69a" if v >= 0 else "#ef5350" for v in plot_df[macdh_c]
            ]
            fig.add_trace(
                go.Bar(
                    x=plot_df.index,
                    y=plot_df[macdh_c],
                    name="Histogram",
                    marker_color=colors,
                ),
                row=3,
                col=1,
            )

    fig.update_layout(
        height=720,
        template="plotly_dark",
        xaxis_rangeslider_visible=False,
        margin=dict(l=40, r=40, t=50, b=30),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        paper_bgcolor="#0e1117",
        plot_bgcolor="#0e1117",
    )
    fig.update_xaxes(showgrid=True, gridcolor="#222")
    fig.update_yaxes(showgrid=True, gridcolor="#222")

    return fig


def main():
    st.markdown(
        '<p class="main-header">🥇 XAUUSD Multi-Strategy Signal Engine</p>',
        unsafe_allow_html=True,
    )
    st.caption(
        "Multi-timeframe analysis • EMA • RSI • MACD • Bollinger • Stochastic • ADX • Supertrend • ATR-based TP/SL"
    )

    # Sidebar
    with st.sidebar:
        st.header("⚙️ Settings")
        api_key = st.text_input(
            "Twelve Data API Key",
            value=os.getenv("TWELVEDATA_API_KEY", TWELVEDATA_API_KEY or ""),
            type="password",
            help="Get a free key at https://twelvedata.com",
        )

        st.subheader("Timeframes")
        default_tfs = ["M15", "M30", "H1", "H4", "D1"]
        selected = st.multiselect(
            "Select timeframes to analyze",
            options=list(TIMEFRAMES.keys()),
            default=default_tfs,
        )

        primary_tf = st.selectbox(
            "Primary entry timeframe",
            options=selected or ["M15"],
            index=0 if "M15" in (selected or []) else 0,
        )

        st.subheader("Risk Parameters")
        sl_mult = st.slider("SL ATR Multiplier", 0.8, 3.0, 1.5, 0.1)
        tp_mult = st.slider("TP ATR Multiplier", 1.5, 5.0, 3.0, 0.1)

        refresh = st.button("🔄 Refresh Data", type="primary", use_container_width=True)

        st.markdown("---")
        st.markdown(
            """
            **How it works**
            1. Fetches live OHLCV from Twelve Data
            2. Calculates indicators on each TF
            3. Runs 7 strategies per timeframe
            4. Weights higher timeframes more heavily
            5. Filters ranging markets (ADX)
            6. Outputs BUY / SELL / NO TRADE + TP/SL
            """
        )
        st.caption("Not financial advice. For educational use only.")

    if not api_key:
        st.warning(
            "Please enter your Twelve Data API key in the sidebar (or set TWELVEDATA_API_KEY env var)."
        )
        st.info("Free tier available at [twelvedata.com](https://twelvedata.com)")
        return

    if not selected:
        st.warning("Select at least one timeframe.")
        return

    # Fetch data
    with st.spinner("Fetching multi-timeframe data from Twelve Data..."):
        try:
            data = load_multi_tf(api_key, tuple(sorted(selected)))
        except Exception as e:
            st.error(f"Failed to load data: {e}")
            st.stop()

    # Analyze each TF
    tf_results = {}
    for tf in selected:
        df = data.get(tf, pd.DataFrame())
        tf_results[tf] = analyze_timeframe(df, tf)

    # Overall signal
    overall = generate_overall_signal(tf_results, primary_tf=primary_tf)

    # Override TP/SL multipliers if user changed them
    if overall.get("tp_sl") and overall["direction"] != 0:
        entry = overall["tp_sl"]["entry"]
        atr = overall["tp_sl"]["atr"]
        overall["tp_sl"] = calculate_tp_sl(
            overall["direction"], entry, atr, sl_mult=sl_mult, tp_mult=tp_mult
        )

    # ========== SIGNAL BANNER ==========
    col1, col2, col3 = st.columns([2, 1, 1])

    with col1:
        action = overall["action"]
        if action == "BUY":
            st.markdown(
                f'<div class="signal-buy">🟢 BUY SIGNAL</div>',
                unsafe_allow_html=True,
            )
        elif action == "SELL":
            st.markdown(
                f'<div class="signal-sell">🔴 SELL SIGNAL</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<div class="signal-neutral">⚪ NO TRADE</div>',
                unsafe_allow_html=True,
            )

    with col2:
        st.metric("Confidence", f"{overall['confidence']:.0f}%")
    with col3:
        worth = "✅ Yes" if overall["is_worth_trading"] else "❌ No"
        st.metric("Worth Trading?", worth)

    st.info(overall["reason"])

    # ========== TP / SL ==========
    if overall.get("tp_sl") and overall["direction"] != 0:
        tp_sl = overall["tp_sl"]
        st.subheader("🎯 Trade Levels (ATR-based)")
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Entry", f"${tp_sl['entry']:,.2f}")
        c2.metric("Stop Loss", f"${tp_sl['sl']:,.2f}", delta=f"-{tp_sl['risk']}")
        c3.metric("Take Profit", f"${tp_sl['tp']:,.2f}", delta=f"+{tp_sl['reward']}")
        c4.metric("Risk : Reward", f"1 : {tp_sl['rr']}")
        c5.metric("ATR (14)", f"${tp_sl['atr']:,.2f}")

    # ========== MULTI-TF OVERVIEW ==========
    st.subheader("📊 Multi-Timeframe Consensus")
    overview_rows = []
    for tf in selected:
        res = tf_results[tf]
        if not res["valid"]:
            overview_rows.append(
                {
                    "Timeframe": tf,
                    "Score": "—",
                    "Bias": "No data",
                    "RSI": "—",
                    "ADX": "—",
                    "Key Signal": res.get("message", ""),
                }
            )
            continue
        vals = res["vals"]
        bias = {1: "🟢 BUY", -1: "🔴 SELL", 0: "⚪ Neutral"}[res["direction"]]
        overview_rows.append(
            {
                "Timeframe": tf,
                "Score": res["score"],
                "Bias": bias,
                "RSI": f"{vals.get('rsi', 0):.1f}" if vals.get("rsi") else "—",
                "ADX": f"{vals.get('adx', 0):.1f}" if vals.get("adx") else "—",
                "Key Signal": next(
                    (s.reason for s in res["signals"] if abs(s.weighted_score()) > 0.4),
                    "Mixed",
                ),
            }
        )

    st.dataframe(
        pd.DataFrame(overview_rows),
        use_container_width=True,
        hide_index=True,
    )

    # ========== STRATEGY BREAKDOWN ==========
    with st.expander("🔍 Strategy Breakdown (per timeframe)", expanded=False):
        for tf in selected:
            res = tf_results[tf]
            if not res["valid"]:
                continue
            st.markdown(f"**{tf}** — Score: `{res['score']}`")
            rows = []
            for s in res["signals"]:
                dir_icon = {1: "🟢", -1: "🔴", 0: "⚪"}[s.direction]
                rows.append(
                    {
                        "Strategy": s.name,
                        "Direction": dir_icon,
                        "Strength": f"{s.strength:.2f}",
                        "Weighted": f"{s.weighted_score():.2f}",
                        "Reason": s.reason,
                    }
                )
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    # ========== CHARTS ==========
    st.subheader("📈 Charts")
    chart_tf = st.selectbox(
        "Chart timeframe",
        options=selected,
        index=selected.index(primary_tf) if primary_tf in selected else 0,
    )

    df_chart = data.get(chart_tf, pd.DataFrame())
    if not df_chart.empty:
        fig = create_candlestick_chart(
            df_chart,
            chart_tf,
            tp_sl=overall.get("tp_sl") if chart_tf == primary_tf else None,
        )
        st.plotly_chart(fig, use_container_width=True)

        # Quick stats
        last = df_chart.iloc[-1]
        prev = df_chart.iloc[-2] if len(df_chart) > 1 else last
        change = last["close"] - prev["close"]
        change_pct = (change / prev["close"]) * 100 if prev["close"] else 0

        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Last Close", f"${last['close']:,.2f}", f"{change:+.2f} ({change_pct:+.2f}%)")
        s2.metric("High", f"${last['high']:,.2f}")
        s3.metric("Low", f"${last['low']:,.2f}")
        s4.metric("Candles loaded", len(df_chart))
    else:
        st.warning(f"No data for {chart_tf}")

    # Footer
    st.markdown("---")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    st.caption(
        f"Last updated: {now} • Data: Twelve Data • "
        "This tool is for educational purposes only. Trading gold involves substantial risk of loss."
    )


if __name__ == "__main__":
    main()
