import os

import psycopg2
from flask import Flask, jsonify
from flask_cors import CORS

from config import DATABASE_URL
from routes.auth_routes import auth_bp
from routes.escrow_routes import escrow_bp
from routes.favorites_routes import favorites_bp
from routes.listings_routes import listings_bp
from routes.recommendations_routes import recommendations_bp
from routes.stations_routes import stations_bp
from utils import error

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set. Copy .env.example to .env and fill it in.")

app = Flask(__name__)
CORS(app)

for blueprint in (
    auth_bp,
    listings_bp,
    stations_bp,
    escrow_bp,
    recommendations_bp,
    favorites_bp,
):
    app.register_blueprint(blueprint)


@app.route("/api/health", methods=["GET"])
def health_check():
    return jsonify({"status": "healthy", "service": "Sahl Backend API"})


@app.errorhandler(psycopg2.Error)
def handle_database_error(exc):
    app.logger.exception("Database error")
    return error("Database error. Please try again.", 500)


if __name__ == "__main__":
    # Debug mode (and its interactive debugger) is opt-in and bound to localhost.
    # Run with:  FLASK_DEBUG=1 python main.py
    # To expose the server on your network deliberately:  SAHL_HOST=0.0.0.0 python main.py
    debug = os.environ.get("FLASK_DEBUG") == "1"
    host = os.environ.get("SAHL_HOST", "127.0.0.1")
    app.run(host=host, port=5000, debug=debug)