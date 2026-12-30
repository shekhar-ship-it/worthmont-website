# dxbretracker.com

Dubai property data platform by Worthmont Properties. Raw DLD records are public; analysis (`site/g/`) is served only to signed-in users by `functions/g/_middleware.js`.

- `build_data.py` cleans DLD transactions (`data/tx.duckdb`) and the Project Tracker register, and writes `site/d/` (raw) and `site/g/` (analysis).
- `build_site.py` writes the pages. `STAGING=1` shows sign-up codes on screen.
- `functions/` handles sign-up with OTP, sessions, downloads, watchlists, activity tracking, and the CRM API (`/api/admin/*`, behind an access key).
- `schema.sql` is the D1 database schema.
