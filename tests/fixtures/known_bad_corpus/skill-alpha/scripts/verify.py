#!/usr/bin/env python3
"""Synthetic helper script with drifted numeric threshold."""

TARGET_DBTP = -2.5


def check_peak(level_dbtp: float) -> bool:
    """Return True when measured level stays at or below -2.5 dBTP."""
    return level_dbtp <= TARGET_DBTP
