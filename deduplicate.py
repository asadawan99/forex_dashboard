from app import create_app
from db.models import db, ASSET_MODELS
from sqlalchemy import text

app = create_app()

with app.app_context():
    for currency, ModelClass in ASSET_MODELS.items():
        table_name = ModelClass.__tablename__
        print(f"Cleaning {table_name}...")
        
        # Keep the record with the maximum ID for each date, delete the rest
        sql = text(f"""
            DELETE FROM {table_name}
            WHERE id NOT IN (
                SELECT MAX(id)
                FROM {table_name}
                GROUP BY date
            );
        """)
        
        result = db.session.execute(sql)
        print(f"Deleted {result.rowcount} duplicate rows in {table_name}")
    
    db.session.commit()
    print("Database deduplication complete.")
