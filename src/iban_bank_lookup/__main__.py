# Copyright (c) 2026 Ivan Dmytrenko (https://github.com/dmitrenkoivan/iban-bank-lookup)
# SPDX-License-Identifier: Apache-2.0
"""Entry point for `python -m iban_bank_lookup`."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
