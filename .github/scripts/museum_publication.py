"""Choose whether a scheduled poll has a new, current private build to publish."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys
from zoneinfo import ZoneInfo


def needs_publication(run, attempt, created, receipt, now, final_poll):
    local_now = now.astimezone(ZoneInfo("Africa/Cairo"))
    tick = local_now.replace(hour=8, minute=0, second=0, microsecond=0)
    if local_now < tick:
        tick -= timedelta(days=1)
    if created < tick:
        if final_poll:
            raise ValueError("No successful Museum Narratives build since the daily 08:00 Cairo tick")
        print("Waiting for the daily Museum Narratives build. The second poll will retry.", file=sys.stderr)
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
        os.environ["POLL"] == "37 12 * * *",
    )
    print("publish=" + str(publish).lower())
