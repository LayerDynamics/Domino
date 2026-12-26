# Littelfuse mechanical assets

These are Q1 drawing reconstructions for checking nominal fit. They represent the assembled components. Manufacturer STEP and measured production samples have not been verified.

| Asset | Design positions and purchasing codes | Nominal size in mm | Solids |
|---|---|---|---|
| `Littelfuse-157-loaded.step` | Backplane F1 0157001.DRT, F2 0157003.DRT | 6.50 × 3.70 × 3.90 | 5 |
| `Littelfuse-0453.500MR.step` | CutLoop F601 0453.500MR | 6.10 × 2.69 × 2.69 | 3 |

Use the footprint center as XY origin, long direction X, solder surface at Z = 0 and components above the plane. Use zero offset, zero rotation, unit scale. Do not add duplicate fuses or clip clearance blocks to the installed assembly. The 1 A and 3 A versions share geometry. Retain their different ratings in the BOM.

## Drawing basis

* [Littelfuse 157 series, revision BA, 24 September 2021, page 3](https://www.littelfuse.com/assetdocs/157-fuse-and-holder-series-data-sheet?assetguid=0DA7CBEB-7930-4E88-8811-A4D412083C1D#page=3). The loaded assembly uses separate spring clips, 3.40 mm sidewalls, 2.50 mm inner foot spacing, 1.45 mm end caps and a ceramic body. External length tolerance is ±0.20 mm. Width and height tolerances are ±0.13 mm. The foot gap tolerance is ±0.20 mm.
* [Littelfuse 451/453 series, revision GD, 1 December 2025, page 4](https://www.littelfuse.com/assetdocs/fuse-451-and-453-datasheet?assetguid=533CD5CC-956C-4243-867F-6AB5A62F6BA1#page=4). F601 uses a ceramic center and two 1.45 mm end caps. Length tolerance is ±0.20 mm. Height and width tolerances are ±0.25 mm.
* [Littelfuse fuse catalog, PDF pages 54 and 85](https://media.cityelectricsupply.com/cesonline/ces_catalogs/littelfuse_fuse_catalog.pdf#page=85). Orthographic views supplied the clip fold, offset retaining tongues, side opening and cap profile. Undimensioned details follow the drawing proportions. The nominal models use 0.20 mm clip stock, a 0.30 mm inside foot bend radius, a 1.10 mm loaded cap seating height, a 2.40 mm ceramic section, 0.16 mm edge radii and 0.11 mm end rounding. Do not infer retention force, service clearance, internal fusible link construction or solder joint thickness from these details.

## Verification

On 25 December 2026 the FreeCAD STEP importer reopened each file and validated the external dimensions, independent solids, zero mutual solid intersection volume and seating at both KiCad pad centers. Backplane uses X = ±2.43 mm and CutLoop X = ±2.455 mm, at Y = 0. Verify the fitted installation again after PCB changes. Use physical or supplier tolerance data before releasing a mechanical interface.

| Asset | SHA-256 |
|---|---|
| 157 loaded | `edf80b366c79fb5e4da032df96dbdb81c07581f736ce8f0c5e033f822dd9e8f1` |
| 453 | `a282f0901ae95dd098215ad061576e19a7b88675b1979729e5a122d8478bdc71` |
