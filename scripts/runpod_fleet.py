#!/usr/bin/env python3
"""Thin wrapper delegating to centralized `photon_platform.studio.fleet`."""

from __future__ import annotations

from photon_platform.studio.fleet import main

if __name__ == "__main__":
    raise SystemExit(main())
