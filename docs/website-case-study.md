# Portfolio website content

**Title:** Factor Investing & Portfolio Construction  
**Category:** Quantitative Research (use closest existing research category if the taxonomy differs)  
**Status:** Development complete — owner local verification passed; pending explicit publication approval  
**Year:** 2026  
**Cover:** figures/sharpe-comparison.svg — original research visualization of Sharpe differences and uncertainty  
**Technology tags:** Python, NumPy, pandas, SciPy, Matplotlib, Jupyter, GitHub Actions, Quantitative Finance, Portfolio Optimization, Statistical Inference

## Short collection description

Quantitative investment research evaluating the historical performance, risk and robustness of alternative equity portfolio construction methods under estimation uncertainty, transaction costs and changing market conditions.

## Detailed case study

### Overview
Developed a reproducible quantitative investment research framework to investigate whether risk-based and optimized portfolio allocation strategies deliver meaningful improvements in risk-adjusted performance over simpler diversification methods. The research emphasizes the reliability of historical investment results rather than identifying the highest-returning strategy.

### Methodology
Using historical value-weighted equity research portfolios from the Kenneth R. French Data Library, the study compares five allocation strategies across 30 years of monthly evaluation data. A chronological backtesting framework estimates allocations from historical observations, incorporates portfolio weight constraints and rebalancing, and models transaction costs from portfolio allocation turnover. Statistical uncertainty is evaluated through paired block bootstrap confidence intervals with adjustment for multiple strategy comparisons.

### Findings
Minimum-variance optimization produced the highest observed Sharpe ratio, but its estimated improvement over equal weighting was not statistically conclusive after accounting for uncertainty. Inverse-volatility allocation demonstrated a smaller historical improvement with substantially less turnover and concentration. Mean-variance optimization introduced greater allocation instability and transaction cost exposure without convincing evidence of superior risk-adjusted performance. Results also varied across historical periods and market environments.

### Technical implementation
Built a modular Python research package for source acquisition and validation, constrained portfolio optimization, chronological portfolio simulation, risk and performance evaluation, statistical inference and sensitivity analysis. The project includes a reproducible research notebook, analytical visualizations, independently verified financial calculations, automated tests and GitHub Actions continuous integration.

### Limitations
The study uses reconstructed academic portfolios rather than directly investable securities. Modeled costs reflect reallocations between portfolio sleeves and do not include the full costs of underlying securities trading. Historical revisions and unavailable real-time vintage information limit claims about prospective performance. This research is methodological and educational, not an investment recommendation.

AI-assisted development and verification were used. The frozen historical experiment was independently reproduced on the owner's Mac; publication remains subject to explicit owner approval.
