"""Run every CTest test of a build directory under Valgrind memcheck.

Usage: valgrind_ctest.py <build dir> [jobs]

Prints the tests with memory errors, definite or indirect leaks, or a
failure, with the start of the Valgrind report, and a total. Exits 1 if
any test is in that list.
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

VALGRIND = [
    "valgrind", "--quiet", "--error-exitcode=99", "--leak-check=full",
    "--errors-for-leak-kinds=definite,indirect", "--track-origins=yes",
]


def ctest_tests(build_dir):
    out = subprocess.run(
        ["ctest", "--test-dir", build_dir, "--show-only=json-v1"],
        check=True, capture_output=True, text=True).stdout
    for test in json.loads(out)["tests"]:
        cwd = build_dir
        for prop in test.get("properties", []):
            if prop["name"] == "WORKING_DIRECTORY":
                cwd = prop["value"]
        yield test["name"], test["command"], cwd


def run(item):
    name, command, cwd = item
    result = subprocess.run(VALGRIND + command, cwd=cwd,
                            capture_output=True, text=True)
    return name, result.returncode, result.stderr


def main():
    build_dir = sys.argv[1]
    jobs = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    tests = list(ctest_tests(build_dir))
    bad = 0
    with ThreadPoolExecutor(jobs) as pool:
        for name, code, report in pool.map(run, tests):
            if code != 0:
                bad += 1
                print(f"valgrind: {name} exited with {code}")
                print("\n".join(report.splitlines()[:15]))
    print(f"valgrind: {len(tests)} tests, {bad} with errors")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
