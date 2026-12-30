"""Shared rules for the first development check, not the main research sample."""

from __future__ import annotations

import hashlib
import io
import json
import platform
import random
import re
import sys
import urllib.request
from contextlib import contextmanager
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from urllib.parse import urlparse

import chess
import chess.engine
import chess.pgn
import zstandard

ROOT = Path(__file__).resolve().parent
SOURCE_URL = (
    "https://database.lichess.org/standard/"
    "lichess_db_standard_rated_2026-06.pgn.zst"
)
MODE = "development_smoke_test_excluded_from_research_sample"
FIELDS = [
    "study_id", "mode", "game_id", "white_player_code", "black_player_code",
    "white_rating", "black_rating", "rating_difference", "average_rating",
    "rating_tier", "time_control", "selected_move", "fen",
    "moves_to_position_uci", "evaluation_cp_white", "evaluation_x_average_rating",
    "result", "outcome", "engine_nodes", "engine_depth", "engine_reported_seconds",
    "engine_wall_seconds",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_config(path: Path | None = None) -> dict:
    with (path or ROOT / "config.json").open(encoding="utf-8-sig") as handle:
        config = json.load(handle)
    if not 1 <= int(config["target_games"]) <= 10:
        raise ValueError("This development script accepts 1 to 10 games only.")
    if not 1 <= int(config["source_prefix_mib"]) <= 32:
        raise ValueError("source_prefix_mib must be between 1 and 32.")
    if (config["threads"], config["hash_mb"], config["nodes_per_position"]) != (
        1, 256, 1_000_000
    ):
        raise ValueError("Keep the planned settings: 1 thread, 256 MB, 1000000 nodes.")
    return config


def resolve_engine(config: dict) -> Path:
    location = Path(config["stockfish_path"]).expanduser()
    if not location.is_absolute():
        location = ROOT / location
    if location.is_file():
        return location.resolve()
    if location.is_dir():
        candidates = sorted(
            p for p in location.rglob("*")
            if p.is_file() and p.suffix.lower() == ".exe"
            and "stockfish" in p.name.lower()
        )
        if len(candidates) == 1:
            return candidates[0].resolve()
        if len(candidates) > 1:
            raise ValueError(
                "More than one Stockfish executable was found. Set stockfish_path "
                "in config.json to the one you want, using forward slashes."
            )
    raise FileNotFoundError(
        "Stockfish was not found. Extract the Stockfish 17.1 Windows ZIP into "
        "the engine folder. See README_WINDOWS.md."
    )


@contextmanager
def open_engine(config: dict):
    executable = resolve_engine(config)
    engine = chess.engine.SimpleEngine.popen_uci(str(executable), timeout=120.0)
    try:
        name = engine.id.get("name", "")
        pattern = r"\bStockfish\s+" + re.escape(config["required_stockfish_version"]) + r"\b"
        if not re.search(pattern, name, re.I):
            raise ValueError(f"Expected Stockfish 17.1, but the engine reported {name!r}.")
        engine.configure({"Threads": config["threads"], "Hash": config["hash_mb"]})
        yield engine, executable
    finally:
        try:
            engine.quit()
        except (chess.engine.EngineError, TimeoutError):
            engine.close()


class CompleteGameBuilder(chess.pgn.GameBuilder):
    """Detect a movetext result, so a cut-off source tail is never accepted."""

    def __init__(self):
        super().__init__()
        self.movetext_result = None

    def visit_result(self, result):
        self.movetext_result = result
        super().visit_result(result)

    def result(self):
        return super().result(), self.movetext_result


def read_complete_game(handle):
    return chess.pgn.read_game(handle, Visitor=CompleteGameBuilder)


def rating_tier(average: float) -> str:
    for lower, upper in [(1000, 1300), (1300, 1600), (1600, 1900),
                         (1900, 2200), (2200, 2500)]:
        if lower <= average < upper:
            return f"{lower}_to_below_{upper}"
    raise ValueError("Average rating is outside the planned rating groups.")


def inspect_game(game, movetext_result, used_ids: set, used_accounts: set) -> dict:
    h = game.headers
    if movetext_result not in {"1-0", "0-1", "1/2-1/2"}:
        raise ValueError("incomplete_or_unfinished_movetext")
    if h.get("Result") != movetext_result:
        raise ValueError("result_header_mismatch")
    if game.errors:
        raise ValueError("pgn_parse_error")
    if h.get("Variant", "Standard").lower() != "standard":
        raise ValueError("nonstandard_variant")
    if not h.get("Event", "").lower().startswith("rated "):
        raise ValueError("not_identified_as_rated")
    if h.get("TimeControl") != "600+0":
        raise ValueError("wrong_time_control")
    if any(h.get(tag, "").upper() == "BOT" for tag in ["WhiteTitle", "BlackTitle"]):
        raise ValueError("bot_account")
    if h.get("FEN") or h.get("SetUp") == "1" or game.board().chess960:
        raise ValueError("custom_starting_position")
    try:
        white_rating, black_rating = int(h["WhiteElo"]), int(h["BlackElo"])
    except (KeyError, ValueError):
        raise ValueError("missing_or_invalid_rating") from None
    if not all(1000 <= r < 2500 for r in [white_rating, black_rating]):
        raise ValueError("rating_out_of_range")
    white, black = h.get("White", ""), h.get("Black", "")
    if white in {"", "?"} or black in {"", "?"}:
        raise ValueError("missing_account")
    accounts = {white.casefold(), black.casefold()}
    if len(accounts) != 2 or accounts & used_accounts:
        raise ValueError("reused_account")
    site = urlparse(h.get("Site", ""))
    if site.hostname not in {"lichess.org", "www.lichess.org"}:
        raise ValueError("missing_lichess_game_id")
    identifier = site.path.strip("/").split("/")[0]
    if not re.fullmatch(r"[A-Za-z0-9]{8}(?:[A-Za-z0-9]{4})?", identifier):
        raise ValueError("invalid_lichess_game_id")
    game_id = identifier[:8]
    if game_id in used_ids:
        raise ValueError("duplicate_game")
    average = (white_rating + black_rating) / 2
    return {
        "game_id": game_id, "white": white, "black": black,
        "white_rating": white_rating, "black_rating": black_rating,
        "rating_difference": white_rating - black_rating,
        "average_rating": average, "rating_tier": rating_tier(average),
        "result": movetext_result,
        "outcome": {"1-0": "white_win", "0-1": "black_win", "1/2-1/2": "draw"}[movetext_result],
    }


def choose_position(game, rng: random.Random):
    moves = list(game.mainline_moves())
    board = game.board()
    eligible = []
    for ply, move in enumerate(moves, 1):
        if not board.is_legal(move):
            raise ValueError("illegal_recorded_move")
        move_number, moving_color = board.fullmove_number, board.turn
        board.push(move)
        if moving_color == chess.BLACK and 20 <= move_number <= 25 and ply < len(moves):
            eligible.append((move_number, board.copy(stack=True)))
    if not eligible:
        raise ValueError("no_eligible_position")
    selected_move, selected_board = rng.choice(eligible)
    if selected_board.turn != chess.WHITE:
        raise ValueError("selected_position_not_white_to_move")
    return selected_move, selected_board


def download_source_prefix(config: dict) -> tuple[Path, dict]:
    """Read at most the configured byte cap, even if the server ignores Range."""
    limit = int(config["source_prefix_mib"]) * 1024 * 1024
    cache = ROOT / "data"
    cache.mkdir(exist_ok=True)
    path = cache / f"june_2026_first_{config['source_prefix_mib']}MiB.pgn.zst"
    metadata_path = path.with_suffix(path.suffix + ".json")
    if path.exists() and metadata_path.exists():
        old = json.loads(metadata_path.read_text(encoding="utf-8"))
        if (old.get("source_url") == SOURCE_URL and path.stat().st_size <= limit
                and old.get("bytes_saved") == path.stat().st_size
                and old.get("sha256") == hashlib.sha256(path.read_bytes()).hexdigest()):
            return path, old
    request = urllib.request.Request(SOURCE_URL, headers={
        "Range": f"bytes=0-{limit - 1}", "Accept-Encoding": "identity",
        "User-Agent": "ChessResearchDevelopmentCheck/0.1",
    })
    partial = path.with_suffix(path.suffix + ".part")
    with urllib.request.urlopen(request, timeout=30) as response, partial.open("wb") as out:
        content_range = response.headers.get("Content-Range", "")
        if response.status == 206 and not content_range.startswith("bytes 0-"):
            raise ValueError("The server returned a source range that did not start at byte 0.")
        remaining = limit
        while remaining:
            chunk = response.read(min(64 * 1024, remaining))
            if not chunk:
                break
            out.write(chunk)
            remaining -= len(chunk)
    if partial.stat().st_size == 0:
        raise ValueError("The source download was empty.")
    partial.replace(path)
    info = {
        "source_url": SOURCE_URL, "downloaded_utc": utc_now(),
        "bytes_saved": path.stat().st_size, "byte_cap": limit,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "partial_archive": True,
    }
    metadata_path.write_text(json.dumps(info, indent=2), encoding="utf-8")
    return path, info


@contextmanager
def open_prefix_text(path: Path):
    with path.open("rb") as source:
        reader = zstandard.ZstdDecompressor().stream_reader(source, read_across_frames=True)
        with io.TextIOWrapper(reader, encoding="utf-8-sig", errors="replace") as text:
            yield text


def environment_record() -> dict:
    return {
        "python": sys.version, "platform": platform.platform(),
        "packages": {name: version(name) for name in ["chess", "zstandard"]},
    }
