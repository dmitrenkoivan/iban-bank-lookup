"""Entry point for `python -m iban_bank_lookup`."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
