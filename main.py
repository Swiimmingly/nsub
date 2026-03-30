# import all modules
import os
from dotenv import load_dotenv
from database import create_tables, seed_netflix_plans, get_db
from routes import app
from logger import setup_logger


# initialize app (config, DB, logging)
load_dotenv()

logger = setup_logger(__name__)


def initialize_app():
    """Runs all startup tasks before the server begins accepting requests."""

    logger.info("Initializing app...")

    # 1. Create DB tables if they don't exist
    logger.info("Setting up database tables...")
    create_tables()

    # 2. Seed Netflix plans if the table is empty
    logger.info("Seeding Netflix plans...")
    db = next(get_db())
    try:
        seed_netflix_plans(db)
    finally:
        db.close()

    logger.info("App initialized successfully.")

# call the starting function or start the server


# if __name__ == "__main__": guard
if __name__ == "__main__":
    initialize_app()

    debug_mode = os.getenv("DEBUG", "false").lower() == "true"
    port       = int(os.getenv("PORT", 5000))
    host       = os.getenv("HOST", "127.0.0.1")

    logger.info(f"Starting server on {host}:{port} (debug={debug_mode})")
    app.run(host=host, port=port, debug=debug_mode)