# Method and sampling plan

**Status:** This is the planned study design. Only the 10-game development collection and its checks have been completed. The pilot, formal sample selection, and model comparison remain upcoming work.

## Research question and approach

The study will test whether overall player skill improves win, draw, and loss predictions for Lichess rapid games beyond Stockfish evaluation and rating difference. It will follow a quantitative Create approach by building and comparing two prediction models.

Rating difference describes the relative ratings of the two players. Average rating describes their overall skill level. Model B will add average rating and its interaction with evaluation to the information available to Model A. Both models will use identical engine evaluations and be evaluated on the same held-out games.

## Planned sampling

The source is the June 2026 [Lichess rated standard archive](https://database.lichess.org/). Eligible games will use the normal starting position, have valid recorded moves and a completed result, and use a time control of 600 seconds per player with no increment. Both player ratings must be at least 1000 and below 2500. Games involving accounts marked BOT, duplicate games, and games reusing a retained account will be excluded.

Average rating will determine the five sampling groups:

| Group | Average-rating interval | Pilot target | Main-sample target |
| --- | --- | ---: | ---: |
| 1 | 1000 to below 1300 | 20 | 1,000 |
| 2 | 1300 to below 1600 | 20 | 1,000 |
| 3 | 1600 to below 1900 | 20 | 1,000 |
| 4 | 1900 to below 2200 | 20 | 1,000 |
| 5 | 2200 to below 2500 | 20 | 1,000 |

The full sampler still needs to be implemented. The plan calls for sorting eligible game IDs within each group, shuffling with seed 2026, and selecting across groups in successive rounds. Exclusions will be recorded and replaced from the relevant group's selection sequence. Development and pilot game IDs must be excluded from the main sample. The present `collect_first10.py` script uses the first eligible records in a small archive prefix and cannot implement this formal sampling plan.

## Position selection and engine evaluation

One position will be selected per game, immediately after Black's move 20 through 25, provided another recorded move follows it. White will therefore always be to move. A separate random stream seeded with 2026 will select among eligible positions. A game with no eligible position will be excluded.

Stockfish 17.1 will analyse the retained move history through the sampled position using one thread, 256 MB hash, and a 1,000,000-node search limit. Hash memory will be cleared between positions. Evaluations will be recorded in centipawns from White's perspective. Mate scores will be excluded rather than converted to invented centipawn values. Actual nodes, depth, and elapsed time will also be saved.

## Planned models and comparison

Multinomial logistic regression will estimate the probabilities of White winning, drawing, and Black winning. Model A will use engine evaluation and rating difference. Model B will add average rating and the product of average rating and engine evaluation.

With split seed 2027, the plan reserves 200 games from each group for testing and 800 for development, giving 1,000 held-out games and 4,000 development games. Feature standardisation will be fitted on development data and then applied unchanged to the test data. The planned modelling settings are L2 regularisation, C = 1.0, the lbfgs solver, tolerance 0.0001, and up to 2,000 iterations. Modelling dependencies will be pinned when that stage is implemented.

For each test game, the multiclass Brier score will sum squared differences between the three predicted probabilities and the one-hot observed outcome. The primary comparison will subtract Model A's mean score from Model B's. Negative differences will favour Model B.

A paired bootstrap with seed 2028 will resample the test games with replacement 2,000 times. Each resample will contain the same selected test rows for both models. The 2.5th and 97.5th percentiles of the resampled mean differences will define the planned 95% interval. This interval will describe test-sample uncertainty conditional on the fitted models. Variation from retraining on different development samples will remain outside its scope.

## Checks and design limits

Collection will retain source and exclusion records for local review, check completeness and derived features, and manually verify a random selection of 25 main-sample records against the original games. Scripts, settings, versions, and sampling decisions will be documented.

Equal sampling across rating groups will support comparisons between skill levels, but it will not reproduce the usual Lichess rating distribution. The result will apply to eligible games that reach the selected move window. Requiring a later recorded move excludes terminal sampled positions, not every game that eventually ends by resignation or time forfeiture. Remaining clock time and position complexity are not planned predictors. The comparison will test predictive usefulness and will not establish that skill causes a particular outcome.

The source consists of existing public records. Account names will be retained separately only for checking repeated players. Any school review requirements will be handled before formal collection. This repository makes no claim that an ethics review has already been completed.
