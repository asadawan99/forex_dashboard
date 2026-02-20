import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
import pandas as pd

load_dotenv('config.env')
db_url = os.getenv('DATABASE_URL') or os.getenv('SUPABASE_URI')

engine = create_engine(db_url)
df = pd.read_sql("SELECT currency, date, open_interest, oi_change, net_non_commercial, net_non_commercial_change, cot_index_nc_3yr, nc_long_pct FROM cot_eur ORDER BY date DESC LIMIT 4", engine)
print(df.to_string())
