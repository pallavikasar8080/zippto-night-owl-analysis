# Zippto Night Owl — Round 2 Submission

## Project status and data limitation
This package is built around the `orders.csv` file supplied in this conversation (340,249 rows, 15 columns).
The challenge brief also refers to customer, store, rider, cost-sheet and experiment-assignment data. Those supporting files were **not present** in the uploaded materials available for this package. Therefore:
- The orders-only dashboard and cleaning pipeline are executable.
- Metrics that can be calculated from `orders.csv` are calculated by the code.
- Cost-based contribution margin, store-night fixed-cost allocation, customer-level experiment statistics, randomisation checks, confidence intervals and novelty-effect analysis require the missing supporting files.
- The numerical answers pasted in the conversation are retained in `reports/answer_review.md` as candidate-provided figures, **not independently verified**.

Do not describe unverified numbers as independently verified in the walkthrough. Upload the missing source files and rerun the pipeline before claiming full validation.

## Files
- `data/orders.csv` — supplied raw orders file.
- `src/analysis.py` — cleaning and orders-only analysis.
- `app.py` — Streamlit dashboard for the available orders data.
- `sql/analysis.sql` — SQL templates for cleaning and supported metrics.
- `reports/Zippto_Night_Owl_Report.docx` — report draft.
- `reports/answer_review.md` — all 12 questions, with verification status.
- `requirements.txt` — Python dependencies.

## Run locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python src/analysis.py --input data/orders.csv --output data/cleaned_orders.csv
streamlit run app.py
```

## Dashboard deployment
Deploy `app.py` to Streamlit Community Cloud from a public GitHub repository. Ensure the `data/orders.csv` file is committed if you want the app to load it by default. Test the public URL in an incognito window.

## Before final submission
1. Add the original customer, stores, riders, cost-sheet and experiment-assignment files.
2. Validate every business answer from source data.
3. Reconcile the report, SQL outputs and dashboard.
4. Add your own GitHub URL and deployed dashboard URL to the submission form.
