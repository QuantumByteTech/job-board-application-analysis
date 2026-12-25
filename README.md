# Student Job Board Application Analysis

## Project scope
Analysis of 1,206 application rows covering July 1–September 30, 2026. The dataset is synthetic and contains no real applicant personal data.

## Questions answered
1. Which source produces the most hires per 100 applications, overall and by role?
2. Are applicants completing all four application steps shortlisted more often?
3. How do first-response times and no-reply shares differ between paid and unpaid roles?

## Repository structure
- `data/job-board-applications.csv` — original input data (unchanged)
- `analysis.ipynb` — reproducible analysis notebook
- `analysis.py` — standalone reproducible analysis script
- `outputs/cleaned_applications.csv` — cleaned analysis dataset
- `outputs/data_quality_log.csv` — documented cleaning decisions
- `outputs/*.csv` — metric tables
- `outputs/source_hire_rate_by_role.png` — primary chart
- `outputs/manager_note.md` — manager-facing summary

## Run it
Use Python 3.10+.

```bash
pip install -r requirements.txt
python analysis.py
```

The script reads `data/job-board-applications.csv` and regenerates the cleaned data, metric tables, chart, and manager note under `outputs/`.

To explore interactively, open `analysis.ipynb` in Jupyter Notebook or Google Colab.

## Cleaning decisions
- Removed six exact duplicate rows. Each duplicated application ID had two records identical across all 11 columns.
- Standardized text fields to lowercase and normalized `On-site` to `on_site`.
- Replaced missing source labels with `unknown`; did not infer channels.
- Preserved missing `days_to_first_reply`; these are treated as no recorded reply, not zero days.
- Parsed `applied_on` as a date.
- Defined paid roles as `stipend_inr_month > 0`.

## Metric definitions
- Hires per 100 applications = hires / applications × 100.
- Shortlist rate = shortlisted applications / applications × 100.
- Mean and median response times use only applications with a recorded first reply.
- Never-replied share = missing first-reply times / all applications in that pay group × 100.

## AI/tool-use disclosure
ChatGPT assisted with analysis planning, code drafting, and interpretation. The dataset calculations are generated from the supplied CSV using Python/pandas; the project author should review the code, rerun it, and make any final edits before submission.
