"""Compare the current compiler with v0.3 on identical offline contracts."""

import io
import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from timeit import Timer


ROOT = Path(__file__).resolve().parents[2]
BASELINE = "d9a29e11bdec226577b9e9df7fa107fbfba4b594"
ADDON = Path("addons/odoograph_capability_studio")
TESTS = Path("tests/compiler_core")
EXAMPLES = Path("specs/005-capability-compiler-v03/examples")
ROUNDS, REPEATS, WARMUP = 9, 200, 30


def measure():
    from compiler_core import compile_source, interpret
    from compiler_core.canonical import digest
    from test_compiler import SyntheticAdapter

    result = {}
    for path in sorted((ROOT / EXAMPLES).glob("*_source.json")):
        source = path.read_bytes()
        adapter = SyntheticAdapter()
        ir = compile_source(source, adapter)
        row = {"outputs": digest(interpret(source, ir, adapter)["outputs"])}
        for name, operation in (
            ("compile", lambda: compile_source(source, adapter)),
            ("interpret", lambda: interpret(source, ir, adapter)),
        ):
            timer = Timer(operation)
            timer.timeit(WARMUP)
            row[name] = timer.timeit(REPEATS) * 1_000_000 / REPEATS
        result[path.stem.removesuffix("_source")] = row
    print(json.dumps(result))


def compare():
    archive = subprocess.check_output(
        ["git", "archive", "--format=zip", BASELINE, str(ADDON.as_posix()), str(TESTS.as_posix()),
         str(EXAMPLES.as_posix())], cwd=ROOT,
    )
    with tempfile.TemporaryDirectory(prefix="odoograph-v03-benchmark-") as temporary:
        with zipfile.ZipFile(io.BytesIO(archive)) as files:
            files.extractall(temporary)
        variants = [("v0.3", Path(temporary)), ("v0.4", ROOT)]
        samples = {name: [] for name, _ in variants}
        for round_number in range(ROUNDS):
            order = variants if round_number % 2 == 0 else reversed(variants)
            for name, path in order:
                env = dict(os.environ, PYTHONPATH=os.pathsep.join(map(str, (path / ADDON, path / TESTS))),
                           PYTHONHASHSEED="0")
                samples[name].append(json.loads(subprocess.check_output(
                    [sys.executable, __file__, "--measure"], cwd=path, env=env,
                )))
    print(f"Python {platform.python_version()}, {platform.platform()}, {ROUNDS} batches of {REPEATS} per version")
    print("contract       phase       v0.3 us    v0.4 us     change")
    for contract in samples["v0.3"][0]:
        if len({item[contract]["outputs"] for batch in samples.values() for item in batch}) != 1:
            raise SystemExit(f"Outputs differ for {contract}")
        for phase in ("compile", "interpret"):
            old, new = (statistics.median(item[contract][phase] for item in samples[name])
                        for name, _ in variants)
            print(f"{contract:14} {phase:10} {old:9.1f} {new:10.1f} {(new / old - 1):+10.1%}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--measure"]:
        measure()
    else:
        compare()
