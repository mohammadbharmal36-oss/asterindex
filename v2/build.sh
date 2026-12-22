#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
g++ -std=c++17 -O2 -fPIC -shared -Iinclude v2/core.cpp src/processor/TextProcessor.cpp src/index/InvertedIndex.cpp src/ranking/*.cpp src/common/Document.cpp -o v2/core.so
mkdir -p public/corpus
cp tools/corpus/*.html public/corpus/
python v2/models.py
