# Copyright (c) 2026 Ivan Dmytrenko (https://github.com/dmitrenkoivan/iban-bank-lookup)
# SPDX-License-Identifier: Apache-2.0
"""Unit tests for IBAN validation and mocked OpenIBAN lookup."""

from __future__ import annotations

import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from urllib.error import URLError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from iban_bank_lookup import is_valid_iban, lookup_bank_from_iban
from iban_bank_lookup.cli import main


class TestIbanBankLookup(unittest.TestCase):
    def test_invalid_iban_skips_network_call(self) -> None:
        with patch("iban_bank_lookup.lookup._http_json") as mock_http:
            res = lookup_bank_from_iban("DE89370400440532013001")
        self.assertFalse(res["is_valid"])
        mock_http.assert_not_called()

    def test_returns_bank_details_from_openiban(self) -> None:
        mock_resp = {
            "valid": True,
            "messages": [],
            "iban": "DE89370400440532013000",
            "bankData": {
                "bankCode": "37040044",
                "name": "Commerzbank",
                "zip": "50447",
                "city": "Köln",
                "bic": "COBADEFFXXX",
            },
        }
        with patch("iban_bank_lookup.lookup._http_json", return_value=mock_resp):
            res = lookup_bank_from_iban("de89 3704 0044 0532 0130 00")

        self.assertTrue(res["is_valid"])
        self.assertEqual(res["iban"], "DE89370400440532013000")
        self.assertEqual(res["bank"]["name"], "Commerzbank")
        self.assertEqual(res["bank"]["bic"], "COBADEFFXXX")
        self.assertIsNone(res["error"])

    def test_ua_iban_queries_nbu_bank_directory(self) -> None:
        mock_nbu = [
            {
                "GLMFO": 322313,
                "MFO": "322313",
                "SHORTNAME": "АТ \"УКРЕКСІМБАНК\"",
                "NAME_E": "JSC Ukreximbank",
                "KOD_EDRPOU": "00032112",
                "NP": "Київ",
                "ADRESS": "вул. Антоновича, 127",
                "N_STAN": "Нормальний",
                "D_OPEN": "23.01.1992",
            }
        ]
        with patch("iban_bank_lookup.lookup._http_json", return_value=mock_nbu) as mock_http:
            res = lookup_bank_from_iban("UA21 322313 0000026007233566001")
        self.assertTrue(res["is_valid"])
        self.assertEqual(res["bank"]["source"], "bank.gov.ua")
        self.assertEqual(res["bank"]["bankCode"], "322313")
        self.assertEqual(res["bank"]["edrpou"], "00032112")
        self.assertEqual(res["bank"]["name_en"], "JSC Ukreximbank")
        self.assertIn("bank.gov.ua", mock_http.call_args[0][0])

    def test_handles_network_error_gracefully(self) -> None:
        with patch("iban_bank_lookup.lookup._http_json", side_effect=URLError("offline")):
            res = lookup_bank_from_iban("NL91ABNA0417164300")
        self.assertTrue(res["is_valid"])
        self.assertIn("offline", res["error"])

    def test_cli_json_output(self) -> None:
        mock_resp = {"valid": True, "messages": [], "bankData": {"name": "ABN AMRO", "bic": "ABNANL2A"}}
        stdout = io.StringIO()
        with patch("iban_bank_lookup.lookup._http_json", return_value=mock_resp), patch(
            "sys.stdout", stdout
        ):
            code = main(["NL91ABNA0417164300", "--json"])
        self.assertEqual(code, 0)
        parsed = json.loads(stdout.getvalue())
        self.assertEqual(parsed[0]["bank"]["bic"], "ABNANL2A")
        self.assertTrue(is_valid_iban("NL91ABNA0417164300"))


if __name__ == "__main__":
    unittest.main()
