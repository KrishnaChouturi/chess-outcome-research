# Development validation

## Scope

This report covers the collection workflow and the 10 development records checked on December 29, 2026. It does not evaluate prediction accuracy. The development run is separate from the planned 100-game pilot and 5,000-game main sample.

## Windows run

| Item | Recorded value |
| --- | --- |
| Python | 3.12.10 |
| Operating system | Windows 11 |
| Packages | chess 1.11.2 and zstandard 0.23.0 |
| Engine | Stockfish 17.1 |
| Engine settings | One thread, 256 MB hash, 1,000,000-node search limit |
| Source | First 4 MiB of the June 2026 rated standard archive |
| Source records scanned | 212 |
| Accepted development records | 10 |
| Exclusions | 190 wrong time control, 7 ratings outside range, 5 without an eligible position |
| Engine wall time | 27.293 seconds |
| Total wall time | 32.32 seconds |

`check_setup.py` completed successfully before collection. The final collection summary recorded `status: complete` and 10 accepted games. All 20 retained accounts were distinct.

## Source and record checks

The review compared all 10 rows with the saved source PGNs. It checked game identity, ratings, result, time control, player-code mapping, calculated rating features, selected move, position FEN, and legal move history. Replaying the position-selection random stream with seed 2026 reproduced the saved selections.

The cached source excerpt matched the SHA-256 recorded at download. All 202 exclusion reasons were checked against that excerpt. A separate Stockfish 17.1 evaluation on Linux, using the same search settings and retained histories, reproduced all 10 centipawn scores from the Windows run.

The engine reported 1,000,079 to 1,000,652 nodes and depths of 21 to 25. The node search limit can be exceeded slightly before the engine stops. A fixed node budget does not require equal depth across different positions.

## Offline rule tests

The six tests in `test_research_rules.py` cover:

1. Nonoverlapping average-rating boundaries.
2. Rejection of truncated PGN movetext even when a result header is present.
3. Selection of a position with a later recorded move and retention of its earlier history.
4. Exclusion of tagged bots, duplicate game IDs, and repeated retained accounts.
5. Rating and time-control eligibility.
6. Conversion of engine scores to White's perspective.

Run them with `python -m unittest -v test_research_rules`. Their generated chess positions are test fixtures and are never research observations.

## Limits of this check

The first eligible games in a small archive excerpt are not a random sample of the month. The 10 records were distributed across average-rating groups as 1, 5, 2, 2, and 0 in ascending order. They included three White wins, four draws, and three Black wins. These counts describe development records only.

Timing from this run is an initial check on this computer. The balanced pilot will provide a more useful runtime estimate. No models have been trained, and no evidence of improvement from adding average rating has been produced.

The repository includes a reduced example CSV and a summary without the local executable path. The original run files, account mapping, and source archive remain local.
