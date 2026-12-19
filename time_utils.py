from datetime import datetime, timezone
from zoneinfo import ZoneInfo

DAYS = [
    "понедельник",
    "вторник",
    "среда",
    "четверг",
    "пятница",
    "суббота",
    "воскресенье",
]

MSK_OFFSET_TO_TZ = {
    -1: "Europe/Kaliningrad",
    0: "Europe/Moscow",
    1: "Europe/Samara",
    2: "Asia/Yekaterinburg",
    3: "Asia/Omsk",
    4: "Asia/Krasnoyarsk",
    5: "Asia/Irkutsk",
    6: "Asia/Yakutsk",
    7: "Asia/Vladivostok",
    8: "Asia/Magadan",
    9: "Asia/Kamchatka",
}


def offset_to_timezone(offset_str: str) -> str | None:
    try:
        offset = int(offset_str.strip().replace("+", ""))
        return MSK_OFFSET_TO_TZ.get(offset)
    except ValueError:
        return None

def get_user_weekday(user_tz: str = "Europe/Moscow") -> str:
    now = datetime.now(ZoneInfo(user_tz))
    return DAYS[now.weekday()]

def ts_to_str(ts: int, user_tz: str = "Europe/Moscow") -> str:
    utc_dt = datetime.fromtimestamp(ts, tz=timezone.utc)
    local_dt = utc_dt.astimezone(ZoneInfo(user_tz))
    return local_dt.strftime("%d-%m-%y %H-%M")

def str_to_ts(dt_str: str, user_tz: str = "Europe/Moscow") -> int:
    clean_str = dt_str.strip().replace(".", "-").replace("/", "-").replace(":", "-")
    tz = ZoneInfo(user_tz)
    local_dt = datetime.strptime(clean_str.strip(), "%d-%m-%y %H-%M").replace(tzinfo=tz)
    return int(local_dt.timestamp())

def get_day_bounds(
    year: int, month: int, day: int, user_tz: str = "Europe/Moscow"):
    tz = ZoneInfo(user_tz)
    start_dt = datetime(year, month, day, 0, 0, 0, tzinfo=tz)
    end_dt = datetime(year, month, day, 23, 59, 59, tzinfo=tz)
    return int(start_dt.timestamp()), int(end_dt.timestamp())

