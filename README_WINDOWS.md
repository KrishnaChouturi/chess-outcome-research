# Chess research first run on Windows

The goal is to save ten real Lichess games with their ratings, results, selected positions, and Stockfish scores. Allow about 20 to 30 minutes for installation and setup. Actual engine time depends on your computer.

## 1 Open the project

1. Extract `Chess_Research_Starter.zip` using Windows **Extract All**.
2. In PyCharm, choose **Open** and select the extracted `Chess_Research_Starter` folder. You should see `check_setup.py`, `collect_first10.py`, `config.json`, and `requirements.txt` together.
3. Select or create a project virtual environment. Python **3.12** is the tested version. If PyCharm has no interpreter selected, use its interpreter setup to install/select Python 3.12.

## 2 Install the packages

Open the **Terminal** tab in PyCharm. The terminal should be in the folder containing `requirements.txt` and should use the project's virtual environment. Run:

```powershell
python -m pip install -r requirements.txt
```

The package called `chess` provides the `python-chess` library. `zstandard` reads the compressed source archive. The versions are pinned so we can record exactly what was used.

## 3 Add Stockfish 17.1

Use this official Windows download:

https://github.com/official-stockfish/Stockfish/releases/download/sf_17.1/stockfish-windows-x86-64.zip

Extract that ZIP into the project's **engine** folder. Keep the extracted files together. The setup checker searches the engine folder and its subfolders for the Stockfish `.exe`, so you do not need to rename it.

The package deliberately links to version 17.1, which is the version in the research plan. If you already have that version elsewhere, you can set `stockfish_path` in `config.json` to its executable, using forward slashes such as `C:/Chess/Stockfish/stockfish.exe`.

## 4 Run the setup check

Right-click **check_setup.py** and choose **Run**. It checks the packages, engine version, and engine communication. Its short starting-position test uses 10,000 nodes and does not produce a research record.

Success ends with:

```text
SETUP CHECK PASSED
```

If it fails, copy the text from the Run window. A message about missing packages usually means the Terminal and Run configuration are using different interpreters. Select the project's interpreter and install the requirements there.

## 5 Collect the first ten development records

Right-click **collect_first10.py** and choose **Run**.

It will:

* Download at most **4 MiB** from the start of the June 2026 archive and cache that excerpt.
* Read complete PGN records from the excerpt. An incomplete final game is rejected even when its header already lists a result.
* Check for rated standard games with `600+0`, both ratings between 1000 and 2499, no bot tags, and no repeated retained accounts or game IDs.
* Select one position immediately after Black's move 20 through 25, with a later recorded move, using a separate random stream seeded with 2026.
* Evaluate it from White's perspective with Stockfish 17.1, one thread, 256 MB hash, and a one million node search limit. Hash memory is cleared between positions. Only history through the selected position goes to the engine.
* Exclude games receiving mate scores and continue to the next candidate.
* Save accepted rows as they finish, with a fresh run folder for each attempt.

The console prints the path to the run folder. Open **records.csv** there. A successful run prints `Status: complete` and `Accepted games: 10`.

## What the files contain

| File | Purpose |
| --- | --- |
| `records.csv` | Ten development rows with ratings, differences, averages, results, position FEN, move history, scores, and engine timing |
| `run_summary.json` | Settings, actual engine version, software versions, source details, exclusions, and elapsed time |
| `exclusions.csv` | Why each rejected source game was excluded |
| `account_key.csv` | Separate mapping between player codes and source account names |
| `selected_source_games.pgn` | Existing moves and headers for checking the retained records against their source |
| `data/development_game_ids.txt` | Accumulated development game IDs to exclude when the research collection script is built |

CSV files use UTF-8 with a byte order mark so account text is easier to open in Excel. The files include real source records for internal checking. They are not anonymized publication files.

## How to interpret this first run

This is a **development smoke test**. It takes the first eligible games in a small archive excerpt. It is not a random sample of the month, is not balanced across rating groups, and does not count toward either the 100 game pilot or the 5,000 game main sample. Every output row is marked accordingly.

The next stage is a separate 100 game pilot, with 20 games in each rating group, followed by the full sampling procedure in the method. Main-sample selection must use the eligible pool and the recorded randomization procedure rather than the first games encountered in the archive.

Stockfish timings here are from your computer. Record the total engine time, accepted count, and any failures. Ten games provide an initial check; use the larger balanced pilot for the main runtime estimate.

If the script stops or fails, the rows already saved remain in that run's folder and the summary records the status. If the capped excerpt yields fewer than ten games, share the summary before changing the configuration. Do not silently relax eligibility criteria.

## Sources

* Lichess data and archive format: https://database.lichess.org/
* Stockfish 17.1 release: https://github.com/official-stockfish/Stockfish/releases/tag/sf_17.1
* python-chess PGN parsing: https://python-chess.readthedocs.io/en/stable/pgn.html
* python-chess engine API: https://python-chess.readthedocs.io/en/stable/engine.html
* PyCharm project setup: https://www.jetbrains.com/help/pycharm/creating-empty-project.html
