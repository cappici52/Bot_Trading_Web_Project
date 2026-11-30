# Working in Paper Desk

- Keep runtime on the user's computer with zero mandatory additional cost. Use free dependencies and authorized production market data.
- All orders remain in the SQLite simulator. Simulated execution on a live feed requires fresh, timestamped and eligible production bid/ask. Keep fixture, delayed and historical prices away from that order path. Report a missing or unauthorized feed as unavailable.
- Keep provider credentials, market data, databases and large artifacts outside Git. Update the English and Thai UI labels and documentation when changing user workflows.
- Run the offline backend tests with `python -m pytest -q` and the frontend type check and build with `npm run build` from `web/`. Report opt-in provider smoke results separately. Provider smoke tests use isolated data and any test orders are simulated.
