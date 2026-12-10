#!/usr/bin/env bash
# Linux verification of the host tests, inside the gnssbike-tests-claude
# container (started and fed by tools/fw/container/remote_check.sh):
#   asan      the host tests with AddressSanitizer and UndefinedBehaviorSanitizer
#   valgrind  the host tests under Valgrind memcheck: errors and leaks
#   coverage  line and branch coverage of zephyr_app/src and zephyr_app/modules
#   cppcheck  static analysis of the same code
# STEPS picks the steps (default: all of them, in this order). COV_FILTER and
# CPPCHECK_FILTER, regular expressions on the path, list the coverage and the
# cppcheck findings of the files they match.
set -uo pipefail

SRC=${SRC:-/work/src}
ZEPHYR_BASE=${ZEPHYR_BASE:-/work/zephyr}
BUILD_ROOT=${BUILD_ROOT:-/work/build}
STEPS=${STEPS:-asan valgrind coverage cppcheck}
TESTS=$SRC/zephyr_app/tests/host
HERE=$SRC/tools/fw/container
JOBS=$(nproc)
mkdir -p "$BUILD_ROOT"

build() { # <build dir> [cmake arguments...]
    local dir=$1
    shift
    if ! cmake -S "$TESTS" -B "$dir" -G Ninja -DCMAKE_BUILD_TYPE=Debug \
        -DCMAKE_C_COMPILER=gcc -DZEPHYR_BASE="$ZEPHYR_BASE" "$@" \
        > "$dir.configure.log" 2>&1; then
        tail -n 30 "$dir.configure.log"
        return 1
    fi
    if ! cmake --build "$dir" -j "$JOBS" > "$dir.build.log" 2>&1; then
        grep -E "error|warning" "$dir.build.log" | head -n 40
        return 1
    fi
}

run_ctest() { # <build dir>
    if ! ctest --test-dir "$1" -j "$JOBS" --output-on-failure > "$1.ctest.log" 2>&1; then
        grep -E "FAIL|Failed|runtime error|Sanitizer|ERROR" "$1.ctest.log" | head -n 40
        return 1
    fi
    grep -E "tests passed" "$1.ctest.log"
}

step_asan() {
    local b=$BUILD_ROOT/asan
    build "$b" -DCMAKE_C_FLAGS="-fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer" || return 1
    ASAN_OPTIONS=detect_leaks=1:abort_on_error=1:strict_string_checks=1 \
        UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1 \
        run_ctest "$b"
}

step_valgrind() {
    local b=$BUILD_ROOT/plain
    build "$b" || return 1
    run_ctest "$b" > /dev/null || return 1
    python3 "$HERE/valgrind_ctest.py" "$b" "$JOBS"
}

step_coverage() {
    local b=$BUILD_ROOT/cov
    rm -rf "$b" # old .gcda files would add up with this run
    build "$b" -DCMAKE_C_FLAGS="--coverage -O0" || return 1
    run_ctest "$b" > /dev/null || return 1
    # the compiler check of CMake also built with --coverage: not our code
    find "$b/CMakeFiles" -path "*CompilerId*" -name "*.gc*" -delete
    gcovr --root "$SRC" --object-directory "$b" \
        --filter "$SRC/zephyr_app/src/" --filter "$SRC/zephyr_app/modules/" \
        --json-summary "$BUILD_ROOT/coverage.json" --txt "$BUILD_ROOT/coverage.txt" \
        > /dev/null || return 1
    python3 "$HERE/coverage_summary.py" "$BUILD_ROOT/coverage.json" "${COV_FILTER:-}"
}

step_cppcheck() {
    local out=$BUILD_ROOT/cppcheck.txt
    (cd "$SRC" && cppcheck --enable=warning,style,performance,portability --std=c11 \
        --inline-suppr --quiet -j "$JOBS" \
        --suppress=missingIncludeSystem --suppress=missingInclude --suppress=unusedFunction \
        "-DDT_NODE_HAS_STATUS(n,s)=1" "-DDT_ALIAS(a)=a" \
        "-DDT_INST_FOREACH_STATUS_OKAY(x)=" "-DDT_FOREACH_STATUS_OKAY_VARGS(...)=" \
        "-DMODEM_UBX_MATCH_ARRAY_DEFINE(_name,...)=struct modem_ubx_match _name[] = {__VA_ARGS__}" \
        "-DMODEM_UBX_MATCH_DEFINE(c,i,h)={0}" -DCONFIG_GNSS_SATELLITES=1 \
        "-DBT_GATT_SERVICE_DEFINE(_name,...)=static const int _name = 0" \
        "-DBT_DATA_BYTES(_type,...)={0}" "-DLV_FONT_DECLARE(x)=" \
        -I zephyr_app/include -I zephyr_app/modules/gnss_drivers/include \
        --template='{file}:{line}: {severity} {id}: {message}' \
        zephyr_app/src zephyr_app/modules/gnss_drivers > "$out" 2>&1)
    echo "cppcheck: $(grep -c ': ' "$out") findings ($(cppcheck --version)), full list in $out"
    if [ -n "${CPPCHECK_FILTER:-}" ]; then
        grep -E "${CPPCHECK_FILTER}" "$out" | head -n 40
    fi
}

status=0
for step in $STEPS; do
    echo "==> $step"
    if ! "step_$step"; then
        echo "==> $step FAILED"
        status=1
    fi
done
[ "$status" -eq 0 ] && echo "==> all checks passed"
exit "$status"
