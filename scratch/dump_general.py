import json
import sys

sys.path.insert(0, ".")
from backend.app.services.market_data.universe import UniverseManager

um = UniverseManager()
symbols = [s for s in um.get_all_symbols() if um.get_meta(s).sector == "GENERAL_DIVERSIFIED"]
print(f"Total GENERAL_DIVERSIFIED: {len(symbols)}")
for s in sorted(symbols):
    meta = um.get_meta(s)
    print(f"'{s}': '{meta.company_name}',")
