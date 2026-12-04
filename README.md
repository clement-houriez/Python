# Stock Backtesting Bot

A Python backtesting engine for equity trading strategies. It computes technical
indicators from scratch, generates rule-based trading signals, simulates
execution including fees, and stores results in SQLite for analysis and plotting.

## What it does

- Downloads historical price data via the Yahoo Finance API
- Computes EMA-12 / EMA-26 / EMA-200, MACD, a 9-period signal line, and RSI-14 from scratch.
- Generates signals from a rule set: MACD crossover + 200-EMA trend filter + RSI-30/70 adjustment
- Simulates execution with a delta threshold, a FIFO order queue, fees, and cash / position / NAV / PnL tracking
- Stores price, indicator, signal, and PnL data in a 7-table SQLite schema
- Plots cumulative PnL by ticker with Matplotlib

## Signal logic

For each bar, a signal is produced in three stages:

1. **MACD crossover** — MACD line crossing above/below the signal line → BUY / SELL
2. **200-EMA filter** — price above/below the 200-EMA upgrades BUY/SELL to STRONG_BUY/STRONG_SELL
3. **RSI adjustment** — RSI < 30 or > 70 can upgrade (STRONG → FULL) or change to HOLD

The different signal options: `HOLD, BUY, STRONG_BUY, FULL_BUY, SELL, STRONG_SELL, FULL_SELL`

## To run the program:

```bash
pip install pandas numpy yfinance matplotlib rich
python main.py
