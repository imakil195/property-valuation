# Property Valuation Engine

An AI tool that estimates the fair market value of a property in India, so a lender can value loan collateral without a physical inspection.

For each property it returns:

- **Estimated price**, with a low-to-high range
- **Confidence level**
- **Top reasons** behind the price
- **Lending decision**: safe loan amount, and whether a physical valuation is still needed

## Scope

First version: residential flats in Bengaluru. Other cities and commercial property come later.

## Stack

- **Model:** Python, LightGBM, SHAP
- **Data:** public listings, OpenStreetMap, government circle rates
- **Backend:** FastAPI
- **Frontend:** Next.js, Tailwind

## Status

Early work in progress.
