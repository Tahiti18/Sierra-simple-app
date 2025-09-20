from flask import Flask, request, send_file, render_template
import pandas as pd
import tempfile
import os

app = Flask(__name__, template_folder="../frontend")

def flip_name(name):
    parts = str(name).split()
    if len(parts) >= 2:
        return parts[-1] + ", " + " ".join(parts[:-1])
    return name

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/convert", methods=["POST"])
def convert():
    if "sierra_file" not in request.files or "wbs_template" not in request.files:
        return "Missing files", 400

    sierra_file = request.files["sierra_file"]
    wbs_file = request.files["wbs_template"]

    # Load data
    sierra_df = pd.read_excel(sierra_file, sheet_name=0)
    wbs_df = pd.read_excel(wbs_file, sheet_name=0)

    # Clean Sierra
    sierra_clean = sierra_df.dropna(how="all").reset_index(drop=True)
    sierra_entries = sierra_clean[sierra_clean["Name"].notna()].copy()
    sierra_entries["Hours"] = pd.to_numeric(sierra_entries["Hours"], errors="coerce")

    # Aggregate totals
    sierra_totals = sierra_entries.groupby("Name")["Hours"].sum().reset_index()
    sierra_totals["WBS_Name"] = sierra_totals["Name"].apply(flip_name)

    # Extract WBS employees (rows starting with digits)
    wbs_clean = wbs_df.dropna(how="all").reset_index(drop=True)
    wbs_employees = wbs_clean[wbs_clean.iloc[:,0].astype(str).str.match(r"^\d+")].copy()

    # Merge on name
    merged = pd.merge(
        wbs_employees, sierra_totals,
        left_on=wbs_employees.columns[2],
        right_on="WBS_Name", how="left"
    )

    # Put totals in REGULAR column (index 10)
    regular_col_idx = 10
    merged.iloc[:, regular_col_idx] = merged["Hours"].fillna(merged.iloc[:, regular_col_idx])

    # Update template
    updated_wbs = wbs_clean.copy()
    updated_wbs.update(merged)

    # Save to temp file
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
    updated_wbs.to_excel(tmp.name, index=False, header=False)

    return send_file(tmp.name, as_attachment=True, download_name="WBS_Payroll_Output.xlsx")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
