"""Seasonal targets in whole watts."""

WEIGHTS = (100, 100, 50, 30, 15, 0, 0, 0, 15, 30, 80, 100)
MONTHS = tuple(
    "january february march april may june july august september october november december".split()
)


def plan(summer, winter):
    low, high = round(summer * 1000), round(winter * 1000)
    return tuple(
        low + ((high - low) * weight + 5000) // 10000 * 100 for weight in WEIGHTS
    )


def limit(target, ceiling, peak, margin):
    return min(ceiling, max(target, peak - margin))
