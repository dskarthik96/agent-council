#!/usr/bin/env python3
"""Source-checkout entry point."""
import os
from pathlib import Path

from agent_council.cli import main

if __name__ == "__main__":
    os.environ.setdefault("AGENT_COUNCIL_CONFIG", str(Path(__file__).with_name("config.yaml")))
    raise SystemExit(main())
