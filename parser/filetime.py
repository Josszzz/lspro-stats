from datetime import datetime, timedelta


def ft_to_dt(value, offset=0):
    UNIX_EPOCH = 116444736000000000
    unix_timestamp = (value - UNIX_EPOCH + offset) / 10 ** 4
    return datetime(1970, 1, 1) + timedelta(milliseconds=unix_timestamp)


def dt_to_ft(value: datetime):
    UNIX_EPOCH = 116444736000000000
    timedelta = value - datetime(1970, 1, 1)
    return round(timedelta.total_seconds() * 10**7) + UNIX_EPOCH


def ft_to_dt_delta(value):
    return timedelta(seconds=value / 10**7)
