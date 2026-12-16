"""4つのミューテーションテストツールを、弱いテストと強いテストの両方に対して実行し、結果を比べる。

使い方:
    python scripts/benchmark.py            # 全ツール × 全テストスイート
    python scripts/benchmark.py mutmut     # ツールを絞る

ツールごとの設定ファイルやキャッシュが混ざらないよう、毎回一時ディレクトリに
src/ と pyproject.toml と対象のテスト（tests/weak か tests/strong）をコピーして実行する。
結果は results/results.json と results/results.md に書き出す。
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "results"
SUITES = ["weak", "strong"]
VENV_BIN = Path(sys.executable).parent


@dataclass
class Result:
    tool: str
    suite: str
    total: int
    killed: int
    survived: int
    other: int  # タイムアウト・エラーなど
    seconds: float

    @property
    def score(self) -> float:
        return self.killed / self.total * 100 if self.total else 0.0


def run(cmd: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PATH": f"{VENV_BIN}{os.pathsep}{os.environ['PATH']}"}
    return subprocess.run(cmd, cwd=cwd, shell=True, text=True, capture_output=True, env=env)


def prepare(suite: str) -> Path:
    work = Path(tempfile.mkdtemp(prefix=f"mt-{suite}-"))
    shutil.copytree(ROOT / "src", work / "src")
    shutil.copytree(ROOT / "tests" / suite, work / "tests")
    shutil.copy(ROOT / "pyproject.toml", work / "pyproject.toml")
    return work


# --- 各ツールの実行と結果の読み取り -------------------------------------------


def bench_mutmut(work: Path) -> tuple[int, int, int, int]:
    run("mutmut run", work)
    run("mutmut export-cicd-stats", work)
    s = json.loads((work / "mutants" / "mutmut-cicd-stats.json").read_text())
    other = s["total"] - s["killed"] - s["survived"]
    return s["total"], s["killed"], s["survived"], other


def bench_cosmic_ray(work: Path) -> tuple[int, int, int, int]:
    (work / "cosmic-ray.toml").write_text(
        "[cosmic-ray]\n"
        'module-path = "src/shop/pricing.py"\n'
        "timeout = 10.0\n"
        "excluded-modules = []\n"
        'test-command = "python -m pytest -q -x -p no:cacheprovider tests"\n'
        "[cosmic-ray.distributor]\n"
        'name = "local"\n'
    )
    run("cosmic-ray init cosmic-ray.toml session.sqlite", work)
    run("cosmic-ray exec cosmic-ray.toml session.sqlite", work)
    dump = run("cosmic-ray dump session.sqlite", work).stdout
    outcomes = [json.loads(line)[1]["test_outcome"] for line in dump.splitlines() if line.strip()]
    killed = outcomes.count("killed")
    survived = outcomes.count("survived")
    return len(outcomes), killed, survived, len(outcomes) - killed - survived


def bench_gremlins(work: Path) -> tuple[int, int, int, int]:
    run(
        "python -m pytest -q -p no:cacheprovider --gremlins --gremlin-targets=src/shop --gremlin-report=json",
        work,
    )
    data = json.loads((work / "coverage" / "gremlins" / "gremlins.json").read_text())
    s = data["summary"]
    killed, survived = s["zapped"], s["survived"]
    return s["total"], killed, survived, s["total"] - killed - survived


def bench_poodle(work: Path) -> tuple[int, int, int, int]:
    # 注意: pyproject の pythonpath=["src"] が効いたままだと、poodle が書き換えた
    # コピーではなく元のコードがimportされ、全ミュータントが「生存」になってしまう。
    # そのため -o pythonpath='{PYTHONPATH}' で上書きする。
    (work / "poodle.toml").write_text(
        "[poodle]\n"
        'source_folders = ["src"]\n'
        "runner_opts = {command_line = \"pytest -x --assert=plain -p no:cacheprovider "
        "-o pythonpath='{PYTHONPATH}' tests\"}\n"
    )
    run("poodle -c poodle.toml --json poodle.json -q", work)
    s = json.loads((work / "poodle.json").read_text())["summary"]
    other = s["timeout"] + s["errors"]
    return s["trials"], s["found"], s["not_found"], other


TOOLS = {
    "mutmut": bench_mutmut,
    "cosmic-ray": bench_cosmic_ray,
    "pytest-gremlins": bench_gremlins,
    "poodle": bench_poodle,
}


def version(pkg: str) -> str:
    from importlib.metadata import version as v

    return v(pkg)


def main() -> None:
    selected = sys.argv[1:] or list(TOOLS)
    results: list[Result] = []
    for tool in selected:
        for suite in SUITES:
            work = prepare(suite)
            start = time.perf_counter()
            total, killed, survived, other = TOOLS[tool](work)
            seconds = time.perf_counter() - start
            r = Result(tool, suite, total, killed, survived, other, round(seconds, 1))
            results.append(r)
            print(f"{tool:16} {suite:6} score={r.score:5.1f}% killed={killed}/{total} time={seconds:.1f}s")
            shutil.rmtree(work, ignore_errors=True)

    RESULTS_DIR.mkdir(exist_ok=True)
    meta = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "versions": {p: version(p) for p in ["pytest", "mutmut", "cosmic-ray", "pytest-gremlins", "poodle"]},
    }
    (RESULTS_DIR / "results.json").write_text(
        json.dumps({"meta": meta, "results": [asdict(r) | {"score": round(r.score, 1)} for r in results]},
                   ensure_ascii=False, indent=2) + "\n"
    )
    lines = [
        "| ツール | テスト | ミュータント数 | 検出 | 見逃し | その他 | スコア | 実行時間 |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in results:
        lines.append(
            f"| {r.tool} | {r.suite} | {r.total} | {r.killed} | {r.survived} | {r.other} "
            f"| {r.score:.1f}% | {r.seconds:.1f}秒 |"
        )
    (RESULTS_DIR / "results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
