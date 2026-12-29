#!/usr/bin/env python3
"""The repositories and the number of items of today's daily steward run.

  steward_daily.py >> "$GITHUB_OUTPUT"

Prints repositories= and items= from harness/policy.yaml, steward.schedule, for the weekday in
the time zone of the schedule. It reads one file and calls nothing.
"""
import datetime as dt
import sys
import zoneinfo

import harness_lib as hl

DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def today(policy, now):
    """(repositories, items) of the day."""
    schedule = policy["steward"]["schedule"]
    day = DAYS[now.astimezone(zoneinfo.ZoneInfo(schedule["timezone"])).weekday()]
    return schedule["weekday_repositories"][day], schedule["items"]


def main():
    repositories, items = today(hl.load_policy(hl.ROOT), dt.datetime.now(dt.timezone.utc))
    print(f"repositories={','.join(repositories)}")
    print(f"items={items}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
