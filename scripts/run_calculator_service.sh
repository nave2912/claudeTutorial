#!/usr/bin/env bash
# Starts the Calculator tool as a standalone microservice.
# Run this in its own terminal before starting the agent.
set -euo pipefail
cd "$(dirname "$0")/.."
uvicorn src.tools.calculator.service:app --host 127.0.0.1 --port 8001 --reload
