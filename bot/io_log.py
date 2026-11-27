import functools
import inspect
import logging
import time
from collections.abc import Callable
from typing import TypeVar

logger = logging.getLogger("bot.io")

# Бот синхронный: вызовы вложены в одном потоке, поэтому глубина общая.
# Для asyncio логировать имя задачи и вести глубину отдельно в каждой задаче.
_depth = 0

T = TypeVar("T")


def logged_io(label: str) -> Callable[[type[T]], type[T]]:
    def decorate(cls: type[T]) -> type[T]:
        for name, member in list(vars(cls).items()):
            if name.startswith("_") or not inspect.isfunction(member):
                continue
            setattr(cls, name, _wrap(member, f"{label}.{name}"))
        return cls

    return decorate


def _wrap(fn: Callable[..., object], label: str) -> Callable[..., object]:
    @functools.wraps(fn)
    def wrapper(*args: object, **kwargs: object) -> object:
        global _depth
        indent = "  " * _depth
        logger.info("%s→ %s", indent, label)
        _depth += 1
        started = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            _depth -= 1
            elapsed = time.perf_counter() - started
            logger.info("%s← %s %.3fs", indent, label, elapsed)

    return wrapper
