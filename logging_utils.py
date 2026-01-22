import logging
from logging.handlers import RotatingFileHandler
import os

def setup_logging(app, log_dir="logs", filename="app.log"):
    os.makedirs(log_dir, exist_ok=True)

    handler = RotatingFileHandler(
        os.path.join(log_dir, filename),
        maxBytes=1_000_000,   # 1MB
        backupCount=3
    )
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )
    handler.setFormatter(formatter)
    handler.setLevel(logging.INFO)

    app.logger.setLevel(logging.INFO)
    app.logger.addHandler(handler)

    # Silenzia un po' il rumore di werkzeug se vuoi:
    logging.getLogger("werkzeug").setLevel(logging.WARNING)