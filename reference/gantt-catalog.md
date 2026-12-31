# Gantt chart

One row per element of an attribute, and any number of bars per row. Good for vehicle or machine activity over a few days.
It is a custom visualization, `GanttChart`, drawn by `CustomVisApplicationViewer`.

Read from a dashboard made by hand in the editor, then rebuilt from code on Library 11.6.1200 (December 2026): 8 rows, 118 bars.
Older Library versions may not have it.

```json
{"id": "moves", "type": "gantt", "row": "Vehicle", "start": "Start Time", "end": "End Time",
 "status": "Movement Type", "colors": {"Trip": "#5E35B1", "Waiting": "#A5A5A5"},
 "hours": "0-24", "zoom": "hours", "box": [0, 16, 100, 84]}
```

| Zone | id | Object |
|---|---|---|
| Project Hierarchy | 3 | the row attribute |
| Start Date | 4 | a date-time attribute |
| End Date | 6 | a date-time attribute |
| Status | 8 | the attribute the colors follow |

The editor also shows Duration, Column, Dependencies, Label and Tooltip. Their ids were not read.

Settings are in `<cvp>`: `zoomLevel` (`hours`, `days`), `workingHours` and `thresholds` (JSON, one rule per colored element).

## Gotchas

- **Night bars are hidden by default.** The editor's working hours are 9-17. The builder sends `0-24`.
- **Rows can go missing without a message.** With incremental fetch on, only 7 of the 8 rows were drawn. The builder switches
  it off (`EnableIFOnGrid: 0`). Compare the row count with the data when you change this.
- **Status alone does not color the bars.** It shows an icon. The colors come from `thresholds`.
- REST returns no metric values for a Gantt, so the check after a build counts rows of the first page only.
