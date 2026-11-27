import re
import unittest

from bot.io_log import logged_io

_DURATION = re.compile(r" \d+\.\d{3}s$")


@logged_io("storage")
class _Storage:
    def first(self) -> None:
        return None

    def second(self) -> None:
        return None

    def outer(self) -> str:
        return self.inner()

    def inner(self) -> str:
        return "ok"

    def boom(self) -> None:
        raise RuntimeError("fail")


class LoggedIoTest(unittest.TestCase):
    def test_calls_are_logged_in_order_and_do_not_overlap(self) -> None:
        storage = _Storage()

        with self.assertLogs("bot.io", level="INFO") as captured:
            storage.first()
            storage.second()

        self.assertEqual(
            [_event(record.getMessage()) for record in captured.records],
            [
                (0, "→", "storage.first"),
                (0, "←", "storage.first"),
                (0, "→", "storage.second"),
                (0, "←", "storage.second"),
            ],
        )
        for record in captured.records:
            if record.getMessage().lstrip().startswith("←"):
                self.assertIsNotNone(_DURATION.search(record.getMessage()))

    def test_nested_call_is_indented(self) -> None:
        storage = _Storage()

        with self.assertLogs("bot.io", level="INFO") as captured:
            self.assertEqual(storage.outer(), "ok")

        self.assertEqual(
            [_event(record.getMessage()) for record in captured.records],
            [
                (0, "→", "storage.outer"),
                (2, "→", "storage.inner"),
                (2, "←", "storage.inner"),
                (0, "←", "storage.outer"),
            ],
        )

    def test_exception_still_logs_the_end(self) -> None:
        storage = _Storage()

        with (
            self.assertLogs("bot.io", level="INFO") as captured,
            self.assertRaises(RuntimeError),
        ):
            storage.boom()

        self.assertEqual(
            [_event(record.getMessage()) for record in captured.records],
            [
                (0, "→", "storage.boom"),
                (0, "←", "storage.boom"),
            ],
        )


def _event(message: str) -> tuple[int, str, str]:
    indent = len(message) - len(message.lstrip(" "))
    parts = message.lstrip().split(" ")
    return indent, parts[0], parts[1]
