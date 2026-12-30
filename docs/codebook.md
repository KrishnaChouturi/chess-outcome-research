# Data codebook

The current collection script writes one row per retained development game to `records.csv`. Its fields are defined below. The planned research stages have not yet produced data.

| Field | Format | Meaning and rule |
| --- | --- | --- |
| `study_id` | Text | Local row label, such as DEV001 |
| `mode` | Text | Current value is `development_smoke_test_excluded_from_research_sample` |
| `game_id` | Text | Eight-character Lichess source-game ID |
| `white_player_code` | Text | Local code for White, linked to the separate account key |
| `black_player_code` | Text | Local code for Black, linked to the separate account key |
| `white_rating` | Integer | White's rating recorded in the game header, at least 1000 and below 2500 |
| `black_rating` | Integer | Black's rating recorded in the game header, using the same bounds |
| `rating_difference` | Integer | White's rating minus Black's rating |
| `average_rating` | Number | Sum of the two ratings divided by two |
| `rating_tier` | Text | Average-rating group with an inclusive lower and exclusive upper boundary |
| `time_control` | Text | `600+0`, meaning 10 minutes per player with no increment |
| `selected_move` | Integer | Black's completed move number, from 20 through 25 |
| `fen` | Text | Full FEN of the selected position, with White to move |
| `moves_to_position_uci` | Text | Space-separated UCI moves from the starting position through the selected position |
| `evaluation_cp_white` | Integer | Fresh Stockfish score in centipawns, positive for White's advantage and negative for Black's |
| `evaluation_x_average_rating` | Number | Engine evaluation multiplied by average rating, the planned interaction feature |
| `result` | Text | PGN result: `1-0`, `1/2-1/2`, or `0-1` |
| `outcome` | Text | `white_win`, `draw`, or `black_win`, corresponding to the PGN result |
| `engine_nodes` | Integer | Actual nodes reported by the engine |
| `engine_depth` | Integer | Search depth reported by the engine, which can vary under the node budget |
| `engine_reported_seconds` | Number | Search time reported by the engine |
| `engine_wall_seconds` | Number | Elapsed time measured around the engine analysis call |

## Companion files

`run_summary.json` records the run mode and status, software versions, engine configuration, source URL and excerpt hash, accepted IDs, exclusion counts, and elapsed time. `exclusions.csv` records the source record number, source link, and exclusion reason. `account_key.csv` links player codes to original account names. `selected_source_games.pgn` preserves the accepted games for source checks.

Those original files remain local under ignored run folders. `examples/development_records.csv` retains the measured and calculated fields listed in its header, while omitting game IDs, player codes, FENs, and move histories. `results/development_check.json` is a selected summary of the verified Windows run. Neither file forms part of the future research sample.
