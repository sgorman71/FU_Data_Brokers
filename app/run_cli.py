"""Run upstream with process-local dashboard options."""

import os
import sys
from pathlib import Path


def cap_queue(tracker, cap):
    # Upstream auto raises small limits to 20 when draining the backlog.
    original = tracker.send_queue

    def limited(state, limit, *args, **kwargs):
        return original(state, min(limit, cap), *args, **kwargs)

    tracker.send_queue = limited


if __name__ == "__main__":
    from ma_wording import applied

    sys.path.insert(0, str(Path.cwd() / "src"))
    from fuck_data_brokers import main, tracker

    if sys.argv[1] == "send" or "--send" in sys.argv:
        cap_queue(tracker, int(sys.argv[sys.argv.index("--limit") + 1]))
    with applied(tracker, os.environ["WRAPPER_MA"] == "1"):
        sys.exit(main())
