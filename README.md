# Supply Chain Dice

An interactive simulation of cascade effects in global supply chains, based on
macroeconomic data. A roll of the dice picks a traded good and its main supplier
country. The simulation then shows what happens when half of those exports are
lost and how the disruption spreads through a graph of 81 economies and 50
industries.

Built in the BMFTR joint research project [PROVIDER](https://projekt-provider.de/)
on top of the GLM (Globale Lieferketten-Matrix), a product-level input-output
matrix derived from OECD ICIO and CEPII BACI.

**Status: model calculation, not validated.** All figures are upper bounds of a
simple propagation model. They are not forecasts and must not be cited.

## What it does

- 379 scenarios, one per HS6 good with world trade of at least 2 bn USD and a
  main supplier holding at least 25 % of it.
- Each scenario removes half of the exports of that good from its main supplier.
- The graph shows all countries and industries at once, zoomable, without
  automatic camera moves. A world map (Mercator) with light blue oceans lies behind it.
  Where economies are close together (Europe), the discs are pushed apart; a
  thin line then connects a disc with its actual location.
- Exploration aids: an estimate of the hardest-hit country before the result
  is shown, levels by cascade depth, a record of the cases already seen and a
  set of tasks. Progress is stored in the browser only (`localStorage`, key
  `glm-wuerfel-v1`). No tracking, no cookies, no external requests.
- After an estimate the result is revealed tier by tier: bars for the four
  answer countries grow with the cumulative loss after tier 1, 2 and 3
  (`cs` in `data.js`) before the verdict appears; it can be skipped. Each
  result adds one data-derived observation ("Notable: ..."). A run of correct
  estimates is shown next to the dice.
- Interface in English and German (`?lang=de`, `?lang=en`). A single case can
  be linked with `#hs=<HS6 code>`, for example `#hs=120100`.

## Run

The page is static: `index.html`, `data.js`, `world.js`, `vendor/d3/` and the logo.

```bash
python3 -m http.server 8890
# open http://localhost:8890
```

`data.js` is included, so the page runs as it is.

## Data

`data.js` holds precomputed scenario results: own calculations based on the
OECD Inter-Country Input-Output Tables (edition 2025, year 2022) and CEPII BACI
HS07 (version 202601, Etalab Licence Ouverte 2.0). It contains no raw tables,
only aggregated results per scenario, the output per node and the strongest
links used for drawing. The file is not covered by the MIT licence of the code,
see [THIRD-PARTY-LICENSES.md](THIRD-PARTY-LICENSES.md).

To rebuild it you need a GLM working directory containing

- `data/processed/A_matrix.npy`, `x_vector.npy`, `sector_labels.txt`
- `data/processed/product_shares_2022.parquet`
- `data/raw/BACI_HS07_V202601/product_codes_HS07_V202601.csv`

```bash
python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt
GLM_ROOT=/path/to/glm .venv/bin/python tools/export_data.py
```

The GLM pipeline itself is not public yet. Project partners can obtain the
inputs from the consortium.

## Method

1. **Scenario.** For HS6 good *k* with main supplier country *i*, half of the
   exports are lost (`SEVERITY = 0.5`).
2. **Tier 1.** The loss is distributed over the buyers using product trade
   shares: flow of *k* from (*i*, sector *s*) to (*j*, sector *t*)
   = `A[is, jt] * x[jt] * product_share(i, j, k)`. The split is product-specific
   across buyer countries; across buying industries it follows the sector
   average. Tier 1 is capped at the export loss.
3. **Further tiers.** Supply-side propagation with the Ghosh model
   (`B = A * x[None, :] / x[:, None]`, `G = inv(I - B)`).
4. **Rarity.** Cascade depth `1 - direct / total`, levels at the 50 %, 80 % and
   95 % quantiles of all scenarios.

Limits: no rerouting, no inventories, no alternative suppliers, no prices. The
matrix stays at sector resolution (4,050 nodes); goods only shape the scenario
definition. Results for small economies and re-export hubs can look odd.

## Files

```
index.html             the whole app (Canvas 2D, d3-zoom, d3-force), no build step
world.js               country outlines for the background map (Natural Earth)
vendor/d3/             d3 7 (ISC), bundled locally
tools/export_data.py   builds data.js from the GLM
tools/glm_names.py     country and sector labels, groups and colours
tools/hs_namen_*.json  short product names, German and English (machine-drafted, reviewed once)
```

## Licence

Code: [MIT](LICENSE) © 2026 PROVIDER Consortium. Third-party components and
data sources: [THIRD-PARTY-LICENSES.md](THIRD-PARTY-LICENSES.md).

Funded by the German Federal Ministry of Research, Technology and Space (BMFTR).
