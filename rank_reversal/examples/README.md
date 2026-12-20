# Checking a reversal with a partial table

This directory works by itself with Python 3.10 or later. Run the following from this directory.

    python -B check_horizon.py
    python -B verify.py

## Horizon with a fixed final win

The first command checks configurations 6 and 14. The public checkpoint is Horizon_6_14_public.json. Each of the path and exact lists gives 274 times in integer microseconds. Both lists use the same two physical limits, 1305.449999 s and 5000 s. The smaller guaranteed leads are 2.019049985 s and 2.028149985 s per instance. The limiting values in the paper use the left limit at 1305.45 s. A strict claim at the limiting value would fail.

To check the minimum and the ceilings, run `python -B experiments/check_equal_length.py` from the parent directory. The program reads the 2026 score table, checks all single blocks and bounds every relevant combination of four counts. For the sole surviving split above the path threshold, it scores all 6,216 possible pairs. It also rules out 273 records at one second and verifies a 275-record witness at 2.02815 seconds. Use `--export` only to regenerate the three Horizon example files.

## Free with both time limits variable

The second command checks the Satsuma examples.

The three lists refer to the same two columns of SAT Competition 2026. The checkpoint file fixes times through 60 seconds in microseconds, identifies final failures and labels every other success as late. It contains no exact late times. Each certificate lists additional solve times in seconds. The check uses the stated physical budgets, so no arithmetic on infinitesimals is needed. For each winner it charges every unlisted late success of that solver at its latest possible time, and every such success of the opponent at its earliest time. It compares exact rational costs to the strict margin.

Each JSON file is a separate disclosure. Check them separately against the same public information. Combining their listed times would change the question. The checker takes listed observations as given. It verifies the two wins only. The curator uses the full table to find the list and compute the quota lower bound. The field proves_optimality says whether this bound and the path length coincide. At 1.227 s this is false even though the independent exact calculation gives 257.

At 1.352 s the exchange path gives 258. The separately constructed off-path list has 257 entries. For compatibility, proves_optimality still describes the path. For this example list_size gives the actual length and list_matches_quota compares it with the supplied bound. The arithmetic and minimality argument using the full table is in verify_switch.py.

To reproduce from the complete data, run these commands in the parent directory and compare to the saved files.

    python -B experiments/release_checkpoint.py > public-copy.json
    python -B experiments/export_path.py 2026 9 10 1.220 > first-copy.json
    python -B experiments/export_path.py 2026 9 10 1.227 > second-copy.json
    python -B verify_switch.py --export third-copy.json
