# 🥇 XAUUSD Multi-Strategy Signal Engine

Professional-grade **Gold (XAU/USD)** trading signal dashboard powered by **Twelve Data**.

It analyzes **multiple timeframes** (M1 → D1) using **7 technical strategies**, produces a consensus **BUY / SELL / NO TRADE** decision, and calculates **ATR-based Take Profit & Stop Loss**.

> ⚠️ **Educational use only.** This is **not** financial advice. Past performance is not indicative of future results. Gold trading involves high risk of loss.

---

## Features

| Feature | Description |
|---------|-------------|
| **Multi-timeframe** | M1, M5, M15, M30, H1, H4, D1 |
| **Strategies** | EMA Crossover, RSI, MACD, Bollinger Bands, Stochastic, ADX + Supertrend, Price Action |
| **Consensus engine** | Higher timeframes weighted more heavily |
| **Market filter** | Avoids ranging markets when ADX is low |
| **Risk management** | ATR-based SL / TP with configurable Risk:Reward |
| **Charts** | Interactive Plotly candlesticks + RSI + MACD + EMAs + Bollinger |
| **Deploy ready** | Streamlit → Render / Railway / any Python host |

---

## Quick Start (Local)

### 1. Clone & install

```bash
git clone https://github.com/YOUR_USERNAME/xauusd-signals.git
cd xauusd-signals
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. API Key

1. Create a free account at [twelvedata.com](https://twelvedata.com)
2. Copy your API key
3. Either:
   - Create a `.env` file:
     ```
     TWELVEDATA_API_KEY=your_key_here
     ```
   - Or paste the key in the sidebar when the app runs

### 3. Run

```bash
streamlit run app.py
```

Open http://localhost:8501

---

## Deploy on Render

1. Push this repository to **GitHub**
2. Go to [render.com](https://render.com) → **New → Web Service**
3. Connect your GitHub repo
4. Settings:

| Setting | Value |
|---------|-------|
| **Runtime** | Python 3 |
| **Build Command** | `pip install -r requirements.txt` |
| **Start Command** | `streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true` |
| **Plan** | Free (or Starter) |

5. Under **Environment** add:

```
TWELVEDATA_API_KEY = your_api_key_here
```

6. Deploy. Your app will be live at `https://your-service.onrender.com`

> Free tier spins down after ~15 min of inactivity. First request after sleep takes ~30–60 s.

You can also use the included `render.yaml` for one-click Blueprint deploy.

---

## How the Signal Engine Works

1. **Fetch** OHLCV for every selected timeframe from Twelve Data
2. **Compute indicators** on each TF (EMA 9/21/50/200, RSI 14, MACD, Bollinger, Stochastic, ATR, ADX, Supertrend)
3. **Run 7 strategies** independently on each timeframe
4. **Weight** results (D1 & H4 have higher influence than M1/M5)
5. **Filter**:
   - If majority of TFs show low ADX → **NO TRADE** (ranging)
   - If consensus score is weak → **NO TRADE**
6. **Output**:
   - Action: BUY / SELL / NO TRADE
   - Confidence %
   - Entry, Stop Loss, Take Profit (ATR multiples)
   - Risk:Reward ratio

### Default Risk Settings
- Stop Loss = **1.5 × ATR**
- Take Profit = **3.0 × ATR** → Risk:Reward **1 : 2**

You can change these in the sidebar.

---

## Project Structure

```
xauusd-signals/
├── app.py              # Streamlit dashboard
├── config.py           # Parameters & weights
├── data_fetcher.py     # Twelve Data client
├── indicators.py       # Technical indicators
├── signal_engine.py    # Strategies + consensus logic
├── requirements.txt
├── .env.example
├── render.yaml
└── README.md
```

---

## API Credits (Twelve Data Free Plan)

- Free plan ≈ **800 credits / day**
- Each timeframe request costs **1 credit**
- Fetching 5 timeframes ≈ 5 credits per refresh
- Cache is set to 60 seconds to stay within limits

Upgrade if you need higher frequency or more history.

---

## Disclaimer

This software is provided for **educational and research purposes only**.  
It does **not** constitute investment advice.  

Trading precious metals and CFDs involves significant risk of loss and is not suitable for all investors.  
Always do your own research and never risk money you cannot afford to lose.

---

## License

MIT
```
