# Third-party components and data

The code in this repository is licensed under [MIT](LICENSE) © 2026 PROVIDER
Consortium. This file lists everything that is not covered by it.

## Shipped in the repository

| File | Origin | Licence | Note |
|---|---|---|---|
| `vendor/d3/d3.min.js` | [d3](https://d3js.org) 7, Mike Bostock | ISC, see `vendor/d3/LICENSE` | unmodified |
| `provider-logo.png` | joint project PROVIDER | **not MIT**, mark of the consortium | use only with the consortium's consent; remove or replace when forking |
| `tools/hs_namen_de.json`, `tools/hs_namen_en.json` | own short names for HS 2007 six-digit codes | MIT (this repository) | wording is ours, the codes follow the Harmonized System (WCO) |

## Input data (not in the repository, not in the git history)

`data.js` is generated locally by `tools/export_data.py` and excluded via
`.gitignore`. Obtain the sources under the terms of their owners.

| Dataset | Source | Note |
|---|---|---|
| OECD Inter-Country Input-Output Tables, edition 2025, year 2022 | [OECD](https://www.oecd.org/en/data/datasets/inter-country-input-output-tables.html) | redistribution of derived matrices is not clearly covered by the OECD terms, hence no `data.js` here |
| CEPII BACI HS07, version 202601 | [CEPII](https://www.cepii.fr/CEPII/en/bdd_modele/bdd_modele_item.asp?id=37) | Etalab Licence Ouverte 2.0, attribution required |

Suggested attribution when showing results: "Own calculations based on OECD
ICIO (2025 edition) and CEPII BACI (HS07, V202601)."

## Python dependencies (not bundled)

pandas (BSD-3-Clause), numpy (BSD-3-Clause), pyarrow (Apache-2.0).
