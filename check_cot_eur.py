from app import create_app
from db.models import CotEur
import pandas as pd

app = create_app()
with app.app_context():
    records = CotEur.query.order_by(CotEur.date.desc()).limit(10).all()
    print("DATE | OI | OI_CHG | NET_NC | NET_NC_CHG | IDX_3YR | NC_LONG_PCT")
    for r in records:
        print(f"{r.date} | {r.open_interest} | {r.oi_change} | {r.net_non_commercial} | {r.net_non_commercial_change} | {r.cot_index_nc_3yr} | {r.nc_long_pct}")
