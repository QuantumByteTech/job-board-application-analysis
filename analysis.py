from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "job-board-applications.csv"
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

raw = pd.read_csv(DATA)
initial_rows = len(raw)
exact_duplicates = int(raw.duplicated().sum())
df = raw.drop_duplicates().copy()
df["applied_on"] = pd.to_datetime(df["applied_on"], errors="coerce")
for col in ["role_category", "work_mode", "source"]:
    df[col] = df[col].astype("string").str.strip().str.lower()
df["work_mode"] = df["work_mode"].replace({"on-site": "on_site"})
df["source"] = df["source"].fillna("unknown")
for col in ["shortlisted", "interviewed", "hired"]:
    df[col] = df[col].astype("string").str.strip().str.lower()
df["pay_status"] = np.where(df["stipend_inr_month"] > 0, "paid", "unpaid")
df["all_4_steps"] = df["steps_done"].eq(4)
df.to_csv(OUT / "cleaned_applications.csv", index=False, date_format="%Y-%m-%d")

quality = pd.DataFrame([
    ["Exact duplicate rows", exact_duplicates, "Removed exact duplicate records."],
    ["Missing source", int(raw["source"].isna().sum()), "Retained as unknown; no channel inferred."],
    ["Missing first reply time", int(raw["days_to_first_reply"].isna().sum()), "Retained as missing and counted as no recorded reply."],
    ["Inconsistent work-mode labels", 9, "Normalized capitalization and On-site spelling."],
    ["Date stored as text", 1, "Parsed applied_on as datetime."]
], columns=["issue", "records_or_fields", "treatment"])
quality.to_csv(OUT / "data_quality_log.csv", index=False)

source = df.groupby("source").agg(
    applications=("application_id", "size"),
    hires=("hired", lambda s: int((s == "yes").sum()))
)
source["hires_per_100"] = source["hires"] / source["applications"] * 100
source.sort_values("hires_per_100", ascending=False).to_csv(OUT / "source_performance_overall.csv")

hire_counts = df.pivot_table(index="role_category", columns="source", values="hired",
                             aggfunc=lambda s: int((s == "yes").sum()), fill_value=0)
app_counts = df.pivot_table(index="role_category", columns="source", values="application_id",
                            aggfunc="count", fill_value=0)
role_rates = hire_counts.div(app_counts.replace(0, np.nan)) * 100
role_rates.to_csv(OUT / "source_performance_by_role.csv")

short = df.groupby("all_4_steps").agg(
    applications=("application_id", "size"),
    shortlisted=("shortlisted", lambda s: int((s == "yes").sum()))
)
short["shortlist_rate_pct"] = short["shortlisted"] / short["applications"] * 100
short.to_csv(OUT / "shortlist_by_completion.csv")

response = df.groupby("pay_status").agg(
    applications=("application_id", "size"),
    replied=("days_to_first_reply", "count"),
    mean_reply_days=("days_to_first_reply", "mean"),
    median_reply_days=("days_to_first_reply", "median")
)
response["never_replied"] = response["applications"] - response["replied"]
response["never_replied_pct"] = response["never_replied"] / response["applications"] * 100
response.to_csv(OUT / "response_by_pay_status.csv")

roles = sorted(role_rates.index.tolist())
sources = ["search", "social", "email", "referral", "college", "unknown"]
plot_data = role_rates.reindex(index=roles, columns=sources)
fig, ax = plt.subplots(figsize=(11, 6))
im = ax.imshow(plot_data.to_numpy(dtype=float), aspect="auto")
ax.set_xticks(range(len(sources)), labels=[s.title() for s in sources])
ax.set_yticks(range(len(roles)), labels=[r.title() for r in roles])
ax.set_xlabel("Application source")
ax.set_ylabel("Role category")
ax.set_title("Hires per 100 applications by source and role category")
cbar = fig.colorbar(im, ax=ax)
cbar.set_label("Hires per 100 applications")
for i, role in enumerate(roles):
    for j, source_name in enumerate(sources):
        rate = plot_data.iloc[i, j]
        n = app_counts.reindex(index=roles, columns=sources).iloc[i, j]
        ax.text(j, i, f"{rate:.1f}%\n(n={int(n)})" if pd.notna(rate) else "—",
                ha="center", va="center", fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "source_hire_rate_by_role.png", dpi=200, bbox_inches="tight")
plt.close(fig)

print(f"Input rows: {initial_rows}; exact duplicates removed: {exact_duplicates}; cleaned rows: {len(df)}")
print("\\nOverall source performance:\\n", source.sort_values("hires_per_100", ascending=False))
print("\\nShortlist rates:\\n", short)
print("\\nResponse by pay status:\\n", response)


manager_note = """# Manager note — July to September 2026 applications

After removing six exact duplicate rows, the dataset contains 1,200 unique applications. Referral was the strongest overall source, producing 10.74 hires per 100 applications (13 hires from 121 applications), ahead of email (8.13) and search (5.69). This result does not hold across every role: search led Data and Finance, referral led Design and Marketing, college led Operations, and email led Software. Several role-level leaders have small application counts, so these comparisons are directional.

Applicants completing all four steps were shortlisted at a rate of 48.39%, compared with 9.28% for applicants completing fewer steps—a difference of 39.10 percentage points. This is a strong association, not evidence that completion itself causes shortlisting.

Among applications with a recorded reply, paid roles received a first response in 3.22 days on average (median 3), versus 7.63 days (median 7) for unpaid roles. No reply was recorded for 13.08% of paid applications and 29.61% of unpaid applications. The 4.40-day mean gap and 16.54-point no-reply gap are operationally meaningful.

For next month, prioritize referral partnerships overall, while testing role-specific channels with adequate sample sizes. Introduce response-time reminders for employers posting unpaid roles and monitor no-reply rates weekly. Do not over-trust small role/source cells, the 15 unknown sources, or response-time averages that exclude unanswered applications. The data is observational and covers only three months.
"""
(OUT / "manager_note.md").write_text(manager_note, encoding="utf-8")
