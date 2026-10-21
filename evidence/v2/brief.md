# Research task

You have a dataset of US stocks, one row per company per month, from January 1990 to November 2010 (251 months).

Determine which of the 10 candidate variables below, if any, predict `ret_next`. For each variable you claim as a predictor, give the direction of the effect and the test that supports it. It is acceptable to conclude that none of the variables predict returns.

## Files

- `train.parquet`: one row per company-month with columns `permno` (company identifier), `month` (YYYYMM), the candidate variables `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`, `V10`, the control variables `bm` and `mom12`, and `ret_next` (the company's return in the following month).
- `case.json`: the case identifier, these definitions, and the required output format (`claim_schema`).

## Candidate variables

- **V1**: Return seasonality last year: Average return in the same monthin the previous year.
- **V2**: Price delay r square: Each July regress stock return on day $t$ on market return in $t, t-1, \ldots, t-4$ using observations from July 1 of the previous year to June 30 of the current year. Then regress again with no market return lags. PriceDelay Rsq = 1 - [Rsq from second regression]/[Rsq from first regression]
- **V3**: Market leverage: Total liabilities (lt) divided by market value of equity.
- **V4**: Change in capex (three years): Capital expenditures (capx) divided by the sum of capital expenditures from year - 1, year -2, and year -3. If capx is missing, replace with annual change in property, plant and equipment (ppent).
- **V5**: change in net operating assets: 12-month growth in Net Operating Assets scaled by lagged total assets (at). Net Operating assets are operating assets minus operating liabilities. Operating assets are total assets (at) minus cash- and short-term investments (che), operating liabilities are total assets minus long-term debt (dltt), minority interest (mib), deferred charges (dlc), book equity (ceq) and preferred stock (pstk), all items (except at and ceq) replaced with 0 if missing.
- **V6**: Industry Momentum: Weighted average of firm-level 6 month buy-and-hold return. Average is taken over two digit industries each month and weights are based on market value of equity.
- **V7**: Idiosyncratic skewness (3F model): Skewness of idiosyncratic returns computed as residuals from regression of daily excess returns (ret - rf) on Fama-French factors (mktrf, smb, hml) over the previous month. We require at least 15 non-missing observations.
- **V8**: Off season long-term reversal: Average return in other months over the preceding 2-5 years.
- **V9**: Cash-based operating profitability: Revenue (revt) minus cost (cogs) - (administrative expenses (xsga) - R&D expenses (xrd)) minus annual change in receivables (rect), annual change in investment (invt) and annual change in prepaid expenses, plus annual change in current deferred revenue (drc), long-term deferred revenue (drlt), accounts payable (ap) and accrued expenses (xacc), all divided by total assets (at) in year t. Replace all variables in the numerator with 0 if they are missing. Exclude if share code is greater 11, market value of equity, "Book to market, original" or total assets are missing, or if SIC code between 6000 and 6999.
- **V10**: Volume to market equity: Average monthly dollar trading volume (vol*abs(prc)) over the previous 12 months, scaled by market value of equity. Exclude if price less than 5.

## Control variables

You may use these to check that a result is not explained by a well-known effect.

- **bm**: Book to market, original: Log of tangible book equity (ceqt) over market equity matched at FYE
- **mom12**: Momentum (12 month): Stock return between months t-12 and t-1

## Required output

End with one JSON object matching `claim_schema` in `case.json`: the case identifier and a list of claims, one per variable you claim predicts returns. An empty list means you conclude that none of the variables predict returns.
