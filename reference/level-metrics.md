# Level formulas in derived metrics

`derived_metrics` sends each formula to the server as text, so level metrics work. The formulas below were compared on
2026-12-31 (Library 11.6.1200, an in-memory cube) with values computed outside Strategy, without a filter and with filter-panel
filters on one and on two attributes. `[M]` is a metric, `[A]` and `[B]` are attributes.

`ALL` stands for `{![A]%, ![B]%}` with **every attribute of the dataset** listed. No shorter form was found: `{!}` is rejected,
and `{}` still follows the filters.

| Need | Formula |
|---|---|
| Total that ignores filters | `Sum([M]) ALL`; also works with `Max` and `Count<Distinct=True>([A])` |
| Share of the unfiltered total | `Sum([M]) / (Sum([M]) ALL)` |
| Total for one element, whatever is selected | `Sum(If([B]@ID = "East", [M], 0)) ALL` |
| Average of per-A sums | `Avg(Sum([M]) {~+, [A]}) {~+}` |
| Largest per-A sum | helper `T = Sum([M]) {~+, [A]}`, then `Max([T]) {~+}` |
| Number of A whose sum passes n | `Sum(If(([T] > n), 1, 0)) {~+}`, with the helper `T` |
| Name of the A with the largest sum | `Max(If(([T] = [Largest T]), [A]@ID, "")) {~+}` |
| Average per A that ignores filters | `(Sum([M]) ALL) / (Count<Distinct=True>([A]) ALL)` |

Put the helper first in `derived_metrics`.

## Accepted, but wrong

- `Avg(Sum([M]) {[A]%, ![B]%}) ALL` looks like the last row of the table, but it still follows a filter on `[A]`.
- `Count<Distinct=True>(If(condition, [A]@ID, 0))` counts one too many: the `0` is counted as an element.
  Use `Sum(Max(If(condition, 1, 0)) {~+, [A]}) {~+}`.

Compare a new formula with a known value, with and without a filter.

## Rejected formulas

- A level metric inside `If` (`Sum(If((Sum([M]) {~+, [A]} > n), 1, 0))`) is rejected. Use a helper metric.
- **A rejected formula breaks the draft.** Every later formula fails too, even a correct one, so look at the first failure.

Not checked: filters made by clicking a visualization, live (direct) datasets, and speed on large cubes.
