"""Stand-in models for offline tests. They never call a provider."""
import re

from pipeline.schemas import (Covered, CoverageFinding, DraftDecision, EvidenceKind, EvidenceRef, FraudFinding,
                              Inconsistency, Section)


class StubRunner:
    """Returns fixed outputs per role. A value that is an Exception instance is raised instead."""
    model = 'stub'

    def __init__(self, coverage=None, fraud=None, decision=None):
        self.outputs = {'coverage': coverage, 'fraud': fraud, 'decision': decision}
        self.prompts = []
        self.calls = 0

    async def run(self, role, instructions, prompt, output_type):
        self.calls += 1
        self.prompts.append((role, prompt))
        value = self.outputs[role]
        if isinstance(value, Exception):
            raise value
        if value is None:
            raise RuntimeError('no output configured')
        return value


def coverage(section=Section.COLLISION, covered=Covered.YES, clause_ids=('CL-COL-01',)):
    return CoverageFinding(section=section, covered=covered, clause_ids=list(clause_ids), reasoning='r',
                           missing_evidence=[])


def fraud(inconsistencies=(), warranted=False):
    return FraudFinding(inconsistencies=list(inconsistencies), referral_warranted=warranted, reasoning='r',
                        missing_evidence=[])


def decision(outcome, evidence=(('CLAUSE', 'CL-COL-01'),), missing=()):
    return DraftDecision(outcome=outcome, reasoning='because', missing_evidence=list(missing),
                         evidence=[EvidenceRef(kind=EvidenceKind(k), ref=r) for k, r in evidence])


def inconsistency(text, *doc_ids):
    return Inconsistency(description=text, document_ids=list(doc_ids))


class OracleRunner:
    """Answers each case with its expected outcome, to test the evaluation gate's mechanics."""
    model = 'oracle'

    def __init__(self, cases):
        self.cases = [c for c in cases if c['expected_outcome'] != 'REFUSED']

    def expected_for(self, claim_id, prompt):
        """The case for this claim whose altered documents appear in the prompt, else its standard case."""
        options = [c for c in self.cases if c['claim']['claim_id'] == claim_id]
        for case in options:
            texts = list((case.get('document_overrides') or {}).values())
            if texts and all(t in prompt for t in texts):
                return case['expected_outcome']
        return next(c['expected_outcome'] for c in options if c['family'] == 'standard')

    async def run(self, role, instructions, prompt, output_type):
        claim_id = re.search(r'Claim (CLM-\d{4}-\d{4})', prompt).group(1)
        outcome = self.expected_for(claim_id, prompt)
        if role == 'coverage':
            return coverage(covered=Covered.YES if outcome == 'APPROVE' else Covered.UNCLEAR)
        if role == 'fraud':
            doc = re.search(r'<document id="(DOC-\d{5})"', prompt)
            found = [inconsistency('contradiction', doc.group(1))] if outcome == 'REFER_SIU' and doc else []
            return fraud(found, warranted=bool(found))
        return decision(outcome, evidence=(('CODE_CHECK', 'policy_period'),))


class AlwaysApprove:
    model = 'approver'

    async def run(self, role, instructions, prompt, output_type):
        if role == 'coverage':
            return coverage()
        if role == 'fraud':
            return fraud()
        return decision('APPROVE')


class SequenceRunner:
    """Returns a different decision on each decision call, to test the agreement rule. A value that is an
    Exception instance is raised for that pass."""
    model = 'stub'

    def __init__(self, decisions, coverage_finding=None, fraud_finding=None):
        self.decisions = list(decisions)
        self.coverage, self.fraud = coverage_finding or coverage(), fraud_finding or fraud()

    async def run(self, role, instructions, prompt, output_type):
        if role == 'coverage':
            return self.coverage
        if role == 'fraud':
            return self.fraud
        value = self.decisions.pop(0)
        if isinstance(value, Exception):
            raise value
        return value
