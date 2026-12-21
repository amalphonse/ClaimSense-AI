"""Facts about a claim file that code, not a model, decides (money and dates are never the model's job)."""
from typing import Optional

from contracts.decision import CodeFacts


def deductible_for(file, section):
    """The deductible for the policy section a finding names."""
    policy = file['policy']
    column = {'COLLISION': 'collision_deductible_usd', 'COMPREHENSIVE': 'comprehensive_deductible_usd'}.get(section)
    if column is None or policy[column] == 'N/A':
        return None
    return int(policy[column])


def indicative_amount(file, section):
    """Repair estimate less the deductible, never below zero. None when no deductible section applies."""
    deductible = deductible_for(file, section)
    if deductible is None:
        return None
    return max(int(file['claim']['repair_estimate_usd']) - deductible, 0)


def code_facts(file, section: Optional[str] = None):
    """Everything about a claim that code, not a model, decides."""
    facts = file['facts']
    return CodeFacts(
        in_policy_period=facts['in_period'],
        estimate_percent_of_value=facts['estimate_percent'],
        total_loss_threshold_met=facts['high_value'],
        injury_reported=file['claim']['injuries_reported'] == 'Yes',
        vehicle_history_flag=any(h['flagged'] for h in facts['history']),
        indicative_amount_usd=indicative_amount(file, section) if section else None)
