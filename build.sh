#!/bin/sh
# Rebuilds the whole site into ./site
cd "$(dirname "$0")"
mkdir -p site/assets && cp -R assets/. site/assets/
python3 export.py && python3 build_insights.py && python3 build_faq.py && python3 build_tracker.py
cp src/_redirects site/_redirects
