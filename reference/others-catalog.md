# Top N and "Others"

Checked on Library 11.6.1200 (December 2026) with synthetic data. There is no single setting for "top 10 plus everything
else". There are two ways, and they answer different questions.

| | Members follow filters and new data | "Others" is a bar in the same chart |
|---|---|---|
| **Group** (`groups`) | No, fixed when the dashboard is built | Yes |
| **Rank limit plus a card** | Yes | No, its total is shown next to the chart |

Use the second one on dashboards that people filter. With a fixed group, a region filter leaves only the fixed members of that
region, not the region's own top N.

## Group

```json
"groups": [{"name": "Vehicle (top 5)", "attribute": "Vehicle", "keep": {"top": 5, "by": "Ton-Km"}, "others": "Others"}]
```

`keep` is `{"top", "by", "ascending"}`, read from the cube during the build, or a list of elements. The group is then an
attribute like any other: `"yAxis": "Vehicle (top 5)"`. The values stay live, only the members are fixed. Build again to
renew them.

It is a derived attribute (`addDAToDataset`):

```
If(([Vehicle]@ID In ("L-023", "L-007")), [Vehicle]@ID, "Others")
```

- A derived attribute formula with a metric or `Rank` in it is rejected, so the members cannot follow a ranking.
- Only text forms work. A date compared with a text matched nothing, without an error, so the spec check refuses attributes
  without a text form.
- The editor's own **Group** (right-click selected elements, `addQuickDE`) is a fixed list as well, and it lists the "others"
  one by one, so new elements stay outside it.

## Rank limit plus a card

```json
"derived_metrics": [
  {"name": "Vehicle total", "formula": "Sum([Ton-Km]) {~+, [Vehicle]}"},
  {"name": "Place", "formula": "Rank<ASC=False>([Vehicle total])"},
  {"name": "Outside top 5", "formula": "Sum(If(([Place] > 5), [Vehicle total], 0)) {~+, [Vehicle]}"},
  {"name": "Other vehicles", "formula": "Sum([Outside top 5]) {~+}"}
]
```

The chart takes `"limit": {"metric": "Place", "op": "<=", "value": 5}`, and a `kpi_card` or a text shows `Other vehicles`.
Both matched the source data without a filter and with one. The parameter goes right after the name: `Rank<ASC=False>(…)`.
