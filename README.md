# Multi-Agent Application — Calculator Agent

Calculator Agent (Claude tool-use) backed by an independent Calculator
microservice. See `/docs` for full documentation (added in a follow-up commit).

Quick start:
```bash
pip install -r requirements.txt
cp .env.example .env   # set ANTHROPIC_API_KEY
./scripts/run_calculator_service.sh
python -m src.main "What is 12 times 7?"
pytest tests/ -v
```
