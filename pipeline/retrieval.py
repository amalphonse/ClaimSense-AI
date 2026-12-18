"""Clause retrieval: keyword scoring over the policy-clause corpus, filtered by cover type.

Deterministic, so the same claim always retrieves the same clauses. A coverage finding may cite only
the clause IDs returned here (ADR-006).
"""
import hashlib
import re

from app import repository as repo
from contracts.policy import Clause, ClauseSearchResponse

TOP_K = 8
STOP = {'the', 'a', 'an', 'and', 'or', 'of', 'to', 'in', 'on', 'at', 'by', 'for', 'is', 'was', 'were', 'it', 'my',
        'i', 'we', 'with', 'from', 'that', 'this', 'as', 'be', 'are', 'has', 'had', 'not', 'no', 'than'}


def tokens(text):
    words = re.findall(r'[a-z]+', text.lower())
    return {w[:-1] if w.endswith('s') and len(w) > 3 else w for w in words if w not in STOP}


def query_for(file):
    claim = file['claim']
    return ' '.join((claim['incident_type'], claim['incident_description'], claim['damage_description']))


def search(coverage_type, query, top_k=TOP_K):
    """Clauses that apply to the cover type, best keyword match first; ties keep corpus order."""
    wanted = tokens(query)
    scored = []
    for position, clause in enumerate(repo.CLAUSES):
        if coverage_type not in clause['applies_to']:
            continue
        overlap = len(wanted & tokens(clause['title'] + ' ' + clause['text']))
        scored.append((-overlap, position, clause))
    chosen = [clause for _, _, clause in sorted(scored)[:top_k]]
    retrieval_id = hashlib.sha256(('|'.join(c['clause_id'] for c in chosen) + '|' + query).encode()).hexdigest()[:12]
    return ClauseSearchResponse(retrieval_id=retrieval_id, clauses=[Clause(**c) for c in chosen])


FRAUD_QUERY = 'accurate truthful account cooperate inconsistencies misstatement special investigation police report'


def retrieve_for(file):
    """Clauses for the coverage question."""
    return search(file['policy']['coverage_type'], query_for(file))


def retrieve_for_fraud(file):
    """Clauses for reading the file for inconsistency and misstatement."""
    return search(file['policy']['coverage_type'], FRAUD_QUERY, top_k=3)


def merge(*responses):
    """One clause list, in first-seen order, without repeats."""
    seen, clauses = set(), []
    for response in responses:
        for clause in response.clauses:
            if clause.clause_id not in seen:
                seen.add(clause.clause_id)
                clauses.append(clause)
    return clauses
