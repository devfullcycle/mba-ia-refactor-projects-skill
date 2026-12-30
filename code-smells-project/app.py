import logging
from pathlib import Path

from dotenv import load_dotenv

from src.app import create_app
from src.config.settings import carregar_settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
load_dotenv(Path(__file__).with_name(".env"))

settings = carregar_settings()
app = create_app(settings)

if __name__ == "__main__":
    app.run(host=settings.host, port=settings.port, debug=settings.debug)
