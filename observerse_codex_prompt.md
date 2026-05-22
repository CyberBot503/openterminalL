You are Codex working inside my development environment. Continue an isolated research project called:
PROJECT OBSERVERSE / FUTURE LEAK SCORE
Important: this is NOT a Lantern production feature yet. Do not wire anything into Lantern production. Do not modify Lantern scoring, alpha_score, composite_score, router tiers, UI, execution, live trading, database schema, or existing production pipeline unless explicitly instructed later.
MISSION
Build and test a standalone research system that tries to detect “future pressure” in stocks before the move fully plays out. This is not literal time travel. It is a legitimate market-research experiment using only point-in-time price/volume/relative-strength/catalyst data to see whether we can identify high-probability 5D/10D bullish pockets.
CORE IDEA
Create a “Future Leak Score” that estimates whether a stock is showing early hidden pressure through:
- relative strength vs SPY/QQQ/sector
- momentum buildup
- volume expansion
- price compression before expansion
- close location near recent range high
- RSI/MACD-style trend health
- optional catalyst/news/sentiment/earnings/analyst data if available
- optional options pressure if available
CURRENT MANUAL RESEARCH RESULTS TO CONTINUE FROM
We already ran small isolated tests outside the repo:
1. AAPL-only Alpaca IEX pilot:
- Symbol: AAPL
- Benchmark: SPY
- Usable rows: 33
- Test top 30% picks: n=4
- Future Leak win rate: 75%
- Avg 5D return: +2.59%
- Verdict: smoke test only, too small.
2. Stooq 5-symbol recent test:
- Symbols: AAPL, MSFT, AMD, AMZN, GOOGL
- Benchmark: SPY
- Usable rows: 161
- Base 5D green rate: 80.75%, bullish sample
- Overall top 30%: Future Leak 75.51% vs baseline 73.47%
- Overall top 20%: Future Leak 78.79% vs baseline 75.76%
- Overall top 10%: Future Leak 70.59% vs baseline 70.59%
- Test-period top 10%: Future Leak 85.71% vs baseline 71.43%, n=7
- Verdict: promising but tiny and inflated by bullish sample.
3. Bigger AAPL Stooq test:
- Symbol: AAPL
- Benchmark: SPY
- Raw rows: 120
- Usable rows: 109
- Base 5D green rate: 45.87%
- Overall top 30%: Future Leak 66.67% vs baseline 72.73%
- Overall top 20%: Future Leak 72.73% vs baseline 59.09%
- Overall top 10%: Future Leak 63.64% vs baseline 54.55%
- Chronological test top 30%: Future Leak 80.00% vs baseline 70.00%, n=10
- Test top 20%: 71.43% vs 71.43%
- Test top 10%: 75.00% vs 75.00%
- Fixed-threshold test was mixed and did not clearly beat baseline.
- Verdict: KEEP AS RESEARCH SIGNAL, NOT VALIDATED AS STANDALONE EDGE.
IMPORTANT INTERPRETATION
We do NOT have a proven 80% win-rate machine yet.
We found small 80%+ pockets, but samples are too small.
The goal now is to test properly across many symbols, years, and regimes.
DO NOT HYPE RESULTS.
If the signal fails, say it failed.
If it only works in tiny pockets, say that.
If it beats baseline only because the market was bullish, say that.
If there is leakage, stop and report it.
DATA GOAL
Build the broadest reliable dataset available from the local environment.
Preferred sources, in order:
1. Existing local Lantern artifacts if available, but do not mutate them.
2. Yahoo Finance via yfinance if network works.
3. Stooq via pandas/read_html or direct CSV if available.
4. Alpaca if API keys are configured in environment variables.
5. Finnhub only if FINNHUB_API_KEY exists in environment variables.
6. Any cached CSV/parquet files already present locally.
Do not ask me to run anything manually unless there is a true blocker.
Try to solve data access yourself.
FIRST TASK: DISCOVER DATA ACCESS
Run a data-source diagnostic script that checks:
- Can import yfinance?
- Can download 5y daily OHLCV for AAPL, SPY, QQQ?
- Can access Stooq CSV?
- Can scrape Stooq historical table?
- Are Alpaca credentials available?
- Is FINNHUB_API_KEY available?
- Are there local parquet/CSV artifacts under:
  - artifacts/
  - backend/artifacts/
  - data/
  - research/
  - /mnt/data/
  - current repo root
