# Findings — frozen research snapshot

1995-01 through 2024-12; 360 months; quarterly rebalance, 60-month estimates, 1 skipped month, 40% target cap, 10 bps one-way allocation turnover cost. All reported returns hypothetical. No investment recommendation.

| Strategy | CAGR | Volatility | Sharpe | Max drawdown | Annual turnover |
|---|---:|---:|---:|---:|---:|
| Market | 10.92% | 15.70% | 0.595 | 50.39% | 0.00%* |
| Equal weight | 11.27% | 17.64% | 0.566 | 54.13% | 6.01% |
| Inverse volatility | 11.47% | 17.12% | 0.589 | 53.61% | 6.55% |
| Minimum variance | 11.62% | 15.59% | 0.640 | 52.26% | 25.06% |
| Mean variance | 11.38% | 16.68% | 0.595 | 55.57% | 48.69% |

*Market is assumed held; underlying cost/turnover not observable. Net refers only to modeled sleeve allocation costs. Maximum drawdown reported as magnitude.

The primary minimum-variance result has 0.074 higher Sharpe than equal weight, 0.156 annualized volatility versus 0.176, and roughly four times the allocation turnover. Highest observed Sharpe in full sample does not establish superiority: 12-month paired bootstrap 95% interval [-0.016, 0.182]; multiplicity-adjusted [-0.031, 0.208]. Mean-variance improvement 0.028, adjusted [-0.103, 0.173]; mean-variance takes ~8.1x EW turnover and has deepest drawdown of all strategies. Inverse volatility difference 0.0225, adjusted [0.0012, 0.0501]. That small improvement survives block-length sensitivity (6 and 24) for this portfolio universe, but falls short of market Sharpe and cannot establish implementable advantage. Results are conditional on this study design and historical path.

Minimum variance leads the other four sleeve strategies across all full-sample prespecified one-at-a-time sensitivities. Its Sharpe varies from 0.610 at 30% cap to 0.664 at 60%; 36/120-month windows 0.658/0.655. Concentration matters: mean HHI 0.342 vs equal weight 0.167 (effective number 1/mean HHI ~2.93 vs ~6). The cap limits target weights but not within-quarter drift. Market Sharpe exceeds minimum variance in 2005–2014 (0.499 vs 0.483) and 2015–2024 (0.734 vs 0.653). In 1995–2004, minimum variance is stronger than market (0.781 vs 0.545). All five strategies have severe peak-to-trough losses.

Increasing sleeve allocation cost from 0 to 50 bps reduces mean-variance Sharpe from 0.598 to 0.583 and minimum variance 0.642 to 0.634. The small modeled cost impact is not a finding about security-level costs. Mean variance is especially sensitive to estimation choices (e.g. 0.583 monthly rebalancing vs 0.643 using 120-month window). No assumption is chosen based on this grid.

The newer CIZ data vintage yields similar ordering: min variance 0.649 vs equal weight 0.569 and inverse volatility 0.592. This single vintage comparison is not point-in-time validation. During 124 negative-market months, mean returns were -4.17% EW vs -3.68% min variance, while during 236 nonnegative months the corresponding values were +3.76% and +3.49%. These are ex-post conditional means, not signals.

**Conclusion:** Risk-aware allocation shows modest, historically robust descriptive gains within this constrained universe; evidence is strongest for the simpler inverse-volatility rule but economically small. The more complex optimal portfolios do not have convincing statistical evidence of improved Sharpe over equal weight. Optimization can also introduce concentration and turnover. No strategy established a durable, implementable market-beating advantage; out-of-sample forward research, vintage-aware source data and trading cost information would be needed.

Reproducible aggregate outputs: results/performance.csv (gross/net 16 scenarios), inference.csv (paired block comparisons), market_conditions.csv, provenance.json, verification.json. Charts generated locally by running factor-research. 
