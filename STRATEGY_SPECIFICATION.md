# STRATEGY SPECIFICATION
**Project:** OrderFlow V5 — Unified Quantitative Strategy Core  
**Module:** Deterministic Strategy Engine (`backend/app/services/quant/strategies/`)  
**Status:** Unified & Verified Across Historical & Live Paths  
**Version:** 5.0.0

---

## 1. Unified Strategy Architecture

Every strategy inherits from `BaseStrategy` (`base.py`) and implements:
- `reset()`: Resets intraday session state at 09:15 IST session transitions.
- `on_market_event(event: MarketEvent)`: Evaluates incoming causal market bars.
- `validate_signal(signal: SignalEvent)`: Confirms structural validity prior to order placement.
- `invalidate_signal(signal: SignalEvent)`: Checks if price action has invalidated the setup.

All strategies operate on 5-minute OHLCV candles and enforce strict intraday square-off before 15:15 IST.

---

## 2. Strategy Specifications

### 2.1 Confirmed Order Block Retest (`OB_RETEST`)
- **Concept:** Identifies institutional absorption order blocks followed by an impulsive displacement candle, trading the retest into the order block zone.
- **Formation Rules:**
  1. Causal displacement candle breaking the prior 2-bar swing high with body size $\ge 0.85 \times \text{ATR}_{14}$.
  2. The originating bearish candle prior to displacement is defined as the Bullish Order Block zone:
     $$\text{Zone High } Z = \text{High}_{\text{orig}}, \quad \text{Zone Low} = \text{Low}_{\text{orig}}, \quad \text{SL} = \text{Low}_{\text{orig}} - 0.05$$
- **Retest & Confirmation Trigger:**
  1. Subsequent bar low penetrates into the zone ($\text{Low} \le Z$ and $\text{Close} \ge \text{Zone Low}$).
  2. Absorption tail confirmation: lower wick $\ge 25\%$ of the bar range or close $\ge$ open.
- **Target & Stop-Loss:**
  $$\text{Risk} = \max(\text{Close} \times 0.006, \text{Close} - \text{SL})$$
  $$\text{Target} = \text{Round}(\text{Close} + \max(\text{Risk} \times 2.8, \text{ATR} \times 2.2), 0.05)$$
  $$\text{Stop-Loss} = \text{Round}(\text{SL}, 0.05)$$
- **Max Holding Bars:** 40 bars (3 hours 20 minutes).

---

### 2.2 Opening Range Breakout (`ORB`)
- **Concept:** Captures morning institutional price discovery by establishing a 15-minute range (first three 5m bars) and trading the breakout.
- **Formation Rules:**
  1. Evaluates bars 0, 1, 2 of the session (09:15, 09:20, 09:25 IST).
  2. $\text{ORH} = \max(\text{High}_0, \text{High}_1, \text{High}_2)$
  3. $\text{ORL} = \min(\text{Low}_0, \text{Low}_1, \text{Low}_2)$
  4. $\text{Range Height} = \max(\text{ORH} \times 0.005, \text{ORH} - \text{ORL})$
- **Breakout Trigger:**
  - Bar index $\ge 3$: candle closes strictly above $\text{ORH}$ with volume $\ge 1.05 \times \text{AvgVolume}_{15m}$.
- **Target & Stop-Loss:**
  $$\text{Target} = \text{Round}(\text{ORH} + \text{Range Height} \times 2.6, 0.05)$$
  $$\text{Stop-Loss} = \text{Round}(\text{ORH} - \text{Range Height} \times 0.7, 0.05)$$
- **Max Holding Bars:** 30 bars (2.5 hours).

---

### 2.3 Institutional VWAP Pullback (`VWAP_PULLBACK`)
- **Concept:** Trades institutional trend continuation by entering on pullbacks to the session Volume-Weighted Average Price.
- **Formation Rules:**
  1. Causal VWAP accumulated strictly from session open:
     $$\text{VWAP}_t = \frac{\sum_{i=0}^t \text{TypicalPrice}_i \times \text{Volume}_i}{\sum_{i=0}^t \text{Volume}_i}$$
  2. Trend slope verification: $\text{VWAP}_t > \text{VWAP}_{t-3}$.
- **Entry Trigger:**
  - Pullback touch: bar low touches within $0.2\%$ of VWAP ($\text{Low} \le \text{VWAP} \times 1.002$) and closes above VWAP ($\text{Close} \ge \text{VWAP}$).
  - Bullish absorption wick $\ge 25\%$ of candle range.
- **Target & Stop-Loss:**
  $$\text{Risk} = \max(\text{Close} \times 0.006, \text{Close} - (\text{Low} - 0.10))$$
  $$\text{Target} = \text{Round}(\text{Close} + \text{Risk} \times 2.8, 0.05)$$
  $$\text{Stop-Loss} = \text{Round}(\text{Close} - \text{Risk}, 0.05)$$
