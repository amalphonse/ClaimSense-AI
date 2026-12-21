"""The policy-clause corpus the agents search. It holds clause wording only, never claim data."""
import json
from pathlib import Path

CLAUSE_FILE = Path(__file__).resolve().parent.parent / 'data' / 'generated' / 'policy_clauses.jsonl'

with open(CLAUSE_FILE, encoding='utf-8') as f:
    CLAUSES = [json.loads(line) for line in f]
