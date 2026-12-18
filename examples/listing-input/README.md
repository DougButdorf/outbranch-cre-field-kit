# Listing input check (older preview)

`qualify.py` checks whether listing rows are eligible to show for one territory, use and date. It checks listing eligibility, not service demand, and is kept as an example input workflow.

    python3 qualify.py example.json Demo office 2026-12-16
    python3 -m unittest -v test_qualify

Only rows with `active`, `authorized` and `identity_verified` all true, and `checked` at most 14 days old, qualify. The script does not establish rights or check live sources. Keep real data outside the repository.
