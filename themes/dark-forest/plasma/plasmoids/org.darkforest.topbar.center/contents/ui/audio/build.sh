#!/bin/sh
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 NeonMC23
set -eu

cd "$(dirname "$0")"

MOC="${MOC:-/usr/lib/qt6/moc}"

"$MOC" -I. -I/usr/include/qt6 -I/usr/include/qt6/QtCore -I/usr/include/qt6/QtQml \
    dfaudio_plugin.cpp -o dfaudio_plugin.moc
g++ -std=c++17 -O2 -fPIC -shared -I. \
    -Wall -Wextra \
    $(pkg-config --cflags Qt6Qml Qt6Core libpipewire-0.3) \
    dfaudio_plugin.cpp \
    -o libdfaudio.so \
    $(pkg-config --libs Qt6Qml Qt6Core libpipewire-0.3)
