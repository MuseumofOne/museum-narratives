"""Choose whether a scheduled poll has a new, current private build to publish."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys

FINAL_HOUR, FINAL_MINUTE = 17, 37


def needs_publication(run, attempt, created, receipt, now, final_poll):
    tick = now.replace(hour=13, minute=0, second=0, microsecond=0)
    if now < tick:
        tick -= timedelta(days=1)
    if created < tick:
        # A delayed final poll can arrive after the next cycle has started.
        deadline = tick.replace(hour=FINAL_HOUR, minute=FINAL_MINUTE)
        due_tick = tick if now >= deadline else tick - timedelta(days=1)
        if final_poll and created < due_tick:
            raise ValueError(
                f"No successful Museum Narratives build since the daily 13:00 UTC tick on {due_tick.date()}"
            )
        prefix = "::warning::" if final_poll else ""
        print(f"{prefix}No eligible build since {tick.isoformat()}. Skipping publication.", file=sys.stderr)
        return False
    if receipt is None:
        return True
    # A retry of an older private run must never replace a newer public release.
    deployed = (int(receipt["run_id"]), int(receipt["attempt"]))
    return (int(run), int(attempt)) > deployed


if __name__ == "__main__":
    publish = needs_publication(
        os.environ["CONTROL_RUN"], os.environ["CONTROL_ATTEMPT"],
        datetime.fromisoformat(os.environ["CONTROL_CREATED"].replace("Z", "+00:00")),
        json.loads(Path(sys.argv[1]).read_text()), datetime.now(timezone.utc),
        os.environ["POLL"] == f"{FINAL_MINUTE} {FINAL_HOUR} * * *",
    )
    print("publish=" + str(publish).lower())
