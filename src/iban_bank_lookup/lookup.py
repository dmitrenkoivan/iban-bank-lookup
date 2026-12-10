# Copyright (c) 2026 Ivan Dmytrenko (https://github.com/dmitrenkoivan/iban-bank-lookup)
# SPDX-License-Identifier: Apache-2.0
"""Validate IBANs (ISO 13616) locally and look up bank info live via OpenIBAN & NBU."""

from __future__ import annotations

import json
import re
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

OPENIBAN_URL = "https://openiban.com/validate/{iban}?getBIC=true"
NBU_BANKS_URL = "https://bank.gov.ua/NBU_BankInfo/get_data_branch?json"
_IBAN_RE = re.compile(r"^[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}$")


def normalize_iban(raw: str) -> str:
    """Remove whitespace and uppercase the candidate IBAN."""
    return "".join(raw.split()).upper()


def is_valid_iban(raw: str) -> bool:
    """Return True if raw passes ISO 13616 format and Mod 97-10 checksum."""
    iban = normalize_iban(raw)
    if not _IBAN_RE.match(iban):
        return False
    rearranged = f"{iban[4:]}{iban[:4]}"
    numeric = "".join(str(ord(ch) - 55) if ch.isalpha() else ch for ch in rearranged)
    return int(numeric) % 97 == 1


def _http_json(url: str, timeout: float = 10.0) -> Any:
    req = Request(
        url,
        headers={"Accept": "application/json", "User-Agent": "iban-bank-lookup/0.1"},
        method="GET",
    )
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_openiban(iban: str, timeout: float = 10.0) -> dict[str, Any]:
    """Query OpenIBAN live for bankCode, name, zip, city, and BIC."""
    raw = _http_json(OPENIBAN_URL.format(iban=iban), timeout=timeout)
    if not isinstance(raw, dict):
        raise ValueError("Unexpected OpenIBAN response format")
    bank_data = raw.get("bankData") or {}
    return {
        "source": "openiban.com",
        "valid_remote": bool(raw.get("valid")),
        "bankCode": bank_data.get("bankCode"),
        "name": bank_data.get("name"),
        "zip": bank_data.get("zip"),
        "city": bank_data.get("city"),
        "bic": bank_data.get("bic"),
        "messages": raw.get("messages") or [],
    }


def fetch_nbu_bank(iban: str, timeout: float = 10.0) -> dict[str, Any] | None:
    """Query NBU (bank.gov.ua) live directory using the 6-digit MFO in a UA IBAN."""
    if not iban.startswith("UA") or len(iban) != 29:
        raise ValueError("NBU lookup requires a valid 29-character UA IBAN")

    mfo = iban[4:10]
    records = _http_json(NBU_BANKS_URL, timeout=timeout)
    if not isinstance(records, list):
        raise ValueError("Unexpected NBU BankInfo response format")

    matches = [
        r for r in records
        if str(r.get("MFO", "")).zfill(6) == mfo or str(r.get("GLMFO", "")).zfill(6) == mfo
    ]
    if not matches:
        return None

    # Prefer the exact MFO match (and head-office record where MFO == GLMFO if present).
    exact = [r for r in matches if str(r.get("MFO", "")).zfill(6) == mfo]
    rec = exact[0] if exact else matches[0]
    return {
        "source": "bank.gov.ua",
        "bankCode": mfo,
        "glmfo": str(rec.get("GLMFO", "")).zfill(6) if rec.get("GLMFO") is not None else None,
        "name": rec.get("SHORTNAME") or rec.get("N_GOL"),
        "name_en": rec.get("NAME_E"),
        "edrpou": rec.get("KOD_EDRPOU"),
        "city": rec.get("NP"),
        "address": rec.get("ADRESS"),
        "status": rec.get("N_STAN"),
        "open_date": rec.get("D_OPEN"),
        "bic": None,
    }


def lookup_bank_from_iban(raw: str, timeout: float = 10.0) -> dict[str, Any]:
    """Validate an IBAN locally and fetch bank metadata live (NBU for UA, OpenIBAN otherwise)."""
    iban = normalize_iban(raw)
    if not is_valid_iban(iban):
        return {
            "iban": iban,
            "is_valid": False,
            "error": "Invalid ISO 13616 IBAN format or Mod 97-10 check digits",
        }

    result: dict[str, Any] = {
        "iban": iban,
        "is_valid": True,
        "country_code": iban[:2],
        "bank": None,
        "error": None,
    }
    try:
        if iban.startswith("UA"):
            result["bank"] = fetch_nbu_bank(iban, timeout=timeout)
        else:
            result["bank"] = fetch_openiban(iban, timeout=timeout)
    except (HTTPError, URLError, TimeoutError, ValueError) as exc:
        result["error"] = str(exc)

    return result
