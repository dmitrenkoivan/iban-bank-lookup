# Copyright (c) 2026 Ivan Dmytrenko (https://github.com/dmitrenkoivan/iban-bank-lookup)
# SPDX-License-Identifier: Apache-2.0
"""CLI for live IBAN bank lookup via OpenIBAN."""

from __future__ import annotations

import argparse
import json
from typing import Sequence

from .lookup import lookup_bank_from_iban


def _print_human(item: dict) -> None:
    print(f"=== {item['iban']} ({'VALID' if item['is_valid'] else 'INVALID'}) ===")
    if not item["is_valid"]:
        print(f"  Error: {item.get('error')}")
        return

    if item.get("error"):
        print(f"  Lookup error: {item['error']}")
        return

    bank = item.get("bank") or {}
    if any(bank.get(k) for k in ("name", "name_en", "bic", "bankCode", "city")):
        print(f"  Source    : {bank.get('source') or '-'}")
        print(f"  Bank Name : {bank.get('name') or '-'}")
        if bank.get("name_en"):
            print(f"  English   : {bank['name_en']}")
        if bank.get("bic"):
            print(f"  SWIFT/BIC : {bank['bic']}")
        print(f"  Bank Code : {bank.get('bankCode') or '-'}")
        if bank.get("edrpou"):
            print(f"  EDRPOU    : {bank['edrpou']}")
        if bank.get("status"):
            print(f"  Status    : {bank['status']}")
        loc = bank.get("address") or f"{bank.get('zip') or ''} {bank.get('city') or ''}".strip()
        if loc:
            print(f"  Location  : {loc}")
    else:
        print(
            f"  No bank directory record returned for {item['country_code']} "
            "(IBAN checksum is valid)."
        )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="iban-bank-lookup",
        description="Validate IBANs and fetch live bank/BIC details via OpenIBAN.",
    )
    parser.add_argument("ibans", nargs="+", help="One or more IBANs")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output JSON")
    parser.add_argument("--timeout", type=float, default=10.0, help="HTTP timeout in seconds")
    args = parser.parse_args(argv)

    results = [lookup_bank_from_iban(code, timeout=args.timeout) for code in args.ibans]
    if args.as_json:
        print(json.dumps(results, indent=2))
    else:
        for item in results:
            _print_human(item)

    return 0 if all(r["is_valid"] for r in results) else 1