- What symbols and date ranges are available?
Write the result to:
artifacts/observerse/data_source_diagnostic.json
artifacts/observerse/data_source_diagnostic.md
Then proceed using the best available source. Do not stop unless no usable data exists.
UNIVERSE
Start with this liquid/high-beta universe:
AAPL, MSFT, NVDA, AMD, AVGO,
META, AMZN, GOOGL, TSLA, CRM,
NFLX, ORCL, ADBE, NOW, PLTR,
COIN, HOOD, SMCI, MU, CRWD,
UBER, SHOP, SNOW, DDOG, PANW,
INTC, QCOM, ARM, MRVL, LRCX,
AMAT, TSM, ASML, MSTR, SOFI,
ROKU, SQ, PYPL, NET, MDB
Benchmarks:
SPY, QQQ, IWM
Sector ETFs if possible:
XLK, XLC, XLY, XLF, XLV, XLI, XLE, XLP, XLU, XLB, XLRE, SMH, SOXX
Minimum acceptable dataset:
- At least 20 symbols
- At least 2 years daily OHLCV
- At least 2,000 usable labeled rows after feature warmup
Preferred:
- 40+ symbols
- 5 years daily OHLCV
- 10,000+ usable labeled rows
LABELS
For every symbol/date, compute:
future_return_1d = close[t+1] / close[t] - 1
future_return_3d = close[t+3] / close[t] - 1
future_return_5d = close[t+5] / close[t] - 1
future_return_10d = close[t+10] / close[t] - 1
win_1d = future_return_1d > 0
win_3d = future_return_3d > 0
win_5d = future_return_5d > 0
win_10d = future_return_10d > 0
Main target:
- 5D win rate and 5D avg return
Secondary target:
- 10D win rate and 10D avg return
FEATURES
Use only same-day or prior data. No future leakage.
Compute per symbol:
Price/momentum:
- ret_1d
- roc_3
- roc_5
- roc_10
- roc_20
- distance from 20D high
- range_pos_20
- range_pos_50
- close above SMA10/SMA20/SMA50
- SMA10/SMA20 trend
- SMA20/SMA50 trend
Relative strength:
- rs_spy_5 = stock_roc_5 - SPY_roc_5
- rs_spy_10
- rs_spy_20
- rs_qqq_5
- rs_qqq_10
- rs_qqq_20
- sector-relative strength if sector ETF is available
Volume:
- vol_ratio_10
- vol_ratio_20
- volume_z_20
- up_day_volume_ratio
- dollar_volume
Volatility/compression:
- ATR14
- ATR_pct
- BB width 20
- BB compression percentile
- 5D realized volatility
- 10D realized volatility
- volatility contraction score
Momentum regime:
- RSI14
- MACD 12/26/9 histogram
- MACD slope
- RSI slope
- ADX if easy
- trend strength
Breakout/accumulation:
- close near 20D high
- close near 50D high
- high-volume close near highs
- compression plus range strength
- breakout proximity
- false-breakout risk if possible
Market regime:
- SPY above SMA20/50/200
- QQQ above SMA20/50/200
- SPY 5D/20D momentum
- VIX if data available
- risk_on flag
- chop flag
Optional catalyst features if data available:
- news_count_24h / 72h
- headline_velocity
- sentiment score
- earnings proximity
- analyst recommendation trend
- company news polarity
BASELINE SCORES
Implement at least these baselines:
1. baseline_momentum_score:
- momentum + RSI + range position
2. baseline_relative_strength_score:
- relative strength vs SPY/QQQ + momentum
3. baseline_compression_breakout_score:
- compression + close near highs + volume
4. equal_weight_technical_score:
- average of normalized momentum, RS, volume, range, RSI, compression
FUTURE LEAK SCORE V1
Start with this transparent deterministic formula:
future_leak_score_v1 =
  0.25 * relative_strength_score
+ 0.18 * momentum_score
+ 0.18 * compression_accumulation_score
+ 0.14 * range_strength_score
+ 0.10 * volume_pressure_score
+ 0.10 * regime_alignment_score
+ 0.05 * momentum_health_score
Where:
- relative_strength_score = normalized blend of RS vs SPY/QQQ/sector
- momentum_score = normalized blend of ROC5/ROC10/ROC20
- compression_accumulation_score = BB compression + volatility contraction + non-dead volume + upper-range close
- range_strength_score = range_pos_20/range_pos_50 + near 20D/50D high
- volume_pressure_score = vol_ratio_10/20 + volume_z
- regime_alignment_score = SPY/QQQ trend regime
- momentum_health_score = RSI/MACD trend health without extreme overextension
FUTURE LEAK SCORE V2 SEARCH
After V1, run a constrained weight search. Do not overfit.
Rules:
- Use walk-forward train/test only.
- Tune weights on train, evaluate on future test.
- Keep formulas simple and interpretable.
- Limit weight grid to sane ranges.
- Compare against V1 and baselines.
- Do not allow future labels into features.
Example weight ranges:
relative_strength: 0.15 to 0.35
momentum: 0.10 to 0.30
compression_accumulation: 0.10 to 0.30
range_strength: 0.05 to 0.20
volume_pressure: 0.05 to 0.20
regime_alignment: 0.00 to 0.15
momentum_health: 0.00 to 0.10
Weights must sum to 1.
VALIDATION
This is the most important part.
Run:
1. Full-sample descriptive metrics
2. Chronological 70/30 holdout
3. Walk-forward splits:
   - train 0–50%, test 50–65%
   - train 0–65%, test 65–80%
   - train 0–80%, test 80–95%
   - train 0–70%, test 70–100%
