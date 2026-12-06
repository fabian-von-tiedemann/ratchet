"""A module for the tests of checks/mutate.py: one guard, and a flag that skips its tests."""

ENABLED = True


def clamp(value):
    """value, or 0 when it is below 0."""
    if value < 0:
        return 0
    return value