- **Max Holding Bars:** 35 bars.

---

### 2.4 Sector Rotation Momentum (`SECTOR_MOMENTUM`)
- **Concept:** Enters equities exhibiting relative strength and decisive breakouts above recent swing highs during session trend phases.
- **Formation Rules:**
  1. Evaluates rolling 10-bar swing high $\text{PriorHigh} = \max_{i=t-10}^{t-1} \text{High}_i$.
  2. Decisive close above prior high: $\text{Close}_t > \text{PriorHigh}$.
  3. Volume expansion: $\text{Volume}_t \ge 1.10 \times \text{AvgVolume}_5$.
- **Target & Stop-Loss:**
  $$\text{Risk} = \max(\text{Close} \times 0.006, \text{Close} - \text{PriorLow})$$
  $$\text{Target} = \text{Round}(\text{Close} + \text{Risk} \times 2.8, 0.05)$$
  $$\text{Stop-Loss} = \text{Round}(\text{Close} - \text{Risk}, 0.05)$$
- **Max Holding Bars:** 40 bars.

---

### 2.5 Liquidity Sweep Reversal (`LIQUIDITY_SWEEP`)
- **Concept:** Fades false breakdown sweeps below morning support levels where sell-stop liquidity is harvested by institutional market makers.
- **Formation Rules:**
  1. Establishes session reference low from the opening 15 minutes ($\text{RefLow} = \min(\text{Low}_0, \text{Low}_1, \text{Low}_2)$).
  2. Sweep event: price pierces below $\text{RefLow}$ by up to $1.5\%$ but does not break down further.
  3. Decisive reclaim: candle closes back strictly above $\text{RefLow}$.
- **Target & Stop-Loss:**
  $$\text{Risk} = \max(\text{Close} \times 0.006, \text{Close} - (\text{Low} - 0.10))$$
  $$\text{Target} = \text{Round}(\text{Close} + \text{Risk} \times 2.8, 0.05)$$
  $$\text{Stop-Loss} = \text{Round}(\text{Low} - 0.10, 0.05)$$
- **Max Holding Bars:** 30 bars.

---

### 2.6 Unilateral Momentum Continuation (`MOMENTUM_CONTINUATION`)
- **Concept:** Identifies unilateral morning session trends with high directional asymmetry ($\ge 2.2:1$) and trades consolidation flag breakouts.
- **Formation Rules:**
  1. Upward asymmetry ratio:
     $$\text{Asymmetry} = \frac{\text{RunningHigh} - \text{SessionOpen}}{\max(0.01, \text{SessionOpen} - \text{RunningLow})} \ge 2.2$$
  2. 4-bar consolidation flag formed near the session high ($\le 1.5\%$ retracement from open).
  3. Decisive candle close breaking above flag high.
- **Target & Stop-Loss:**
  $$\text{Flag Height} = \max(\text{Close} \times 0.006, \text{FlagHigh} - \text{FlagLow})$$
  $$\text{Target} = \text{Round}(\text{Close} + \text{Flag Height} \times 2.8, 0.05)$$
  $$\text{Stop-Loss} = \text{Round}(\text{FlagLow} - 0.05, 0.05)$$
- **Max Holding Bars:** 40 bars.

---

## 3. Empirical Strategy Performance & Lifecycle Status

Evaluated across genuine 6-month historical NSE 5m dataset under ₹1,000 capital and Groww brokerage schedules:

| Strategy ID | Total Trades | Win Rate | Profit Factor | Net P&L (₹) | In-Sample | Out-of-Sample PF | Lifecycle Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `OB_RETEST` | 336 | 8.6% | 0.09 | -₹675.37 | 239 | 0.13 | `OUT_OF_SAMPLE_FAILED` |
| `ORB` | 120 | 12.5% | 0.11 | -₹284.27 | 76 | 0.18 | `OUT_OF_SAMPLE_FAILED` |
| `VWAP_PULLBACK` | 53 | 11.3% | 0.15 | -₹146.22 | 35 | 0.05 | `OUT_OF_SAMPLE_FAILED` |
| `SECTOR_MOMENTUM` | 426 | 7.5% | 0.09 | -₹597.38 | 273 | 0.17 | `OUT_OF_SAMPLE_FAILED` |
| `LIQUIDITY_SWEEP` | 153 | 7.2% | 0.07 | -₹400.82 | 113 | 0.13 | `OUT_OF_SAMPLE_FAILED` |
| `MOMENTUM_CONT` | 69 | 8.7% | 0.12 | -₹204.58 | 53 | 0.18 | `OUT_OF_SAMPLE_FAILED` |

### Key Quantitative Finding:
Under micro-capital (₹1,000) and discrete single-share allocation with realistic friction, standard price-action setups exhibit severe fee erosion. All 6 strategies legitimately fail out-of-sample hurdles and are **strictly restricted to Paper Trading**. Real user capital is protected against unproven deployment.