4. Optional purged/embargoed split:
   - embargo at least 10 trading days around train/test boundary for 5D/10D labels.
Metrics for each score and split:
- n total
- base green rate
- top 30% win rate
- top 20% win rate
- top 10% win rate
- top 5% win rate
- average 5D return
- median 5D return
- profit factor
- avg win
- avg loss
- worst return
- best return
- max drawdown proxy from sequential picks
- symbol concentration
- sector concentration if sector known
- monthly coverage
- number of picks
- lift vs base green rate
- lift vs baseline_momentum_score
- lift vs baseline_relative_strength_score
- lift vs baseline_compression_breakout_score
- lift vs equal_weight_technical_score
Important:
A win-rate number is not enough. A score only matters if it beats baseline on return quality and does not worsen drawdown.
SUCCESS CRITERIA
Do not call it validated unless:
- Leakage audit passes
- At least 2,000 usable labeled rows
- At least 20 symbols
- Future Leak top 10% or top 20% beats all main baselines in at least 3 of 4 walk-forward splits
- Profit factor improves vs baselines in at least 3 of 4 splits
- Worst loss is not materially worse than baseline
- No single symbol contributes more than 20% of top picks
- Result is not only from one bullish month
- Fixed-threshold version does not collapse
Verdict labels:
- VALIDATED_RESEARCH_SIGNAL = clears all criteria
- PROMISING_BUT_UNVALIDATED = good lift but sample/splits/concentration not enough
- MIXED_SIGNAL = works in some buckets but unstable
- DIAGNOSTIC_ONLY = interesting but not tradable
- REJECT = fails vs baselines or leakage detected
LEAKAGE AUDIT
Build a dedicated leakage audit script.
Check:
- Feature columns do not include future_return, win labels, forward returns, target, target proxy.
- All rolling features use current/past data only.
- Labels are shifted forward and excluded from scoring.
- No same-day close leakage issue if the intended decision time is before close. For now define decision time as after daily close, so same-day OHLCV is allowed.
- No data from future benchmark rows.
- No forward-filled target or post-event fields.
- No train/test overlap within label horizon if using purged validation.
- Report all suspicious columns.
Output:
artifacts/observerse/leakage_audit.json
artifacts/observerse/leakage_audit.md
ARTIFACTS TO WRITE
Create these files:
artifacts/observerse/
- data_source_diagnostic.json
- data_source_diagnostic.md
- dataset_summary.json
- scored_panel.parquet
- scored_panel.csv if not too large
- validation_results.json
- validation_results.md
- leakage_audit.json
- leakage_audit.md
- weight_search_results.json
- weight_search_results.md
- observerse_final_report.md
CODE STRUCTURE
Create isolated code under one of these paths:
research/observerse/
or
scripts/research/observerse/
Suggested files:
- data_sources.py
- features.py
- scoring.py
- validation.py
- leakage_audit.py
- weight_search.py
- run_observerse_research.py
- README.md
Do not scatter code across production modules.
RUN COMMANDS
At the end, run:
python -m py_compile on all new Python files
python research/observerse/run_observerse_research.py
If pytest exists:
python -m pytest tests -q
If no tests exist, create minimal tests for:
- score bounds 0–100
- no leakage columns
- labels shift correctly
- no NaN explosion
- validation output exists
FINAL REPORT FORMAT
When done, report in plain English:
1. Data source used
2. Symbols tested
3. Date range
4. Number of usable labeled rows
5. Base green rate
6. Future Leak V1 results
7. Future Leak V2/weight search results
8. Baseline comparisons
9. Walk-forward table
10. Top 10% and top 20% win rates
11. Profit factor and average return
12. Fixed-threshold result
13. Symbol concentration
14. Leakage audit result
15. Final verdict
16. Exact recommendation:
   - continue
   - park
   - reject
   - expand with catalyst/options data
17. Most important next experiment
DO NOT SAY:
- “We have an 80% win rate” unless the validation criteria above are met.
- “This predicts the future.”
- “Trade this live.”
- “Guaranteed.”
- “Production ready.”
DO SAY:

- “Small 80%+ pockets were found” only if true.
- “Not statistically validated” if sample is too small.
- “Baseline also did well” if true.
- “The signal only works in selective buckets” if true.
- “The fixed-threshold test failed/mixed” if true.
CURRENT HYPOTHESIS TO TEST
The Future Leak Score may work best not as a broad signal, but as a selective top-decile/top-quintile ranking layer. It may fail when used too broadly. The key test is whether top 10% / top 20% rankings beat simple momentum and relative-strength baselines across walk-forward splits.
BEGIN NOW.
First run data-source diagnostics, then build the broadest dataset possible, then run the full validation.
