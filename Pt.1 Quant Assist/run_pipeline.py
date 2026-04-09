import subprocess
import sys


def run_step(script: str) -> None:
    print(f"[RUN] {script}")
    result = subprocess.run([sys.executable, script], check=False)
    if result.returncode != 0:
        raise SystemExit(f"[FAIL] {script}")


def main() -> None:
    for script in [
        "data_fetch.py",
        "indicators.py",
        "strategy_signals.py",
        "backtest.py",
        "visualize.py",
    ]:
        run_step(script)


if __name__ == "__main__":
    main()
