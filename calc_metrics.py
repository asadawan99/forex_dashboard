from app import create_app
from scheduler.fetch_cot import calculate_metrics_all

app = create_app()
calculate_metrics_all(app)
print("Calculation complete.")
