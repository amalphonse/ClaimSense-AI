#!/usr/bin/env python3
"""Write docs/m2/data-shapes.md from the contract models, so the two cannot drift apart."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from contracts.claims import ClaimRecord, VehicleHistoryEntry  # noqa: E402
from contracts.documents import DocumentContent, DocumentRecord  # noqa: E402
from contracts.policy import Clause, PolicyRecord  # noqa: E402

OUT = ROOT / 'docs' / 'm2' / 'data-shapes.md'
SECTIONS = [
    ('Claims', 'data/claimsense_claims.csv', [ClaimRecord, VehicleHistoryEntry]),
    ('Policies', 'data/claimsense_policies.csv, data/generated/policy_clauses.jsonl', [PolicyRecord, Clause]),
    ('Documents', 'data/claimsense_documents.csv, data/generated/documents.jsonl',
     [DocumentRecord, DocumentContent]),
]


def type_name(spec):
    if '$ref' in spec:
        return spec['$ref'].split('/')[-1]
    if 'anyOf' in spec:
        return ' or '.join(type_name(s) for s in spec['anyOf'])
    if spec.get('type') == 'array':
        return 'list of ' + type_name(spec['items'])
    return spec.get('format') or spec.get('type', 'any')


def constraints(spec):
    keys = [('pattern', 'pattern'), ('minimum', '>='), ('exclusiveMinimum', '>'), ('maximum', '<='),
            ('minLength', 'min length'), ('maxLength', 'max length')]
    found = []
    for part in [spec] + spec.get('anyOf', []):
        found += [f'{label} `{part[key]}`' for key, label in keys if key in part]
    if 'description' in spec:
        found.append(spec['description'])
    return ', '.join(found).replace('|', '\\|')


def render():
    lines = ['# Synthetic data shapes', '',
             'Generated from `contracts/` by `scripts/export_data_shapes.py`. Do not edit by hand.', '',
             'All data is synthetic. Money is in whole US dollars. Unknown fields are rejected.', '']
    for title, source, models in SECTIONS:
        lines += [f'## {title}', '', f'Source: `{source}`', '']
        enums = {}
        for model in models:
            schema = model.model_json_schema()
            for name, definition in schema.get('$defs', {}).items():
                if 'enum' in definition:
                    enums[name] = definition['enum']
            lines += [f'### {model.__name__}', '', '| Field | Type | Required | Constraints |', '|---|---|---|---|']
            for field, spec in schema['properties'].items():
                required = 'yes' if field in schema.get('required', []) else 'no'
                lines.append(f'| `{field}` | {type_name(spec)} | {required} | {constraints(spec)} |')
            lines.append('')
        for name, values in sorted(enums.items()):
            lines.append(f'- **{name}:** ' + ', '.join(f'`{v}`' for v in values))
        lines.append('')
    return '\n'.join(lines).rstrip() + '\n'


if __name__ == '__main__':
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(render(), encoding='utf-8')
    print(f'wrote {OUT.relative_to(ROOT)}')
