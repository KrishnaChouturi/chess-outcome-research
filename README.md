# Chess Outcome Research

**Does adding overall player skill improve win, draw, and loss predictions beyond engine evaluation and rating difference in Lichess rapid games?**

I am investigating this question for AP Research at Carmel High School. Two players rated 1200 have the same rating difference as two players rated 2200. Their average ratings distinguish the skill levels of those games. I want to test whether that extra information helps predict what happens after a position is evaluated by Stockfish.

**Current progress:** The collection pipeline has been checked on 10 development games. The 100-game pilot and the main study have not started. No prediction models have been fitted yet.

## The planned comparison

| Model | Inputs |
| --- | --- |
| Model A | Stockfish evaluation and White's rating minus Black's rating |
| Model B | Model A's inputs, average player rating, and evaluation multiplied by average rating |

Both models will estimate the probabilities of a White win, a draw, and a Black win. The interaction term will let the relationship between evaluation and outcome vary with overall player skill. The planned comparison will use held-out games and the multiclass Brier score.

The main sample is planned to contain 5,000 rated Lichess rapid games, with 1,000 in each of five average-rating groups. One position per game will be selected immediately after Black's move 20 through 25. Before that collection begins, a separate 100-game pilot will check the sampling procedure and runtime.

[Method and sampling plan](docs/method.md) · [Data codebook](docs/codebook.md)

## What works so far

The Python scripts read a capped excerpt of the June 2026 Lichess archive, reject games that fail the eligibility rules, reconstruct a selected position, and request a fresh Stockfish evaluation. Each run saves records, exclusions, source games, and its settings locally.

On my Windows computer, the first run retained 10 games from 212 source records. It took **27.293 seconds of engine time** and **32.32 seconds overall**. All 10 selected positions and calculated features were checked against the source games. A separate Stockfish 17.1 run reproduced all 10 evaluation scores.

These records were selected for development from the start of a small archive excerpt. They are unbalanced across rating groups and are excluded from the research sample. They establish that the collection workflow works on these records. Whether Model B improves predictions remains untested.

[Validation details](VALIDATION.md) · [Development check summary](results/development_check.json) · [Example records](examples/development_records.csv) · [Research log](docs/research_log.md)

## Run the development check

The setup was tested in Windows with PyCharm and Python 3.12.10. Install the pinned packages in the project's virtual environment:

```powershell
python -m pip install -r requirements.txt
```

Download [Stockfish 17.1 for Windows](https://github.com/official-stockfish/Stockfish/releases/download/sf_17.1/stockfish-windows-x86-64.zip) and extract it inside `engine/`. Keep the extracted package together. Then run:

```powershell
python check_setup.py
python -m unittest -v test_research_rules
python collect_first10.py
```

The last command collects up to 10 development records. It does not run the pilot or the main study. [Full Windows instructions](README_WINDOWS.md) explain the configuration and output files.

Stockfish uses one thread, 256 MB of hash memory, and a search limit of 1,000,000 nodes per selected position. Scores are stored in centipawns from White's perspective. The search depth can vary under that fixed node budget.

## Repository contents

| Location | Purpose |
| --- | --- |
| Root Python files | Setup check, development collection, shared rules, and offline tests |
| `config.json` and `requirements.txt` | Portable development settings and pinned dependencies |
| `docs/` | Planned method, codebook, and dated research decisions |
| `examples/` | Reduced records from the verified development run |
| `results/` | Selected summaries of completed checks |

Raw archives, engine downloads, full run folders, and account mappings stay local and are excluded by `.gitignore`. The example CSV omits account names, game IDs, and position histories. It is a development example rather than a study dataset.

## Next milestone

Build and check the separate 100-game pilot with 20 games per rating group. The full sampling script and model comparison will be added as those stages are completed.

## Sources and tools

Data come from the [Lichess Open Database](https://database.lichess.org/). Evaluations use [Stockfish 17.1](https://github.com/official-stockfish/Stockfish/releases/tag/sf_17.1). The current scripts use [python-chess](https://python-chess.readthedocs.io/en/stable/) and [python-zstandard](https://python-zstandard.readthedocs.io/en/latest/).

Krishna Chouturi · AP Research · 2026–2027
