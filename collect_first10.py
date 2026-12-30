"""Collect ten real development records. These are excluded from study data."""

from __future__ import annotations

import csv
import json
import logging
import random
import time
import uuid
from collections import Counter
from datetime import datetime

try:
    import chess
    import chess.engine
    import chess.pgn
    import zstandard
    from research_core import (
        ROOT, MODE, FIELDS, choose_position, download_source_prefix,
        environment_record, inspect_game, load_config, open_engine,
        open_prefix_text, read_complete_game, utc_now,
    )
except ModuleNotFoundError as exc:
    print(f"Missing package: {exc.name}")
    print("In the PyCharm Terminal, run: python -m pip install -r requirements.txt")
    raise SystemExit(1)


def main():
    config = load_config()
    run_name = "development_" + datetime.now().strftime("%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:6]
    output = ROOT / "runs" / run_name
    output.mkdir(parents=True)
    summary = {
        "mode": MODE, "status": "running", "started_utc": utc_now(),
        "config": config, "environment": environment_record(),
        "sampling_rule": "first eligible games in a bounded archive prefix; not a random research sample",
        "scanned_games": 0, "accepted_games": 0, "excluded_by_reason": {},
    }
    rng = random.Random(config["position_seed"])
    used_ids, used_accounts = set(), set()
    player_codes = {}
    excluded = Counter()
    start = time.perf_counter()
    engine_seconds = 0.0
    logging.getLogger("chess.pgn").setLevel(logging.CRITICAL)
    print("DEVELOPMENT CHECK: these games are separate from the pilot and main sample.")
    print("Outputs:", output)
    try:
        with open_engine(config) as (engine, executable):
            summary["engine"] = {"path": str(executable), **engine.id}
            print("Engine:", engine.id.get("name"))
            print(f"Downloading or reusing a source excerpt capped at {config['source_prefix_mib']} MiB...")
            prefix, source_info = download_source_prefix(config)
            summary["source"] = source_info
            with (output / "records.csv").open("w", encoding="utf-8-sig", newline="") as records, \
                    (output / "account_key.csv").open("w", encoding="utf-8-sig", newline="") as accounts, \
                    (output / "exclusions.csv").open("w", encoding="utf-8-sig", newline="") as exclusions, \
                    (output / "selected_source_games.pgn").open("w", encoding="utf-8") as pgndata, \
                    open_prefix_text(prefix) as handle:
                writer = csv.DictWriter(records, fieldnames=FIELDS)
                writer.writeheader()
                account_writer = csv.writer(accounts)
                account_writer.writerow(["player_code", "source_account"])
                exclusion_writer = csv.writer(exclusions)
                exclusion_writer.writerow(["source_record", "source_site", "reason"])
                while summary["accepted_games"] < config["target_games"]:
                    if summary["scanned_games"] >= config["max_games_to_scan"]:
                        break
                    parsed = read_complete_game(handle)
                    if parsed is None:
                        break
                    game, movetext_result = parsed
                    summary["scanned_games"] += 1
                    try:
                        meta = inspect_game(game, movetext_result, used_ids, used_accounts)
                        selected_move, board = choose_position(game, rng)
                        engine.configure({"Clear Hash": None})
                        position_start = time.perf_counter()
                        info = engine.analyse(
                            board, chess.engine.Limit(nodes=config["nodes_per_position"]),
                            game=object(),
                        )
                        wall = time.perf_counter() - position_start
                        engine_seconds += wall
                        score = info["score"].pov(chess.WHITE)
                        if score.is_mate():
                            raise ValueError("mate_score")
                        cp = score.score()
                        if cp is None:
                            raise ValueError("missing_numeric_score")
                    except ValueError as exc:
                        reason = str(exc)
                        excluded[reason] += 1
                        exclusion_writer.writerow([
                            summary["scanned_games"], game.headers.get("Site", ""), reason
                        ])
                        exclusions.flush()
                        continue
                    for name in [meta["white"], meta["black"]]:
                        key = name.casefold()
                        if key not in player_codes:
                            player_codes[key] = f"P{len(player_codes) + 1:04d}"
                            account_writer.writerow([player_codes[key], name])
                    n = summary["accepted_games"] + 1
                    row = {
                        "study_id": f"DEV{n:03d}", "mode": MODE, "game_id": meta["game_id"],
                        "white_player_code": player_codes[meta["white"].casefold()],
                        "black_player_code": player_codes[meta["black"].casefold()],
                        **{key: meta[key] for key in [
                            "white_rating", "black_rating", "rating_difference",
                            "average_rating", "rating_tier", "result", "outcome",
                        ]},
                        "time_control": "600+0", "selected_move": selected_move,
                        "fen": board.fen(),
                        "moves_to_position_uci": " ".join(m.uci() for m in board.move_stack),
                        "evaluation_cp_white": cp,
                        "evaluation_x_average_rating": cp * meta["average_rating"],
                        "engine_nodes": info.get("nodes", ""),
                        "engine_depth": info.get("depth", ""),
                        "engine_reported_seconds": info.get("time", ""),
                        "engine_wall_seconds": round(wall, 6),
                    }
                    writer.writerow(row)
                    records.flush()
                    accounts.flush()
                    pgndata.write(game.accept(chess.pgn.StringExporter(
                        headers=True, variations=False, comments=False
                    )) + "\n\n")
                    pgndata.flush()
                    used_ids.add(meta["game_id"])
                    used_accounts.update([meta["white"].casefold(), meta["black"].casefold()])
                    summary["accepted_games"] = n
                    print(f"Saved {n}/{config['target_games']}: move {selected_move}, "
                          f"White score {cp} cp, {wall:.2f} engine seconds")
        summary["status"] = "complete" if summary["accepted_games"] == config["target_games"] else "incomplete"
    except KeyboardInterrupt:
        summary["status"] = "interrupted"
        print("Stopped. Rows already written remain in this run folder.")
    except Exception as exc:
        summary["status"] = "failed"
        summary["error"] = f"{type(exc).__name__}: {exc}"
        print("RUN FAILED:", summary["error"])
    finally:
        summary.update({
            "finished_utc": utc_now(), "wall_seconds": round(time.perf_counter() - start, 3),
            "engine_wall_seconds": round(engine_seconds, 3),
            "excluded_by_reason": dict(excluded),
            "accepted_game_ids": sorted(used_ids),
        })
        (output / "run_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        if used_ids:
            ledger = ROOT / "data" / "development_game_ids.txt"
            ledger.parent.mkdir(exist_ok=True)
            previous = set(ledger.read_text(encoding="utf-8").split()) if ledger.exists() else set()
            ledger.write_text("\n".join(sorted(previous | used_ids)) + "\n", encoding="utf-8")
    print("Status:", summary["status"])
    print("Accepted games:", summary["accepted_games"])
    print("Engine time:", summary["engine_wall_seconds"], "seconds")
    print("Open records.csv and run_summary.json in the output folder above.")
    if summary["status"] == "incomplete":
        print("The capped excerpt did not supply enough games. Send the Run output before changing settings.")
    return 0 if summary["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
