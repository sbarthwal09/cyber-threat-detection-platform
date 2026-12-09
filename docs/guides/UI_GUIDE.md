# UI guide

The dashboard is one HTML page with five views. Selecting a sidebar link changes the URL fragment, such as `#alerts`, and shows that section without loading a new document. The back and forward buttons work because each view has its own fragment. FastAPI serves the page, assets and the APIs from the same origin.

## Where the numbers come from

| View | Source and behaviour |
| --- | --- |
| Overview | `/api/stats` supplies the counts and time series. The attack rate divides attacks by the total. The browser animates changes and polls more frequently during replay. The separate threat feed reads the latest alerts, so filters on the Alerts page never hide feed entries. |
| Alerts | `/api/alerts/page` queries the database with search, filters, sort and pagination. Page counts are from SQLite. Export uses the same query across all matching pages. |
| CSV upload | `/api/predict/csv` returns the original per-row prediction and scores. The frontend displays the response and refreshes the summary. The sample CSV comes from the held-out benchmark. |
| Model performance | `/api/metrics` serves the committed `docs/metrics.json` directly. The chosen task controls which table and saved figures are displayed. |
| About | The project team comes from `frontend/team.json`. Edit the names there. The dataset counts and benchmark stack versions come from the saved report. |

## How the code fits together

`frontend/index.html` holds semantic markup for all five views, both dialogs and the loading states. `frontend/styles.css` defines design tokens, mobile layout, light and dark colours, motion and print rules. `frontend/js/app.js` shows the selected view, remembers the theme using local storage, updates replay and counters, submits CSVs, and confirms data clearing.

`frontend/js/ui.js` provides the shared API and DOM helpers. It inserts dynamic text using `textContent`. `frontend/js/charts.js` converts API data to Chart.js datasets, redraws only changed values and restyles the plots on theme changes. `frontend/js/alerts.js` manages the feed, table query, filters, sorting, export and detail drawer. `frontend/js/reports.js` reads the saved evaluation and builds the performance and About views.

## Explain it in the viva

When the replay starts, FastAPI reads stored test records in file order and passes each row through the saved pipelines. Pause keeps the current position. Resume continues from it. Stop ends the run and retains the recorded predictions. Reset in the replay controls moves back to the start while keeping stored history. Clear all data is the separate destructive action. It stops the replay and clears observations after confirmation. A hosted deployment needs an admin password to enable it.

An alert drawer displays the actual binary and multiclass scores captured during inference, the key connection fields and the rule used to set severity. Older alerts can show their timestamp, category and confidence. Their original record and full probability vectors were unavailable before the upgrade. The category scores are model outputs and can be poorly calibrated, especially on rare classes.

The page uses native buttons, form labels, dialogs and keyboard focus. Escape closes the detail drawer. Preferences for reduced motion disable animated transitions, and printing keeps the selected view's content while hiding controls. The light and dark toggle affects layout colours and chart colours.

For a demonstration, start replay, open an alert from the feed, filter the Alerts table, and export the result. Then upload the demo CSV and use Model performance to explain why high binary precision can coexist with missed R2L and U2R cases.
