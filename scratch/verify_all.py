import urllib.request
import json
import time

def check_endpoint(name, url, method="GET", data=None):
    try:
        req = urllib.request.Request(url, method=method)
        if data:
            req.add_header('Content-Type', 'application/json')
            req.data = json.dumps(data).encode('utf-8')
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = resp.read().decode('utf-8')
            res = json.loads(body) if resp.headers.get_content_type() == 'application/json' else body[:100]
            print(f"[PASS] {name} ({resp.status}): OK")
            return res
    except Exception as e:
        print(f"[FAIL] {name}: {e}")
        return None

def check_frontend(url):
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=10) as resp:
            print(f"[PASS] Frontend ({resp.status}): HTTP {resp.status} Ready")
            return True
    except Exception as e:
        print(f"[FAIL] Frontend: {e}")
        return False

if __name__ == "__main__":
    print("Waiting 3 seconds for servers...")
    time.sleep(3)
    
    # 1. Health
    check_endpoint("Backend Health", "http://127.0.0.1:8000/health")
    
    # 2. Market Regime
    regime = check_endpoint("Market Regime", "http://127.0.0.1:8000/api/v1/market/regime")
    if regime:
        print(f"   -> Regime: {regime.get('regime')} | Advance: {regime.get('advances')} | Decline: {regime.get('declines')}")
    
    # 3. Sector Drill Down
    drill = check_endpoint("Sector Drill Down (IT)", "http://127.0.0.1:8000/api/v1/market/sector/NIFTY%20IT/drill-down?capital=2500")
    if drill:
        print(f"   -> Leading stocks: {len(drill.get('leading_stocks', []))} | Affordable: {len(drill.get('affordable_candidates', []))}")
    
    # 4. Strategy Catalog
    strategies = check_endpoint("Strategy Catalog", "http://127.0.0.1:8000/api/v1/backtest/strategies")
    if strategies:
        print(f"   -> Strategies available: {len(strategies)}")

    # 5. Run Backtest
    bt = check_endpoint("Run Backtest", "http://127.0.0.1:8000/api/v1/backtest/run", method="POST", data={
        "strategy_id": "OB_RETEST",
        "symbol": "SBIN",
        "days": 30,
        "capital": 10000,
        "brokerage": "GROWW"
    })
    if bt:
        print(f"   -> Win Rate: {bt.get('win_rate_pct')}% | Net Expectancy: ₹{bt.get('net_expectancy')} | Trades: {bt.get('total_trades')}")

    # 6. Advisor Plan Generation
    plan = check_endpoint("Advisor Plan (₹2,000, Risk ₹50)", "http://127.0.0.1:8000/api/v1/advisor/plan", method="POST", data={
        "capital": 2000,
        "max_risk_rupees": 50,
        "preferred_side": "ANY",
        "brokerage": "GROWW"
    })
    if plan:
        print(f"   -> Decision: {plan.get('decision')} | Stock: {plan.get('symbol')} | Qty: {plan.get('allocated_quantity')}")
        print(f"   -> Summary: {plan.get('plain_english_summary')}")

    # 7. Monitor Trades
    monitor_res = check_endpoint("Monitor Status", "http://127.0.0.1:8000/api/v1/monitor/status")
    if monitor_res:
        trades = monitor_res.get('active_trades', [])
        print(f"   -> Active monitored trades count: {len(trades)}")

    # 8. Journal Stats
    stats = check_endpoint("Journal Stats", "http://127.0.0.1:8000/api/v1/journal/stats")
    if stats:
        print(f"   -> Total Trades: {stats.get('total_trades')} | Net PnL: ₹{stats.get('total_net_pnl')} | Fee Drag: {stats.get('fee_drag_pct')}%")

    # 9. Frontend
    check_frontend("http://localhost:3000")
