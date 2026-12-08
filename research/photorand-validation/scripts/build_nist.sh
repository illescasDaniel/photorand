#!/usr/bin/env bash
# Optional pinned, local-only build. Never use make clean (upstream uses rm).
set -euo pipefail
research_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export TMPDIR="$research_root/tmp"
mkdir -p "$TMPDIR" "$research_root/cache"
cd "$research_root/cache"
if [[ ! -d libdivsufsort/.git ]]; then git clone https://github.com/y-256/libdivsufsort.git; fi
if [[ ! -d jsoncpp/.git ]]; then git clone https://github.com/open-source-parsers/jsoncpp.git; fi
if [[ ! -d SP800-90B_EntropyAssessment/.git ]]; then git clone https://github.com/usnistgov/SP800-90B_EntropyAssessment.git; fi
git -C libdivsufsort checkout --detach 5f60d6f026c30fb4ac296f696b3c8b0eb71bd428
git -C jsoncpp checkout --detach 93acc7b155048f1a66c43235cc205519f1e7a6ea
git -C SP800-90B_EntropyAssessment checkout --detach 87c104d0ed4cbc96103e7b8b38d6f2c7e0a6b289
cmake -S libdivsufsort -B libdivsufsort-build -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$PWD/nist-deps" -DBUILD_DIVSUFSORT64=ON -DBUILD_SHARED_LIBS=OFF
cmake --build libdivsufsort-build --parallel 2
cmake --install libdivsufsort-build
cmake -S jsoncpp -B jsoncpp-build -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$PWD/nist-deps" -DBUILD_SHARED_LIBS=OFF -DJSONCPP_WITH_TESTS=OFF -DJSONCPP_WITH_POST_BUILD_UNITTEST=OFF
cmake --build jsoncpp-build --parallel 2
cmake --install jsoncpp-build
make -C SP800-90B_EntropyAssessment/cpp -j2 all \
  CXXFLAGS="-std=c++11 -fopenmp -O2 -ffloat-store -I$PWD/nist-deps/include" \
  LIB="-lbz2 -lpthread -L$PWD/nist-deps/lib -ldivsufsort -ldivsufsort64" \
  SHARED_LIB="-L$PWD/nist-deps/lib -ljsoncpp -lcrypto"
