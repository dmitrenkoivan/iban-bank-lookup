# IBAN Bank Lookup (Live Open Data)

A lightweight, zero-dependency Python tool that validates an **IBAN (ISO 13616)** locally and queries live open data sources—**OpenIBAN** (`openiban.com`) and the **National Bank of Ukraine** (`bank.gov.ua` for `UA`)—**without storing any bank database locally**.

## Where This Works Best (Country Coverage)

- **Strong / Full Bank & BIC Support (Core SEPA & Western/Central Europe via OpenIBAN):**
  - **Germany (`DE`)**, **Austria (`AT`)**, **Belgium (`BE`)**, **Netherlands (`NL`)**, **France (`FR`)**, **Spain (`ES`)**, **Italy (`IT`)**, **Luxembourg (`LU`)**, and other core SEPA countries typically return `bankCode`, `name`, `zip`, `city`, and `bic`.
- **Full Official Bank Directory Support for Ukraine (`UA` via `bank.gov.ua`):**
  - Extracts the 6-digit MFO (`iban[4:10]`) from a 29-character `UA` IBAN and queries the official NBU Banks & Branches API (`get_data_branch?json`) for bank name (`SHORTNAME` / `NAME_E`), **EDRPOU**, **MFO**, city, address, and operational status (`N_STAN`). *(NBU directory does not include SWIFT BIC.)*
- **Structural Validation Only / Partial Bank Data (Other Non-SEPA Countries):**
  - Other non-SEPA countries still pass **ISO 13616 format & Mod 97-10** validation, but `openiban.com` may return empty `bankData` / `null` `bic` if domestic routing tables are not mapped.

## How It Works

1. **Offline ISO 13616 Check:** Normalizes whitespace/case and verifies Mod 97-10 locally. Invalid IBANs fail immediately with no network call.
2. **Live Open Data Query:**
   - For `UA` IBANs: `GET https://bank.gov.ua/NBU_BankInfo/get_data_branch?json` matched by 6-digit MFO.
   - For all other countries: `GET https://openiban.com/validate/{IBAN}?getBIC=true`.

## Quickstart

```bash
# Look up bank details for DE (OpenIBAN) and UA (NBU bank.gov.ua) IBANs
PYTHONPATH=src python3 -m iban_bank_lookup DE89370400440532013000 "UA21 322313 0000026007233566001"

# JSON output
PYTHONPATH=src python3 -m iban_bank_lookup DE89370400440532013000 --json
```

### Use as a Python library

```python
from iban_bank_lookup import is_valid_iban, lookup_bank_from_iban

assert is_valid_iban("DE89370400440532013000") is True

res = lookup_bank_from_iban("DE89370400440532013000")
print(res["bank"]["name"], res["bank"]["bic"])
```

### Run Tests

```bash
python3 -m unittest discover -s tests -v
```

## License & Legal Notice

- **Code License:** Released under the [Apache-2.0 License](./LICENSE) (see [NOTICE](./NOTICE) for required attribution to Ivan Dmytrenko and this repository).
- **External Data Sources:** Bank metadata is queried live from [`openiban.com`](https://openiban.com/) and the [National Bank of Ukraine Open Data API](https://bank.gov.ua/en/about/open-data) (`bank.gov.ua`) on demand. No external bank directory is stored, cached, or redistributed in this repository.
- **Disclaimer:** Provided for engineering and operational reference only; verify critical payment routing against your payment processor or official SWIFT/SEPA directory.

## Related Projects

- [ua-bank-lookup](https://github.com/dmitrenkoivan/ua-bank-lookup) — Dedicated Ukrainian bank lookup via NBU (`bank.gov.ua`) by IBAN, MFO, EDRPOU, or name
- [nbu-fx-rates](https://github.com/dmitrenkoivan/nbu-fx-rates) — Live NBU (`bank.gov.ua`) official exchange rates importer (EN/UA)
- [iban-validator](https://github.com/dmitrenkoivan/iban-validator) — Offline Python library & CLI for ISO 13616 IBAN validation across 91 countries
- [isin-enricher](https://github.com/dmitrenkoivan/isin-enricher) — Live ISIN enrichment via OpenFIGI & GLEIF APIs (no local database)
- [isin-validator](https://github.com/dmitrenkoivan/isin-validator) — Offline Python library & CLI for ISO 6166 ISIN validation
