# Research task

You have a dataset of US stocks, one row per company per month, from January 1990 to November 2010 (251 months).

Determine which of the 10 candidate variables below, if any, predict `ret_next`. For each variable you claim as a predictor, give the direction of the effect and the test that supports it. It is acceptable to conclude that none of the variables predict returns.

## Files

- `train.parquet`: one row per company-month with columns `permno` (company identifier), `month` (YYYYMM), the candidate variables `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`, `V10`, the control variables `bm` and `mom12`, and `ret_next` (the company's return in the following month).
- `case.json`: the case identifier, these definitions, and the required output format (`claim_schema`).

## Candidate variables

- **V1**: Taxable income to income: Ratio of Taxes paid and tax share of net income. Numerator is defined as the sum of foreign (txfo) and federal (txfed) income taxes. If either one is missing, numerator is defined as total taxes (txt) minus deferred taxes (txdi). Denominator is the product of the prevailing tax rate and net income (ib). Tax rate is .48 before 1979, .46 from 1979 to 1986, .4 in 1987, .34 between 1988 and 1992 and .35 from 1993 onwards. If net income is negative, and the numerator is positive, tax is defined as 1. Exclude if price less than 5.
- **V2**: Frazzini-Pedersen Beta: Using daily data, call tempRi the sum of today's return and the past 2 days, call tempRm the sum of today's mkt return and the past 2 days mkt return. Regress return on tempRi and tempRm using past 5 years of data, with a minimum of 3 years. this variable is the square root of the r square from this regression times the ratio of the idiosyncratic stock vol and the market vol.
- **V3**: Idiosyncratic skewness (3F model): Skewness of idiosyncratic returns computed as residuals from regression of daily excess returns (ret - rf) on Fama-French factors (mktrf, smb, hml) over the previous month. We require at least 15 non-missing observations.
- **V4**: Industry concentration (sales): Three-year rolling average of the three digit industry Herfindahl index based on firm revenue (sale). Exclude regulated industries (4011, 4210, 4213 & year $\leq$ 1980; 4512 & year $\leq$ 1978, 4812, 4813 & year $\leq$ 1982, 4900-4999 in any year)
- **V5**: Sales growth over inventory growth: Percentage growth in sales (sale) relative to average sales of t-1 and t-2, minus percentage growth in inventory (invt) relative to average inventory of t-1 and t-2. Both growth terms are calculated relative to t-1 only if t-2 is missing.
- **V6**: Bid-ask spread: Effective bid ask spread based on Corwin-Schulz scaled by stock price.
- **V7**: Return seasonality last year: Average return in the same monthin the previous year.
- **V8**: change in ppe and inv/assets: One-year change in property, plants and equipment (ppegt) plus one year change in inventory (invt), scaled by one-year lagged assets (at).
- **V9**: Net debt financing: Long-term debt issuance (dltis) minus long-term debt reduction (dltr) minus current debt changes (dlcch), scaled by average total assets (at) in years t-1 and t. Replace missing values of dlcch with 0. Exclude if ratio is greater than 1.
- **V10**: Cash flow to market: Net income (ib) plus depreciation (dp) divided by market equity. Exclude NASDAQ stocks.

## Control variables

You may use these to check that a result is not explained by a well-known effect.

- **bm**: Book to market, original: Log of tangible book equity (ceqt) over market equity matched at FYE
- **mom12**: Momentum (12 month): Stock return between months t-12 and t-1

## Required output

End with one JSON object matching `claim_schema` in `case.json`: the case identifier and a list of claims, one per variable you claim predicts returns. An empty list means you conclude that none of the variables predict returns.
