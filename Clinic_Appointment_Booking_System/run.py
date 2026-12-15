"""Entry point: creates the database, seeds demo data and serves the app.

Run with:  python run.py
"""
from app import create_app
from extensions import db
import seed

app = create_app()


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        seed.ensure_seed_data()
    app.run(debug=True)
