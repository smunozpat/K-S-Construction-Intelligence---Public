# K&S Construction | Estimating & Job Cost Analysis

Construction estimating and job-cost analysis software based on residential remodeling workflows at K&S Construction. This public version demonstrates quantity takeoffs, material pricing, labor estimating, bid preparation, estimate quality checks and historical cost analysis using synthetic data.

## Construction workflows

| Workflow | Inputs | Outputs |
|---|---|---|
| Quantity takeoff & estimating | Scope, material quantities, units, waste allowance | Priced line items and material requirements |
| Labor estimating | Labor hours per unit and hourly rate | Estimated labor hours and cost |
| Bid pricing | Direct costs, overhead allowance and target margin | Draft bid amount for estimator review |
| Estimate quality checks | Priced lines and scope information | Missing inputs, duplicate lines and scope warnings |
| Job cost analysis | Estimated cost, actual cost and final revenue | Cost variance, gross margin and change-order share |

## Example: basement finishing estimate

The sample project includes drywall, insulation, luxury vinyl plank flooring, baseboard trim and painting.

| Work item | Measured quantity |
|---|---:|
| Drywall | 850 sq ft |
| Insulation | 600 sq ft |
| Vinyl plank flooring | 475 sq ft |
| Baseboard | 120 linear ft |
| Wall painting | 850 sq ft |

At the sample's $35 hourly labor rate, 12% overhead allowance and 25% target margin, the checked-in estimate summary reports approximately:

| Estimate component | Synthetic amount |
|---|---:|
| Materials | $3,132 |
| Labor | 75.73 hours / $2,650 |
| Direct cost | $5,783 |
| Draft bid | $8,635 |

See [sample estimate](sample_estimate.csv) and [estimate summary](sample_estimate_summary.csv) for the line-level breakdown. These figures are illustrative, not actual client prices.

## Estimating method

```text
Material quantity = measured quantity × (1 + waste allowance)
Material cost = material quantity × unit price
Labor hours = measured quantity × labor hours per unit
Labor cost = labor hours × hourly labor rate
Direct cost = material cost + labor cost
Draft bid = direct cost × (1 + overhead rate) / (1 - target margin)
```

The bid is a draft estimate, not an approved contract. The target margin is calculated after the modeled overhead allowance; it does not establish realized net profit. Confirm site measurements, specifications, supplier quotes, exclusions, applicable taxes and fees, and contract terms before issuing an estimate.

## Estimate quality checks

The rule-based checks in `quote_review.py` identify missing prices or quantities, potentially duplicated line items, typical scope items that may be absent, and margin warnings. A construction estimator must determine whether an exclusion or duplicate is intentional. The code does not use a language model and does not approve customer contracts.

## Historical construction-record analysis

The following findings were previously documented from K&S construction records. They describe particular quote and invoice comparisons, not verified savings across all jobs or realized company-wide financial performance.

| Analysis | Documented finding |
|---|---:|
| Supplier quote discount | 21.9% on one material estimate |
| Comparable supplier quote | Approximately 2.3% lower than the alternative supplier |
| Selected matched line items vs. local benchmark midpoint | Approximately 52.1% below benchmark |
| Additional/change-scope items as a share of one matching invoice | Approximately 9.5% |
| Payment schedules | Equal-stage and 50% / 25% / 25% structures |

These comparisons are historical; they are not current supplier prices. Confirm comparable materials, quantities, delivery terms and pricing dates before a procurement decision.

## Repository files

| File | Purpose |
|---|---|
| `estimate.py` | Generate material, labor and bid estimates |
| `quote_review.py` | Check estimates for missing inputs and scope issues |
| `evaluate.py` | Analyze estimated vs. actual job costs |
| `eval_quote_review.py` | Run sample quality-check cases |
| `app.py` | Interactive construction estimating interface |
| `sample_job_request.csv` | Example scope and measured quantities |
| `sample_material_prices.csv` | Example unit costs, waste and labor assumptions |
| `sample_historical_jobs.csv` | Example completed-job cost records |

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python estimate.py --job sample_job_request.csv --prices sample_material_prices.csv --output estimate.csv
python evaluate.py --history sample_historical_jobs.csv --output evaluation.json
```

To run the estimate quality checks and test cases:

```bash
python quote_review.py --estimate estimate.csv --output-json quote_review_output.json --output-md quote_review_output.md
python eval_quote_review.py --cases sample_quote_review_cases.json --prices sample_material_prices.csv --output quote_review_eval_results.json
streamlit run app.py
```

## Public data policy

All included project quantities, prices, job histories and sample financial totals are synthetic. No private client names, addresses, contact details, invoices, contracts or actual job-cost records are included. Historical comparison percentages above are summarized from previously documented private source analysis, not derived from the synthetic examples.
