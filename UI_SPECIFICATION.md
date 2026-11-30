# ORDERFLOW — HIGH-DENSITY TRADING TERMINAL UI SPECIFICATION

## 1. Design Philosophy & Information Architecture
OrderFlow's Trading Terminal is inspired by institutional quantitative terminals (Bloomberg, OrderBlock) rather than generic consumer brokerage dashboards. It prioritizes information density, visual hierarchy, instant pattern recognition, and smooth 60 FPS connected interaction.

### Color Palette & Theme Tokens
The interface utilizes a near-black, low-eyestrain dark palette accented with neon status colors:
- **Terminal Canvas Background:** `#0B0E14` (Deep obsidian)
- **Card & Section Panels:** `#121721` (Subtle navy dark)
- **Elevated Controls & Hover:** `#182030`
- **Panel Borders & Gridlines:** `#1E2638`
- **Neutral Baseline:** `#94A3B8` (Slate-400)
- **Bullish / Buying Accent:** Subtle Neon Green `#00C076`
- **Bearish / Selling Accent:** Crimson Red `#FF3B53`
- **Active Focus & Selection:** Electric Cyan `#38BDF8`
- **Choppy / Cautionary Accent:** Amber `#FBBF24`
- **Primary Text:** `#E2E8F0` (Slate-200) & `#FFFFFF`

---

## 2. 3-Column Connected Financial Visualization

```
+---------------------------------------------------------------------------------------------------------+
|                                    ORDERFLOW HEADER & TELEMETRY STRIP                                   |
| Logo | IST Clock | [DEMO FEED / LIVE FEED] | Bull: 24 / Bear: 18 / Choppy: 44 | Navigation Tabs         |
+---------------------------------------------------------------------------------------------------------+
| Layout Toggle: [ 3-Column Visualizer (40 / 30 / 30) ] [ Table Inspection Mode ]                        |
+-------------------------------------+-----------------------------------+-------------------------------+
| LEFT SECTION (~40%)                 | MIDDLE SECTION (~30%)             | RIGHT SECTION (~30%)          |
| Market Trajectories                 | Analytical Tiles                  | Spotlight Picks               |
|                                     |                                   |                               |
| • Central Neutral Baseline (0.0)    | • Upper Quadrant:                 | • 3 Confirmed Bullish Picks   |
| • Rising Neon Green Bezier Curves   |   Bullish Contenders (Top 20)     | • 3 Confirmed Bearish Picks   |
| • Falling Crimson Bezier Curves     |   (Symbol, LTP, Chg%, ADR, OI)    | • Mini Candlestick Series     |
| • Gridlines (+1x, +2x, +3x ADR)     |                                   | • Confirmed OB Zones          |
| • Interactive Hover Cross-Sync      | • Lower Quadrant:                 | • Entry Z, SL, Target R1/R2   |
| • Real-time HUD Tooltip             |   Bearish Contenders (Top 20)     | • Long/Short Build-Up OI      |
| • D3.js 60 FPS Interpolation        | • Synchronized Hover Glow         | • "₹1K Setup" 1-Click CTA     |
+-------------------------------------+-----------------------------------+-------------------------------+
```

### Column 1: Left Section (~40% Viewport Width)
- **Component:** `MarketTrajectoryCanvas.tsx`
- **Purpose:** Market-wide visual representation of directional momentum across the NSE F&O universe normalized by each equity's 35-session historical Average Daily Range (ADR).
- **Core Features:**
  1. **Central Neutral Baseline ($Y = 0.0$):** Dotted horizontal line marking the session open equilibrium.
  2. **Bullish Trajectory Curves:** Upward-arching smooth bezier curves in `#00C076`, plotting each stock's normalized directional excursion ($0.0 \rightarrow 3.5\times$ ADR).
  3. **Bearish Trajectory Curves:** Downward-arching smooth bezier curves in `#FF3B53`, plotting each stock's downward excursion.
  4. **Choppy Baseline Clustering:** Sideways consolidation stocks clustered near the center in amber `#FBBF24`.
  5. **ADR Reference Lines:** Horizontal grid markers at $\pm 1.0\times$, $\pm 2.0\times$, and $\pm 3.0\times$ ADR.
  6. **Connected Hover Synchronization:** Hovering over any trajectory curve dims unrelated curves, highlights the active trajectory in glowing electric cyan (`#38BDF8`), and synchronizes the active stock state across the Middle and Right columns.
  7. **Floating HUD Tooltip:** Displays symbol, company name, sector, LTP, intraday change %, normalized strength ratio, and asymmetry ratio.
  8. **Filter Controls:** Toggle between `Contenders (40)`, `Picks (6)`, and `All F&O (86)`.

