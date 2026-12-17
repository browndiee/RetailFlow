"""Weekly seasonal naive, available before the forecast date."""


def seasonal_naive(rows):
    return [row[0] for row in rows]  # lag7 in the original units
