# Research log

## December 29, 2026: First development run checked

I set up the collection project in PyCharm on Windows with Python 3.12.10 and Stockfish 17.1. The setup check passed. The collection script then retained 10 eligible development games from a 4 MiB excerpt of the June 2026 Lichess archive. Engine analysis took 27.293 seconds, and the complete run took 32.32 seconds.

The review checked all saved ratings, derived features, source results, selected positions, and move histories. All 20 retained accounts were distinct. Replaying the random position-selection sequence reproduced the saved selections. A separate Stockfish 17.1 run reproduced all 10 evaluation scores. The 202 exclusion reasons were checked against the cached archive excerpt.

The records were unbalanced across rating groups because the script accepted the first eligible games it encountered. I kept them separate from study data. The next planned milestone is a 100-game pilot with 20 games in each rating group. The pilot and the main sample have not started, and no prediction models have been trained.

The first repository snapshot includes the current scripts, setup instructions, method plan, codebook, offline tests, and selected development evidence. Later entries will be added when another significant stage is completed.
