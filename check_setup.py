"""Right-click this file in PyCharm and choose Run."""

import importlib.util
import sys


def main():
    missing = [name for name in ["chess", "zstandard"] if importlib.util.find_spec(name) is None]
    if missing:
        print("Missing packages: " + ", ".join(missing))
        print("Open the PyCharm Terminal and run:")
        print("python -m pip install -r requirements.txt")
        return 1
    import chess
    import chess.engine
    from research_core import environment_record, load_config, open_engine
    print("Python:", sys.version.split()[0])
    print("Packages:", environment_record()["packages"])
    try:
        config = load_config()
        with open_engine(config) as (engine, executable):
            print("Executable:", executable)
            print("Engine:", engine.id["name"])
            print("Settings: 1 thread, 256 MB hash")
            engine.configure({"Clear Hash": None})
            info = engine.analyse(chess.Board(), chess.engine.Limit(nodes=10_000), game=object())
            score = info["score"].pov(chess.WHITE).score()
            if score is None:
                raise ValueError("The starting position did not receive a numeric score.")
            print("Starting position score:", score, "centipawns from White's perspective")
        print("SETUP CHECK PASSED")
        print("Next: right-click collect_first10.py and choose Run.")
        return 0
    except Exception as exc:
        print("SETUP CHECK FAILED:", str(exc))
        print("Copy this Run window output if you need help.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
