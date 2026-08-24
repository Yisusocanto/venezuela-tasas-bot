from datetime import time
from zoneinfo import ZoneInfo


def get_time() -> time:
    ve_timezone = ZoneInfo("America/Caracas")
    return time(hour=8, minute=0, tzinfo=ve_timezone)
