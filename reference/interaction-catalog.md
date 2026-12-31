# Click to filter, conditional display, grid totals, column widths, "no data" text

Read from what the editor of Library 11.6.1200 sends (December 2026), for a chart and for a Grid (Modern).

## A visualization as a filter

Menu: **Select Target Visualizations**. A click on the source then filters its targets, or only highlights in them.

```json
{"id": "bars", "type": "chart", "...": "...", "filter_targets": ["trend", "total"], "highlight_targets": ["regions"]}
```

`"filter_targets": "page"` takes every other item on the page that can be a target: `kpi_card`, `iconic_kpi`, `chart`,
`line`, `grid` and `bubble`, except those in `highlight_targets`.

The editor sends one action:

```js
{ act: 'setVisAsFilter', sourceKey: 'K52', targetKeys: ['W102', 'W100'], controlKey: 'W103', CGBKeys: [['W104', true]],
  showAll: true, fos: true, fosKeys: ['W100'] }
```

| Field | Meaning |
|---|---|
| `targetKeys` | every target |
| `fosKeys` | the targets that are filtered; the others are highlighted |
| `CGBKeys` | one new key per **filtered** target, not per attribute of the source |
| `controlKey` | a new key. Left out, with `fos: false`, when every target is only highlighted |
| `showAll` | "Allow users to clear all selections" |

**A Grid (Modern) has two keys.** As a source it is the inner grid, as a target it is the stitched container.

**Highlight needs the clicked attribute in the target.** Clicking a vehicle dimmed every bar of a chart by region, because that
chart has no vehicle in it. Use `filter_targets` there.

A second click on the same element clears the selection.

## Grid totals

`"totals": "bottom"` (or `"top"`) adds a grand total row; `"subtotals": true` adds one per row attribute too.
Actions: `showTotals` with `subtotalType: [-10]` per attribute, then `moveSubTotal` with `subTotalsPos` `[3,0]` (bottom) or
`[2,0,0]` (top). `moveSubTotal` carries the grid's sort.

**The total follows the metric's own aggregation.** A column with an average per row, stored as a plain number, is added up
and gives a wrong total. Use a metric whose formula computes the average.

## Column widths

`"column_widths": {"<row attribute or metric>": <percent>}`. A Grid (Modern) keeps widths as a percent of the grid in the
container's property 13 (`colInfo`), with metric columns nested under the inner grid. `setGridPropsRMs` maps the made-up ids to
objects. A classic grid uses `changeXtabColumnWidth` in pixels instead, which this repo does not build.

## Rows without a value

`"not_null": ["<metric or attribute>"]` leaves out rows where one of them is empty (Edit Filter > Is Not Null).

- Metrics share one expression with `limit`, so the builder writes both together.
- Attributes go in the visualization's filter (`saveViewFilter`) and can be combined with `keep_only`. Is Not Null keeps empty
  text, so for a text form the builder sends `<> ""` instead, which leaves out both.

## "No data" text

`"no_data_message"` at the top of the spec: `editField` on `noDataReturnText 1` of the root node `K3`. It holds for the whole
dashboard, not for one visualization.

## Conditional Display

`"show_when"` or `"hide_when"`: `{"metric", "op", "value"}` on a `text`, `rich_text`, `image` or `shape`, for example a warning
that appears when a total passes a limit. It follows the filter panel. The editor itself shows every item while editing.

Library only knows "hide when". `show_when` is sent as the opposite condition plus "is null", so the item is also hidden when
the metric has no value. With `hide_when` it stays visible then.

```js
{ act: 'addThreshold', groupNodeKey: <node key>, nodeKey: <field key>, thresholdIdx: 1, threshold: { n: 'threshold 0', scope: 1,
  rtp: -1, rtxt: '', expr: '<exp>…<m t="4" n="…" did="…" dsid="<dataset>" dst="3"></m>…</exp>', fmt: { FormattingAppearance: { Visible: 0 } } } }
```

- Without `dsid` and `dst`, or with the two node keys swapped, the edit succeeds and the condition does nothing.
- **Visualizations cannot use it.** On a chart, New Condition offers only Mobile ID: no metrics, no attributes, and no dashboard
  parameters (tried with a value parameter and an element list parameter). The spec check refuses it there.
- The editor also offers attribute conditions on these items. They are not built.
