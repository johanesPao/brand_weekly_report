import os
import logging
from datetime import datetime
from pathlib import Path


def setup_logging(output_path: str):
    Path(output_path).mkdir(parents=True, exist_ok=True)

    log_file = (
        Path(output_path) / f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    )

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[logging.FileHandler(log_file), logging.StreamHandler()],
    )
    return logging.getLogger(__name__)


def get_week_number() -> int:
    return datetime.now().isocalendar()[1]


def get_current_year() -> int:
    return datetime.now().year


def format_currency(value: float) -> str:
    return f"${value:,.2f}"


def format_percentage(value: float) -> str:
    return f"{value:.1f}%"
