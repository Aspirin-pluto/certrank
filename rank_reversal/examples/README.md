# Checking a reversal with a partial table

This directory works by itself with Python 3.10 or later. Run the following from this directory.

    python -B verify.py

The three lists refer to the same two columns of SAT Competition 2026. The checkpoint file fixes times through 60 seconds in microseconds, identifies final failures and labels every other success as late. It contains no exact late times. Each certificate lists additional solve times in seconds. The check uses the stated physical budgets, so no arithmetic on infinitesimals is needed. For each winner it charges every unlisted late success of that solver at its latest possible time, and every such success of the opponent at its earliest time. It compares exact rational costs to the strict margin.

Each JSON file is a separate disclosure. Check them separately against the same public information. Combining their listed times would change the question. The checker takes listed observations as given. It verifies the two wins only. The curator uses the full table to find the list and compute the quota lower bound. The field proves_optimality says whether this bound and the path length coincide. At 1.227 s this is false even though the independent exact calculation gives 257.

At 1.352 s the exchange path gives 258. The separately constructed off-path list has 257 entries. For compatibility, proves_optimality still describes the path. For this example list_size gives the actual length and list_matches_quota compares it with the supplied bound. The arithmetic and minimality argument using the full table is in verify_switch.py.

To reproduce from the complete data, run these commands in the parent directory and compare to the saved files.

    python -B experiments/release_checkpoint.py > public-copy.json
    python -B experiments/export_path.py 2026 9 10 1.220 > first-copy.json
    python -B experiments/export_path.py 2026 9 10 1.227 > second-copy.json
    python -B verify_switch.py --export third-copy.json
