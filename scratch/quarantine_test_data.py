import json
import os

journal_path = "backend/data/trading_journal.json"
monitor_path = "backend/data/active_monitored_trades.json"
quarantine_path = "backend/data/quarantined_test_trades.json"

if os.path.exists(journal_path):
    with open(journal_path, "r", encoding="utf-8") as f:
        recs = json.load(f)
        
    print(f"Total journal records: {len(recs)}")
    clean_recs = []
    quarantined = []
    
    for r in recs:
        sym = r.get("symbol", "").upper()
        tid = r.get("trade_id", "")
        notes = r.get("notes", "")
        
        # Check if test contaminated
        is_test = (
            "TEST" in sym or
            "TEST" in tid or
            "TESTSTOCK" in sym or
            "RESTART_PLAN" in notes or
            r.get("plan_id") == "RESTART_PLAN" or
            tid.startswith("TRD_TEST")
        )
        
        if is_test:
            r["environment"] = "TEST_QUARANTINE"
            r["quarantine_reason"] = "Automated integration test verification record"
            quarantined.append(r)
        else:
            if tid.startswith("JRNL_"):
                r["environment"] = "HISTORICAL_SAMPLE"
            else:
                r["environment"] = r.get("environment", "LIVE")
            clean_recs.append(r)
            
    print(f"Clean records remaining: {len(clean_recs)}")
    print(f"Quarantined records: {len(quarantined)}")
    
    with open(quarantine_path, "w", encoding="utf-8") as f:
        json.dump(quarantined, f, indent=2)
        
    with open(journal_path, "w", encoding="utf-8") as f:
        json.dump(clean_recs, f, indent=2)

if os.path.exists(monitor_path):
    with open(monitor_path, "r", encoding="utf-8") as f:
        m_trades = json.load(f)
        
    print(f"\nTotal monitored trades: {len(m_trades)}")
    seen_plans = set()
    clean_mon = []
    for t in m_trades:
        sym = t.get("symbol", "").upper()
        plan_id = t.get("plan_id", "")
        tid = t.get("trade_id", "")
        
        # Eliminate test stocks or duplicate plan_ids
        if "TEST" in sym or tid.startswith("TRD_TEST"):
            continue
        # Deduplicate active monitor
        dedup_key = f"{sym}_{plan_id}"
        if dedup_key in seen_plans:
            print(f"Deduplicating duplicate monitored trade: {tid} for {sym}")
            continue
        seen_plans.add(dedup_key)
        t["environment"] = "LIVE"
        clean_mon.append(t)
        
    print(f"Clean monitored trades remaining: {len(clean_mon)}")
    with open(monitor_path, "w", encoding="utf-8") as f:
        json.dump(clean_mon, f, indent=2)

print("Quarantine and deduplication complete.")
