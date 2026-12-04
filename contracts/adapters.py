"""Turn the example CSV rows (all strings, Yes/No, N/A) into contract records."""
from contracts.claims import ClaimRecord
from contracts.documents import DocumentRecord
from contracts.policy import PolicyRecord

YES_NO = {'Yes': True, 'No': False}


def claim_from_row(row):
    return ClaimRecord(**{**row,
                          'injuries_reported': YES_NO[row['injuries_reported']],
                          'police_report_filed': YES_NO[row['police_report_filed']]})


def policy_from_row(row):
    def deductible(name):
        return None if row[name] == 'N/A' else row[name]
    return PolicyRecord(**{**row,
                           'collision_coverage': YES_NO[row['collision_coverage']],
                           'comprehensive_coverage': YES_NO[row['comprehensive_coverage']],
                           'collision_deductible_usd': deductible('collision_deductible_usd'),
                           'comprehensive_deductible_usd': deductible('comprehensive_deductible_usd')})


def document_from_row(row):
    return DocumentRecord(**row)
