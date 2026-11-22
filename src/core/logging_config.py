"""Настройка логирования приложения.

Вызывается один раз при старте (в app.py). В модулях используйте:
    import logging
    logger = logging.getLogger(__name__)
"""

import logging
import sys


def setup_logging(debug: bool = False) -> None:
    """Настраивает корневой логгер: формат, уровень, вывод в stdout."""
    level = logging.DEBUG if debug else logging.INFO

    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
        force=True,  # перезаписать конфигурацию uvicorn
    )

    # Понижаем шум от сторонних библиотек
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
