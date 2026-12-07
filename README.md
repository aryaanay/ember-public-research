# Ember public paper research

Scheduled SPY opening-range research using Python's standard library and public
15-minute OHLC data. Runs after the US session on weekdays. No brokerage account,
private portfolio data, API keys, or model calls are involved.

Run python -B -m unittest test_orb, then python -B orb_feed.py.
The latest report splits the available month chronologically. Both halves are
historical simulations. The later half is a held-out evaluation, not a live ledger.
Costs are 0.20% per side, with 0.60% stress costs. Position risk targets 0.5%
of equity before gaps. Each session allows one long entry and exits before close.
Early-close sessions and incomplete feeds are skipped. Yahoo data can be delayed,
revised, or unavailable. No profitability is claimed.

GitHub Actions uses a standard public Linux runner, no third-party action code,
a five-minute timeout, and a token limited to this repository's report commits.
Schedule timing is approximate. latest.json is the latest successful report.
