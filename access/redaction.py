"""Read-only roles see claims with the policyholder's name and VINs masked."""


def _mask(value, replacements):
    if isinstance(value, str):
        for private, label in replacements:
            if private:
                value = value.replace(private, label)
        return value
    if isinstance(value, dict):
        return {k: _mask(v, replacements) for k, v in value.items()}
    if isinstance(value, list):
        return [_mask(v, replacements) for v in value]
    return value


def redact_file(file):
    policy, claim = file['policy'], file['claim']
    replacements = [(f"{policy['holder_first']} {policy['holder_last']}", '[POLICYHOLDER]'),
                    (policy['holder_last'], '[POLICYHOLDER]'), (policy['holder_first'], '[POLICYHOLDER]'),
                    (claim['vehicle_vin'], '[VIN]'), (policy['vehicle_vin'], '[VIN]')]
    return _mask(file, replacements)
