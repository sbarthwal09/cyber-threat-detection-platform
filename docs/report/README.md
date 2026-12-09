# Project report

The compiled report for the Cyber Threat Detection Platform is kept here.

| File | Purpose |
| --- | --- |
| `Cyber_Threat_Detection_Platform_Report.docx` | Editable 29-page report built from the university project-synopsis template. |
| `Cyber_Threat_Detection_Platform_Report.pdf` | PDF rendering for review and printing. |
| `build_report.py` | Rebuilds the DOCX from the bundled synopsis template, the project screenshots and the generated diagrams. |
| `templates/Synopsis.docx` | The university project-synopsis template used for the cover, logo, Part A form and front matter. |
| `assets/make_diagrams.py` | Regenerates the architecture and replay state diagrams. |
| `assets/architecture.png`, `assets/state_machine.png` | Generated report diagrams. |
| `toc_pages.json` | Page numbers extracted from the rendered PDF and used in the table of contents. |

## Regenerate

The report build needs `python-docx` (and `matplotlib` for diagrams). Those are included in `requirements-dev.txt`:

```bash
python -m pip install -r requirements-dev.txt
python docs/report/assets/make_diagrams.py
python docs/report/build_report.py
```

To refresh the PDF after rebuilding the DOCX, convert it with Word, LibreOffice, or the DSH office converter:

```text
docs/report/Cyber_Threat_Detection_Platform_Report.docx -> docs/report/Cyber_Threat_Detection_Platform_Report.pdf
```

The report uses the five screenshots in `docs/screenshots/` and the result figures in `docs/figures/`. Refresh those first if the dashboard or measured results change.

## Before submission

The project metadata available in this repository did not include roll numbers or the faculty coordinator's name. They are intentionally left as blank lines in the cover page and Part A form. Update those fields in the DOCX before printing.
