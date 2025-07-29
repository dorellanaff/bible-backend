#!/bin/sh
source .venv/bin/activate
python -u -m flask --app main run --port 5000 --debug
# python -u -m flask --app main run --debug