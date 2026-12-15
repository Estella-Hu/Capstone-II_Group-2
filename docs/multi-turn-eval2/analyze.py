"""
Compare results/pneuma.csv with results/pneuma_mem.csv.

  python analyze.py                       # default file names
  python analyze.py results/a.csv results/b.csv

Per question, turns are averaged over runs. Saving = baseline turns - memory turns
(positive = memory needed fewer turns). Paired Wilcoxon signed-rank across questions.
"""
import sys
import pandas as pd
from scipy.stats import wilcoxon

base_f = sys.argv[1] if len(sys.argv) > 1 else "results/pneuma.csv"
mem_f = sys.argv[2] if len(sys.argv) > 2 else "results/pneuma_mem.csv"
b, m = pd.read_csv(base_f), pd.read_csv(mem_f)

def per_q(df):
    df["converged"] = ~df["censored"].astype(str).str.lower().eq("true")
    if "domain" not in df.columns:
        df["domain"] = df["question_id"].str.split("-").str[0]
    return df.groupby(["question_id", "domain", "transfer"]).agg(turns=("turns_to_convergence", "mean"),
                                                       converged=("converged", "mean"),
                                                       wrong_commits=("wrong_commits", "mean")).reset_index()

pb, pm = per_q(b), per_q(m)
j = pb.merge(pm, on=["question_id", "domain", "transfer"], suffixes=("_base", "_mem"))
j["saving"] = j["turns_base"] - j["turns_mem"]

pd.set_option("display.width", 160)
print(j.sort_values(["domain", "transfer", "question_id"]).round(2).to_string(index=False))
print("\nBy transfer label:")
print(j.groupby("transfer")[["turns_base", "turns_mem", "saving", "converged_base", "converged_mem", "wrong_commits_base", "wrong_commits_mem"]].mean().round(2))
print("\nBy domain:")
print(j.groupby("domain")[["turns_base", "turns_mem", "saving", "converged_base", "converged_mem"]].agg(["mean", "count"]).round(2))
print(f"\nOverall: mean saving {j['saving'].mean():.2f} turns, median {j['saving'].median():.2f}, n={len(j)}")
nz = j[j["saving"] != 0]
if len(nz) >= 1:
    stat, p = wilcoxon(j["turns_base"], j["turns_mem"], zero_method="wilcox")
    print(f"Wilcoxon signed-rank (two-sided): W={stat:.1f}, p={p:.4f}  ({len(nz)} non-zero differences)")
else:
    print("All differences are zero; Wilcoxon not applicable.")
