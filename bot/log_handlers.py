"""Диагностика зарегистрированных хендлеров перед long polling."""

import logging
import operator

from aiogram import Router
from magic_filter import MagicFilter
from magic_filter.operations.call import CallOperation
from magic_filter.operations.cast import CastOperation
from magic_filter.operations.combination import (
    CombinationOperation,
    RCombinationOperation,
)
from magic_filter.operations.comparator import ComparatorOperation
from magic_filter.operations.extract import ExtractOperation
from magic_filter.operations.function import FunctionOperation
from magic_filter.operations.getattr import GetAttributeOperation
from magic_filter.operations.getitem import GetItemOperation
from magic_filter.operations.selector import SelectorOperation
from magic_filter.util import (
    and_op,
    contains_op,
    in_op,
    not_contains_op,
    not_in_op,
    or_op,
)

logger = logging.getLogger(__name__)

_SYMBOLS = {
    operator.eq: "==",
    operator.ne: "!=",
    operator.lt: "<",
    operator.gt: ">",
    operator.le: "<=",
    operator.ge: ">=",
    operator.and_: "&",
    operator.or_: "|",
    operator.xor: "^",
    operator.add: "+",
    operator.sub: "-",
    operator.mul: "*",
    operator.truediv: "/",
    operator.floordiv: "//",
    operator.mod: "%",
    operator.pow: "**",
    operator.matmul: "@",
    operator.lshift: "<<",
    operator.rshift: ">>",
    operator.is_: "is",
    operator.is_not: "is not",
    and_op: "&",
    or_op: "|",
}

_METHODS = {
    contains_op: "contains",
    not_contains_op: "not_contains",
    in_op: "in_",
    not_in_op: "not_in",
    len: "len",
}


def log_handlers(router: Router, indent: int = 0) -> None:
    """Вывести роутер, его хендлеры и вложенные роутеры."""
    pad = "  " * indent
    logger.debug("%s%s", pad, type(router).__name__)
    for event_name, observer in router.observers.items():
        for handler in observer.handlers:
            callback = handler.callback
            where = f"{callback.__module__}.{callback.__qualname__}"
            filters = _describe_filters(handler.filters)
            line = f"{event_name} -> {where}"
            if filters:
                line = f"{line} | {filters}"
            logger.debug("%s  %s", pad, line)
    for child in router.sub_routers:
        log_handlers(child, indent + 1)


def _describe_filters(filters: list | None) -> str:
    if not filters:
        return ""
    return ", ".join(_describe_filter(item) for item in filters)


def _describe_filter(event_filter: object) -> str:
    magic = getattr(event_filter, "magic", None)
    if isinstance(magic, MagicFilter):
        return _render_magic(magic)
    callback = getattr(event_filter, "callback", None)
    if callback is not None:
        rendered = str(callback)
        if not rendered.startswith("<"):
            return rendered
        name = getattr(callback, "__qualname__", type(callback).__name__)
        return f"{getattr(callback, '__module__', '')}.{name}"
    return type(event_filter).__name__


def _render_magic(magic: MagicFilter) -> str:
    expr = "F"
    for operation in magic._operations:
        expr = _apply(expr, operation)
    return expr


def _apply(expr: str, operation: object) -> str:
    if isinstance(operation, GetAttributeOperation):
        return f"{expr}.{operation.name}"
    if isinstance(operation, GetItemOperation):
        return f"{expr}[{_value(operation.key)}]"
    if isinstance(operation, CallOperation):
        return f"{expr}({_args(operation.args, operation.kwargs)})"
    if isinstance(operation, ComparatorOperation):
        return f"{expr} {_symbol(operation.comparator)} {_value(operation.right)}"
    if isinstance(operation, CombinationOperation):
        return f"{expr} {_symbol(operation.combinator)} {_value(operation.right)}"
    if isinstance(operation, RCombinationOperation):
        return f"{_value(operation.left)} {_symbol(operation.combinator)} {expr}"
    if isinstance(operation, FunctionOperation):
        return _apply_function(expr, operation)
    if isinstance(operation, CastOperation):
        return f"{expr}.cast({_callable_name(operation.func)})"
    if isinstance(operation, ExtractOperation):
        return f"{expr}.extract({_render_magic(operation.extractor)})"
    if isinstance(operation, SelectorOperation):
        return f"{expr}[{_render_magic(operation.inner)}]"
    return f"{expr}.{type(operation).__name__}"


def _apply_function(expr: str, operation: FunctionOperation) -> str:
    function = operation.function
    if function is operator.not_:
        return f"~{expr}"
    if function is operator.pos:
        return f"+{expr}"
    if function is operator.neg:
        return f"-{expr}"
    method = _METHODS.get(function)
    if method == "len":
        return f"{expr}.len()"
    if method is not None:
        return f"{expr}.{method}({_args(operation.args, operation.kwargs)})"
    pattern = getattr(getattr(function, "__self__", None), "pattern", None)
    mode = getattr(function, "__name__", None)
    if pattern is not None and mode in {
        "match",
        "search",
        "findall",
        "finditer",
        "fullmatch",
    }:
        return f"{expr}.regexp({pattern!r}, mode={mode!r})"
    rendered_args = _args(operation.args, operation.kwargs)
    if rendered_args:
        return f"{expr}.func({_callable_name(function)}, {rendered_args})"
    return f"{expr}.func({_callable_name(function)})"


def _symbol(function: object) -> str:
    return _SYMBOLS.get(function, getattr(function, "__name__", repr(function)))


def _value(value: object) -> str:
    if isinstance(value, MagicFilter):
        rendered = _render_magic(value)
        if " " in rendered:
            return f"({rendered})"
        return rendered
    return repr(value)


def _args(args: tuple, kwargs: dict) -> str:
    parts = [_value(arg) for arg in args]
    parts.extend(f"{key}={_value(item)}" for key, item in kwargs.items())
    return ", ".join(parts)


def _callable_name(function: object) -> str:
    name = getattr(function, "__qualname__", None) or getattr(
        function, "__name__", None
    )
    module = getattr(function, "__module__", None)
    if name and module and module != "builtins":
        return f"{module}.{name}"
    return name or repr(function)
