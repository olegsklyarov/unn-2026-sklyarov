from __future__ import annotations

import json
from pathlib import Path


TRACE_PATH = Path("result.json")
FILTERED_TRACE_PATH = Path("result.project.json")
PROJECT_ROOT = Path("bot").resolve()


def main() -> None:
    data = json.loads(TRACE_PATH.read_text())
    trace_events = data.get("traceEvents", [])
    data["traceEvents"] = [
        event
        for event in trace_events
        if event.get("ph") == "M" or str(PROJECT_ROOT) in event.get("name", "")
    ]
    FILTERED_TRACE_PATH.write_text(json.dumps(data, ensure_ascii=False))
    print(FILTERED_TRACE_PATH)


if __name__ == "__main__":
    main()
