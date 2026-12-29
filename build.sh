#!/bin/sh
# Rebuilds the whole site into ./site
cd "$(dirname "$0")"
mkdir -p site/assets && cp -R assets/. site/assets/
FILTER=b python3 export.py && python3 build_insights.py
