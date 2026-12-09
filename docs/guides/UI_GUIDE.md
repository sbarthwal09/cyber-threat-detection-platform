# UI guide

The dashboard is one HTML page with five views. Selecting a sidebar link changes the URL fragment, such as `#alerts`, and shows that section without loading a new document. The back and forward buttons work because each view has its own fragment. FastAPI serves the page, assets and the APIs from the same origin.

## Where the numbers come from

| View | Source and behaviour |
| --- | --- |
| Overview | `/api/stats` supplies the counts and time series. The attack rate divides attacks by the total. The browser animates changes and polls more frequently during replay, pausing while the tab is hidden. The replay panel offers 12, 24, 50, and 100 rows plus a speed selector. The separate threat feed reads the latest alerts, so filters on the Alerts page never hide feed entries. |
| Alerts | `/api/alerts/page` queries the database with search, filters, sort, page size (10, 25, or 50), and pagination. Active filters appear as removable chips. Page counts are from SQLite. Export uses the same query across all matching pages and adds the saved protocol, service, flag, and both model scores. |
| CSV upload | `/api/predict/csv` returns the original per-row prediction and scores. The view reports the attack and normal totals and can download the results as CSV. The sample CSV comes from the held-out benchmark. |
| Model performance | `/api/metrics` serves the committed `docs/metrics.json` directly. The chosen task controls the comparison table, the selected model's per-class precision/recall table, and the saved figures. |
| About | The project team comes from `frontend/team.json`. Edit the names there. The selected models come from `/api/health`; dataset counts and benchmark stack versions come from the saved report. |

## How the code fits together

`frontend/index.html` holds semantic markup for all five views, both dialogs and the loading states. `frontend/styles.css` defines design tokens, mobile layout, light and dark colours, motion and print rules. `frontend/js/theme.js` applies a stored theme or the operating system preference before the stylesheet loads. `frontend/js/app.js` shows the selected view, remembers the theme using local storage, updates replay and counters, submits CSVs, downloads results, and confirms data clearing.

`frontend/js/ui.js` provides the shared API and DOM helpers. It inserts dynamic text using `textContent`. `frontend/js/charts.js` converts API data to Chart.js datasets, redraws only changed values, restyles the plots on theme changes, and explains when Chart.js cannot load. `frontend/js/alerts.js` manages the feed, table query, filter chips, page size, sorting, export, deep links, and the detail drawer. `frontend/js/reports.js` reads the saved evaluation and builds the performance and About views.

The topbar shows when live data last refreshed. Polling stops while the tab is hidden and refreshes immediately when it becomes visible. The page uses native buttons, form labels, dialogs and keyboard focus. Escape closes the detail drawer. The alert URL includes `alert=<id>`, so a drawer can be bookmarked and reopening the link restores it. Preferences for reduced motion disable animated transitions, and printing keeps the selected view's content while hiding controls. The light and dark toggle affects layout colours, chart colours, and the browser theme colour.

## Explain it in the viva

When the replay starts, FastAPI reads stored test records in file order and passes each row through the saved pipelines. Pause keeps the current position. Resume continues from it. Stop ends the run and retains the recorded predictions. Reset in the replay controls moves back to the start while keeping stored history. Clear all data is the separate destructive action. It stops the replay and clears observations after confirmation. A hosted deployment needs an admin password to enable it.

An alert drawer displays the actual binary and multiclass scores captured during inference, the key connection fields and the rule used to set severity. Older alerts can show their timestamp, category and confidence. Their original record and full probability vectors were unavailable before the upgrade. The category scores are model outputs and can be poorly calibrated, especially on rare classes. [Calibration report](../calibration.md)

The alert table mirrors its state in the URL: filters, sort, order, page size, page number, and the open alert. That makes the back button, bookmarks, and shared links work as expected. Filter chips remove one condition at a time, and the page-size selector changes how many alerts are shown without losing the filters.

The page uses native buttons, form labels, dialogs and keyboard focus. Escape closes the detail drawer. Preferences for reduced motion disable animated transitions, and printing keeps the selected view's content while hiding controls. The light and dark toggle affects layout colours and chart colours.

For a demonstration, start replay, open an alert from the feed, filter the Alerts table, and export the result. Then upload the demo CSV and use Model performance to explain why high binary precision can coexist with missed R2L and U2R cases.
