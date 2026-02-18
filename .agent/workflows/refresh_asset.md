---
description: Refresh COT data for a specific asset (or all)
---

# Refresh COT Data Workflow

This workflow allows you to clear and re-fetch COT data for a specific asset (e.g., GOLD, EUR, USD) or all assets. This is useful when you suspect data corruption or need to update historical data.

## Steps

1.  **Open Terminal**: Ensure you are in the project root (`d:\Forex Dashboard\forex_dashboard`).

2.  **Run Refresh Script**:
    Use the `refresh_asset.py` script.

    *   **Syntax**: `python refresh_asset.py [CURRENCY_CODE] [--history]`
    *   **Arguments**:
        *   `CURRENCY_CODE`: The symbol of the asset (e.g., `GOLD`, `EUR`, `GBP`, `USD`, `BTC`).
        *   `--history`: (Optional) Include to download and parse full historical data (2022-Present). Without this, only the latest report is fetched.

    ### Examples

    **Refresh GOLD (Full History)** - *Recommended for fixing data*
    ```bash
    // turbo
    python refresh_asset.py GOLD --history
    ```

    **Refresh EUR (Latest Only)**
    ```bash
    python refresh_asset.py EUR
    ```

    **Refresh USD (Full History)**
    ```bash
    python refresh_asset.py USD --history
    ```

3.  **Verify Data**:
    After the script completes, you can verify the data using the dashboard or by running the verification script (if available).