### Column 2: Middle Section (~30% Viewport Width)
- **Component:** `AnalyticalTiles.tsx`
- **Purpose:** Dense analytical ranking tiles providing instant access to stock strength, momentum, and futures open interest classification.
- **Core Features:**
  1. **Upper Quadrant (Bullish Top 20):** Scrollable container displaying the top 20 bullish candidates ranked by normalized strength score where dominant excursion $> 2\times$ opposite excursion.
  2. **Lower Quadrant (Bearish Top 20):** Scrollable container displaying the top 20 bearish candidates.
  3. **High-Density Tile Metadata:**
     - Directional rank number (#1 to #20).
     - Symbol and sector badge.
     - Current LTP and change percentage.
     - Strength multiplier (e.g. `2.42x ADR`) and Asymmetry ratio (e.g. `3.8:1`).
     - Mini inline SVG sparklines showing recent price trajectory.
     - Futures OI classification badge (`Long Build-Up`, `Short Build-Up`, `Short Covering`, `Long Unwinding`).
  4. **Cross-Column Highlighting:** Seamlessly highlights when the corresponding stock is hovered in Column 1 or Column 3.

### Column 3: Right Section (~30% Viewport Width)
- **Component:** `SpotlightPicksColumn.tsx`
- **Purpose:** Showcases the exactly 3 Bullish and 3 Bearish institutional setups selected by OrderFlow's sector diversification and event-exclusion filter.
- **Core Features:**
  1. **Pick Cards:** 3 vertically stacked Bullish cards and 3 vertically stacked Bearish cards.
  2. **Mini Candlestick & Order Block Visualizer:**
     - High-density SVG candlestick series representing the 5-minute formation bars.
     - Shaded institutional Order Block zone (neon green box for Bullish OB, crimson red box for Bearish OB).
     - Key structural price lines: Entry Zone ($Z$), Invalidation Stop-Loss ($SL$), and Targets ($R_1 / R_2$ or $S_1 / S_2$).
     - Calculated Net Risk-to-Reward ratio (e.g. `1:2.2`).
  3. **Action Triggers:**
     - `Inspect OB Zone`: Opens the 10-Second Order Block Popup with interactive TradingView chart, volume footprint, and liquidity levels.
     - `₹1K Setup`: Directly transmits the symbol into the Personal Trade Advisor panel for instant capital-aware order sizing and fee optimization.

---

## 3. Alternative Inspection Modes
- **Table Inspection Mode (`TopBoards.tsx`):** Users who prefer tabular inspection can toggle to Table Mode with one click, providing sortable columns for Rank, Symbol, Sector, LTP, Change %, Strength, Asymmetry Ratio, and Action triggers.
- **10-Second Order Block Popup (`OrderBlockPopup.tsx`):** Full-screen analytical modal featuring interactive TradingView Lightweight Charts, Fair Value Gap (FVG) highlights, confirmation time markers, liquidity target boards ($Z, R_1-R_4, S_1-S_4$), and 1-click advisor handoff.

---

## 4. Telemetry Status Header
The persistent header dynamically updates with the feed status:
- **`LIVE FEED`** (Neon Green): Real Upstox WebSocket V3 streaming with $\ge 80\%$ market coverage.
- **`DEMO FEED`** (Electric Cyan): Deterministic replay and simulation engine running within circuit limits.
- **`HISTORICAL REPLAY`** (Sky Blue): Historical session replay.
- **`DATA STALE`** (Amber): Feed staleness $> 120$ seconds; live trade recommendations are disabled for user safety.
- **`MARKET CLOSED`** (Slate Gray): Session outside 09:15–15:30 IST.
- **`DISCONNECTED`** (Crimson Red): Backend connectivity lost.
