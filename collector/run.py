import argparse, logging, os
from src.runner import collect
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
parser=argparse.ArgumentParser(); parser.add_argument("--config",default="../config/series.json"); parser.add_argument("--state",default="data/state.json"); parser.add_argument("--delay",type=float,default=2); parser.add_argument("--series-from-sheets",action="store_true"); args=parser.parse_args()
result=collect(args.config,args.state,args.delay,args.series_from_sheets or os.environ.get("SERIES_URLS_FROM_SHEETS","false").lower()=="true")
for failure in result.get("failures", []):
    logging.error("series_failed code=%s type=%s reason=%s", failure.get("series_code"), failure.get("type"), failure.get("reason"))
if os.environ.get("GOOGLE_SHEETS_ID"):
    from src.sheets import sync_to_google_sheets
    sync_to_google_sheets(list(result["cards"].values()),result["price_history"],result["stock_history"],result["run_log"])
if result["failures"]: raise SystemExit(2)

