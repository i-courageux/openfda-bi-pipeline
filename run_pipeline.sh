#!/bin/bash
cd "$(dirname "$0")"
source venv/bin/activate
python pipeline.py >> pipeline.log 2>&1
