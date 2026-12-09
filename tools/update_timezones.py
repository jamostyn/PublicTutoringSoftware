"""Copy the time zone rules the app offers into assets/timezones.

Run on a Mac (or Linux), which keeps them up to date:

    python3 tools/update_timezones.py

Needed only when a zone is added to ZONES in student_organizer/times.py, or a country
changes its clocks. The rules are the public-domain IANA time zone database.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from student_organizer.times import ZONES  # noqa: E402

SYSTEM = Path("/usr/share/zoneinfo")
TARGET = ROOT / "assets" / "timezones"


def main() -> None:
    missing = [key for key in ZONES.values() if not (SYSTEM / key).is_file()]
    if missing:
        sys.exit(f"Not found in {SYSTEM}: {', '.join(missing)}. Nothing was changed.")
    shutil.rmtree(TARGET, ignore_errors=True)
    for key in ZONES.values():
        (TARGET / key).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SYSTEM / key, TARGET / key)
    print(f"Copied {len(ZONES)} time zones to {TARGET}")


if __name__ == "__main__":
    main()
