# Factor investing & portfolio construction

**A reproducible quantitative investment research study of portfolio optimization, estimation uncertainty and historical strategy robustness.**

Five allocation benchmarks · 360 evaluation months · 6 academic equity sleeves · 16 scenarios · paired block-bootstrap inference.

## Research question

Do risk-based and optimized allocations across U.S. size/value portfolios improve historical risk-adjusted performance relative to simple diversification after modeled allocation costs and estimation uncertainty?

![Sharpe differences and adjusted uncertainty](figures/sharpe-comparison.svg)

The December 2024 Fama–French archive provides monthly value-weighted returns across six characteristic-sorted U.S. equity portfolios. We compare a market reference, equal-weight allocation, inverse volatility, constrained minimum variance and constrained mean-variance optimization over 1995–2024. Targets use rolling 60-month histories and a one-month skip; holdings drift between quarterly rebalances. Long-only, fully invested, capped targets. No raw market data committed.

| Strategy | Net CAGR | Volatility | Sharpe | Drawdown | Turnover/yr |
|---|---:|---:|---:|---:|---:|
| Market | 10.92% | 15.70% | 0.595 | 50.39% | — |
| Equal weight | 11.27% | 17.64% | 0.566 | 54.13% | 6.01% |
| Inverse volatility | 11.47% | 17.12% | 0.589 | 53.61% | 6.55% |
| Minimum variance | 11.62% | 15.59% | 0.640 | 52.26% | 25.06% |
| Mean variance | 11.38% | 16.68% | 0.595 | 55.57% | 48.69% |

Minimum variance attained the best historical Sharpe, but its paired, family-adjusted interval includes zero difference from equal weight. Inverse volatility shows a small positive estimated advantage with substantially less turnover and concentration. Market is a contextual benchmark, not a cost-matched investable asset. Net performance deducts only hypothetical sleeve-allocation trading costs, not underlying stock trading or management costs.

## Reproduce

Python 3.12 recommended (exact numerical environment in requirements-research.txt). No paid API or credentials.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-research.txt -e '.[test]'
python -m pytest -q
factor-research
python -m factorlab.verify
# Optional current-vintage sensitivity (original acquisition snapshot may change)
factor-research --current-vintage
# If source current vintage has since changed, explicitly accept new hashes:
# factor-research --current-vintage --allow-changed-current
```

The primary archive is hash-pinned; a mismatch stops execution. A changed current vintage is not an exact replication even if it is truncated to the same period. Outputs are in local_outputs/ (ignored): cumulative wealth, drawdowns, allocations, cost sensitivity plots, and precise aggregate tables. Committed results summarize the original execution (including CIZ comparison). No source returns shipped. Notebook: notebooks/research.ipynb; install `.[notebook]` to execute interactively, run from repo root or notebooks directory.

## Design and verification

- [Protocol defined before running results](docs/research-design.md)
- [Dataset selection, source details, financial assumptions and limitations](docs/data-and-limitations.md)
- [Findings, sensitivities and interpretation](docs/findings.md)
- [Original aggregate numerical results](results/)
- [Independent verification](src/factorlab/verify.py) rereads every raw month; checks holdings-based arithmetic, asset drift, costs, compounding, risk statistics, and optimizer first-order feasible-transfer conditions.
- [Tests](tests/) exercise timing/leakage, turnover, weighting constraints, known optimization solution, return parsing and paired inference. CI runs synthetic tests and an archive-based aggregate reproduction.

## Layout

```
src/factorlab/  acquisition, optimization, backtest, metrics, experiment, verification
tests/         automated validation
notebooks/     single reproducible research walkthrough
docs/          protocol, provenance, limitations and findings
results/       aggregate snapshot, inference and independent audit
figures/       original aggregate visualization
```

## Research ethics

This is methodological research, not financial advice. Published academic stock portfolios are not tradable products; revisions and unavailable real-time history limit inference. No live trades, proprietary data or brokerage connections. Public access to French Data Library does not establish permission to redistribute inputs; users acquire source files directly. See data-and-limitations. AI-assisted coding, research design, documentation and verification were used; human review and publication approval are pending. No claims of prospective trading profitability.
