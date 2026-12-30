"""Allow running as `python -m rates_vol`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
