# The two scoring cutoffs in the 2021 Cloud track

On 12 July 2021 the [organisers](https://satcompetition.github.io/2021/) reported that scoring at 5,000 seconds had been corrected to the announced 1,000 seconds. Page 15 of the [original slides](https://satcompetition.github.io/2021/slides/ISC2021.pdf) and [corrected slides](https://satcompetition.github.io/2021/slides/ISC2021-fixed.pdf) gives the change in third place. See also the [corrected results](https://satcompetition.github.io/2021/results.html) and [official downloads](https://satcompetition.github.io/2021/downloads.html).

Use the standard-library command `python -B experiments/cloud_correction.py`. Input `data/raw/sc2021/r_cloud.csv` is the [organisers' file](https://satcompetition.github.io/2021/results/r_cloud.csv), with SHA-256 49669cc03f4feda46cf4a13b610154d3bab6835ca72464c5ff605dee381612e9. The results are stored in `results/cloud_correction.json`. Each record ID is twice the zero-based CSV data row plus 0 for slime or 1 for pmcompspsmpi. All calculations use integer centiseconds. For ranking we omit the non-competing mallobhc column. A virtual best solver is a reference.

## What can be observed

For each scoring limit h a tabulated numerical time t contributes t if t is at most h. A larger value, timeout or memout contributes 2h. The scores below are unrounded means over 400 instances. Different display conventions for rounded scores do not affect the order. The two official limits rescore the same record file. A timeout or memory exhaustion contains no latent solve time. This calculation makes no prediction about longer runs or a new execution environment.

| Limit (s) | SLIME mean | SLIME solves | PMCOMSPS-MPI mean | PMCOMSPS-MPI solves |
|---:|---:|---:|---:|---:|
| 1,000 | 914.114425 | 245 | 973.106650 | 230 |
| 5,000 | 3903.417425 | 250 | 3900.888300 | 254 |

The public table already contains the numerical times. With the complete file taken as given, the number of further disclosures required is zero. The analysis below is a mathematical sensitivity calculation for a partial copy of that file.

## Which late values are needed for a given claim?

Retain the two non-numeric statuses and all numerical entries through 1,000 seconds. Each of the 29 later numbers (five for SLIME, 24 for PMCOMSPS-MPI) may vary independently in [1000.01,5000]. This is a constructed information state. The 1,000-second order is fixed. At 5,000 the full aggregate lead of PMCOMSPS-MPI is 1,011.65 seconds. Its loss from an unpinned time t is t − 1000.01 for SLIME and 5000 − t for PMCOMSPS-MPI. The least loss for any k unpinned records is the sum of the k smallest losses.

With a strict one-second mean margin the available total slack is 611.65 seconds. The four smallest losses sum to 441.18 seconds and the five smallest to 721.15. Thus precisely 25 of the 29 times are necessary and sufficient. At zero margin the corresponding minimum is 24. The script checks each witness by recomputing scores at the worst endpoints.

For the existential claim with freely chosen limits, the same partial data already show that PMCOMSPS-MPI wins at 60 seconds by 2.081125 seconds per instance and SLIME at 1,000 by 58.992225. No late value is required. The fixed and free statements answer different questions. Only the first addresses those two particular limits. Proving a pairwise order alone does not certify the entire podium. No staff effort, per-record price, or new execution time is inferred.

This file concerns only 2021. No observations from a different year or the main tracks enter this calculation.
