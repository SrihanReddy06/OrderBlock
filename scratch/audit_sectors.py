import json
import os
import sys

def audit_sectors():
    p = "backend/data/upstox_fno_universe.json"
    with open(p, "r", encoding="utf-8") as f:
        data = json.load(f)
    print(f"Total universe stocks: {len(data)}")
    
    # Check universe.py SECTOR_LOOKUP
    sys.path.insert(0, ".")
    from backend.app.services.market_data.universe import SECTOR_LOOKUP, UniverseManager
    um = UniverseManager()
    
    sector_counts = {}
    general_stocks = []
    for s in um.get_all_symbols():
        meta = um.get_meta(s)
        sector = meta.sector
        sector_counts[sector] = sector_counts.get(sector, 0) + 1
        if sector == "GENERAL_DIVERSIFIED":
            general_stocks.append((s, meta.company_name))
            
    print("\nCurrent Sector Breakdown:")
    for sec, cnt in sorted(sector_counts.items(), key=lambda x: -x[1]):
        print(f"  {sec}: {cnt}")
        
    print(f"\nGeneral Diversified Count: {len(general_stocks)}")
    print("Sample general stocks:", general_stocks[:20])

if __name__ == "__main__":
    audit_sectors()
