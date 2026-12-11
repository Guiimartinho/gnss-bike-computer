# Linux verification of the host tests: sanitizers, Valgrind, coverage and
# cppcheck. The image is built on the lab's Linux server, never on the
# owner's Windows machine; tools/fw/container/remote_check.sh builds it
# when it is missing and runs check.sh inside the container.
FROM ubuntu:24.04

ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        build-essential cmake ninja-build git ca-certificates \
        python3 cppcheck valgrind gcovr \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /work
