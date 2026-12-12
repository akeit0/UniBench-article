#!/bin/sh
set -eu
if [ "$#" -ne 3 ]; then
    echo "Usage: $0 PROJECT LABEL PLATFORM" >&2
    exit 2
fi
editor="${UNITY_EDITOR:-C:/Program Files/Unity/Hub/Editor/6000.3.28f1/Editor/Unity.exe}"
out="$PWD/artifacts"
mkdir -p "$out"
exec "$editor" -batchmode -projectPath "$1" -runTests -testPlatform "$3" \
    -testResults "$out/$2-TestResults.xml" -perfTestResults "$out/$2-PerformanceTestResults.json" \
    -logFile "$out/$2.log"
