import logging
import os


# ===================================================
# CREATE LOG DIRECTORY
# ===================================================

LOG_DIR = "logs"

os.makedirs(
    LOG_DIR,
    exist_ok=True
)


# ===================================================
# LOGGING CONFIG
# ===================================================

logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(name)s | "
        "%(message)s"
    ),
    handlers=[
        logging.FileHandler(
            "logs/app.log"
        ),
        logging.StreamHandler()
    ]
)


# ===================================================
# LOGGER INSTANCE
# ===================================================

logger = logging.getLogger(
    "healthbot"
)