#!/bin/sh
set -eu
cd "$(dirname "$0")"
"$(pkg-config --variable=libexecdir Qt6Core)/moc" bridge.cpp -o bridge.moc
g++ -fPIC -std=c++17 -O2 bridge.cpp -o panel.new $(pkg-config --cflags --libs Qt6Quick Qt6Qml)
mv panel.new panel
rm bridge.moc
