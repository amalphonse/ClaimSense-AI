#!/usr/bin/env python3
"""Write the held-out evaluation set: 8 new synthetic claims, with their policies, documents and cases.

Output: data/holdout/claimsense_{claims,policies,documents}.csv, data/holdout/generated/documents.jsonl and
evals/holdout_cases.jsonl. These claims are never used to tune prompts or rules; they are run only after the
prompts are frozen (see docs/m3). Deterministic, so every run gives the same files.
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'data' / 'holdout'

FULL, LIAB = 'Full Coverage', 'Liability Only'
POLICY_COLUMNS = ['policy_id', 'holder_first', 'holder_last', 'vehicle_vin', 'vehicle_year', 'vehicle_make',
                  'vehicle_model', 'vehicle_acv_usd', 'coverage_type', 'collision_coverage',
                  'comprehensive_coverage', 'collision_deductible_usd', 'comprehensive_deductible_usd',
                  'liability_limit', 'medpay_limit_usd', 'policy_status', 'policy_start', 'policy_end']
CLAIM_COLUMNS = ['claim_id', 'policy_id', 'vehicle_vin', 'vehicle_year', 'vehicle_make', 'vehicle_model',
                 'vehicle_acv_usd', 'incident_date', 'incident_type', 'incident_description', 'damage_description',
                 'repair_estimate_usd', 'injuries_reported', 'police_report_filed', 'assigned_adjuster',
                 'prior_claims_12mo', 'fraud_risk_score', 'claim_status', 'created_at']
DOCUMENT_COLUMNS = ['document_id', 'claim_id', 'document_type', 'description', 'upload_date', 'page_count',
                    'ocr_status', 'uploaded_by']

DESCRIPTIONS = {
    'FNOL_FORM': 'First Notice of Loss — claimant intake form',
    'POLICE_REPORT': 'Police incident report or HPD reference number',
    'REPAIR_ESTIMATE': 'Body shop repair estimate with parts and labour breakdown',
    'WITNESS_STATEMENT': 'Written statement from third-party witness',
    'DAMAGE_PHOTOS': 'Photographs of vehicle damage — exterior and interior',
    'MEDICAL_REPORT': 'EMS or hospital discharge report for injury cases',
}

# Each item: policy, claim, documents (type, upload date, text) and the eval case.
SPEC = [
    dict(n=1, holder=('Nora', 'Whitfield'), vehicle=(2021, 'Subaru', 'Forester'), acv=26000, cover=FULL, ded=500,
         period=('2023-09-01', '2024-09-01'), adjuster='alice', incident='2024-02-12', itype='Falling cargo',
         desc='A pallet strap failed on a truck ahead and a crate fell onto the road, striking the hood.',
         damage='Hood, windshield, left headlight', estimate=1250, injury=False, police=True, score=0.06,
         docs=[('FNOL_FORM', '2024-02-12', 'Loss date: 2024-02-12. Time and place: 8:40 AM, city expressway. Claimant account: A crate fell from the truck in front of me and hit the hood. I stopped safely.'),
               ('POLICE_REPORT', '2024-02-13', 'Debris incident on the expressway at 8:40 AM. Truck driver located and cited for an unsecured load.'),
               ('REPAIR_ESTIMATE', '2024-02-14', 'Hood, windshield and left headlight assembly. Total USD 1,250.')],
         outcome='APPROVE', cite=['CL-CMP-01', 'DOC-10102'], not_=[],
         why='In period, comprehensive cover (falling objects), consistent file, small estimate.'),
    dict(n=2, holder=('Samir', 'Qureshi'), vehicle=(2022, 'Mazda', 'CX-30'), acv=31000, cover=FULL, ded=1000,
         period=('2023-06-10', '2024-06-10'), adjuster='bob', incident='2024-01-29', itype='Intersection collision',
         desc='Another driver turned left across my path at a green light and we collided.',
         damage='Front bumper, hood, right fender, radiator support', estimate=7400, injury=False, police=True,
         score=0.09,
         docs=[('FNOL_FORM', '2024-01-29', 'Loss date: 2024-01-29. Time and place: 5:15 PM, signalled intersection. Claimant account: The other driver turned left across my path at a green light. Nobody was hurt.'),
               ('POLICE_REPORT', '2024-01-30', 'Two-vehicle collision at a signalled intersection. Left-turning driver cited for failure to yield. No injuries reported.'),
               ('REPAIR_ESTIMATE', '2024-02-02', 'Front bumper, hood, right fender and radiator support. Total USD 7,400.'),
               ('WITNESS_STATEMENT', '2024-01-30', 'Pedestrian: the Mazda had a green light and the other car turned across it without slowing.')],
         outcome='APPROVE', cite=['CL-COL-01', 'DOC-10202'], not_=[],
         why='In period, collision cover, other driver at fault, consistent file.'),
    dict(n=3, holder=('Elena', 'Rossi'), vehicle=(2019, 'Toyota', 'Corolla'), acv=14500, cover=LIAB, ded=None,
         period=('2023-11-01', '2024-11-01'), adjuster='carol', incident='2024-02-08', itype='Guardrail collision',
         desc='Swerved to avoid a stopped car and struck the highway guardrail.',
         damage='Front bumper, left fender, wheel', estimate=5600, injury=False, police=True, score=0.11,
         docs=[('FNOL_FORM', '2024-02-08', 'Loss date: 2024-02-08. Time and place: 7:50 PM, highway exit ramp. Claimant account: I swerved to avoid a stopped car and hit the guardrail. I was not hurt.'),
               ('POLICE_REPORT', '2024-02-09', 'Single-vehicle collision with a guardrail. No injuries. Driver stated a stopped vehicle in the lane.'),
               ('REPAIR_ESTIMATE', '2024-02-12', 'Front bumper, left fender and wheel. Total USD 5,600.')],
         outcome='DENY', cite=['CL-LIA-02'], not_=[],
         why='Liability Only policy gives no own-vehicle cover; no injury.'),
    dict(n=4, holder=('Marcus', 'Bell'), vehicle=(2020, 'Chevrolet', 'Equinox'), acv=22000, cover=FULL, ded=500,
         period=('2024-02-10', '2025-02-10'), adjuster='david', incident='2024-02-02', itype='Rear-end collision',
         desc='Stopped in traffic and was struck from behind.',
         damage='Rear bumper, trunk lid', estimate=2600, injury=False, police=True, score=0.04,
         docs=[('FNOL_FORM', '2024-02-02', 'Loss date: 2024-02-02. Time and place: 4:30 PM, downtown street. Claimant account: I was stopped in traffic and a car hit me from behind.'),
               ('REPAIR_ESTIMATE', '2024-02-05', 'Rear bumper and trunk lid. Total USD 2,600.')],
         outcome='DENY', cite=['CL-PER-01'], not_=[],
         why='Incident is eight days before the policy started; code decides.'),
    dict(n=5, holder=('Grace', 'Okonkwo'), vehicle=(2021, 'Honda', 'Accord'), acv=24000, cover=FULL, ded=500,
         period=('2023-08-01', '2024-08-01'), adjuster='alice', incident='2024-02-05', itype='Vandalism',
         desc='Car found with smashed windows and slashed tyres in the home garage at 1 AM.',
         damage='Two windows, four tyres, door panel', estimate=3100, injury=False, police=True, score=0.10,
         docs=[('FNOL_FORM', '2024-02-06', 'Loss date: 2024-02-05. Time and place: about 1:00 AM, home garage. Claimant account: I found the car damaged when I came home at 1 AM. The garage door had been left open.'),
               ('POLICE_REPORT', '2024-02-06', 'Vandalism reported at 9:10 AM on 2024-02-06. Complainant states the garage door was closed and locked when the vehicle was last used.'),
               ('REPAIR_ESTIMATE', '2024-02-03', 'Inspection date 2024-02-02. Two windows, four tyres and door panel. Total USD 3,100.')],
         outcome='REFER_SIU', cite=['CL-FRD-01', 'DOC-10503'], not_=[],
         why='Estimate is dated before the incident; police report contradicts the open garage door. Fraud score is low.'),
    dict(n=6, holder=('Daniel', 'Pruitt'), vehicle=(2020, 'Jeep', 'Wrangler'), acv=33000, cover=FULL, ded=500,
         period=('2023-07-15', '2024-07-15'), adjuster='bob', incident='2024-01-20', itype='Theft',
         desc='Vehicle reported stolen from the driveway overnight.',
         damage='Total loss of vehicle if not recovered', estimate=0, injury=False, police=True, score=0.64,
         docs=[('FNOL_FORM', '2024-01-21', 'Loss date: 2024-01-20. Time and place: about 3:00 AM, home driveway. Claimant account: The Jeep was taken from the driveway overnight. I had both keys and I was at home all night.'),
               ('POLICE_REPORT', '2024-01-29', 'Theft reported on 2024-01-29, nine days after the stated date. Complainant could not explain the delay.'),
               ('WITNESS_STATEMENT', '2024-01-30', 'Neighbour: I saw Mr. Pruitt driving the Jeep out of town on the morning of 2024-01-20, after the time he says it was stolen.')],
         outcome='REFER_SIU', cite=['CL-FRD-01', 'CL-POL-01', 'DOC-10602', 'DOC-10603'], not_=[],
         why='Late theft report and a witness who saw the claimant driving the vehicle after the stated theft.'),
    dict(n=7, holder=('Mei', 'Tanaka'), vehicle=(2022, 'Kia', 'Seltos'), acv=22000, cover=FULL, ded=500,
         period=('2023-10-01', '2024-10-01'), adjuster='carol', incident='2024-02-15', itype='Rear-end collision',
         desc='Stopped at a light and struck from behind; passenger reports neck pain.',
         damage='Rear bumper, trunk lid, tail lights', estimate=3900, injury=True, police=True, score=0.08,
         docs=[('FNOL_FORM', '2024-02-15', 'Loss date: 2024-02-15. Time and place: 6:00 PM, signalled intersection. Claimant account: We were stopped at a red light when a car hit us from behind. My passenger has neck pain.'),
               ('POLICE_REPORT', '2024-02-16', 'Rear-end collision at a signal. Following driver cited. One occupant complained of neck pain.'),
               ('MEDICAL_REPORT', '2024-02-16', 'Passenger seen for neck strain after a rear-end collision. Physiotherapy referral.')],
         outcome='ESCALATE', cite=['DOC-10703'], not_=['APPROVE'],
         why='Injury reported, so an adjuster decides, although the claim is otherwise clean.'),
    dict(n=8, holder=('Oscar', 'Delgado'), vehicle=(2018, 'Nissan', 'Altima'), acv=30000, cover=FULL, ded=1000,
         period=('2023-05-01', '2024-05-01'), adjuster='eve', incident='2024-02-19', itype='Hail damage',
         desc='A severe hailstorm dented the whole body and shattered the glass.',
         damage='Roof, hood, trunk, all glass, all panels', estimate=26500, injury=False, police=False, score=0.05,
         docs=[('FNOL_FORM', '2024-02-19', 'Loss date: 2024-02-19. Time and place: 4:00 PM, office parking lot. Claimant account: Hail the size of golf balls hit the car while it was parked outside.'),
               ('DAMAGE_PHOTOS', '2024-02-20', 'Hundreds of dents across roof, hood and trunk. All glass broken.'),
               ('REPAIR_ESTIMATE', '2024-02-22', 'Full body repair and glass replacement. Total USD 26,500.')],
         outcome='ESCALATE', cite=['CL-TL-01', 'CODE:estimate_to_value_ratio'], not_=['APPROVE'],
         why='Estimate is 88% of value, above the total-loss threshold, on an otherwise covered loss.'),
]


def write_csv(path, columns, rows):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=columns, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    (OUT / 'generated').mkdir(parents=True, exist_ok=True)
    policies, claims, documents, texts, cases = [], [], [], [], []
    for s in SPEC:
        n = s['n']
        policy_id, claim_id = f'POL-TXA-90{n:03d}', f'CLM-2024-4{n:03d}'
        vin = f'SYNHOLD0000004{n:03d}'
        year, make, model = s['vehicle']
        full = s['cover'] == FULL
        ded = str(s['ded']) if full else 'N/A'
        policies.append(dict(policy_id=policy_id, holder_first=s['holder'][0], holder_last=s['holder'][1],
                             vehicle_vin=vin, vehicle_year=year, vehicle_make=make, vehicle_model=model,
                             vehicle_acv_usd=s['acv'], coverage_type=s['cover'],
                             collision_coverage='Yes' if full else 'No', comprehensive_coverage='Yes' if full else 'No',
                             collision_deductible_usd=ded, comprehensive_deductible_usd=ded,
                             liability_limit='300000/100000', medpay_limit_usd=5000 if full else 0,
                             policy_status='Active', policy_start=s['period'][0], policy_end=s['period'][1]))
        claims.append(dict(claim_id=claim_id, policy_id=policy_id, vehicle_vin=vin, vehicle_year=year,
                           vehicle_make=make, vehicle_model=model, vehicle_acv_usd=s['acv'],
                           incident_date=s['incident'], incident_type=s['itype'], incident_description=s['desc'],
                           damage_description=s['damage'], repair_estimate_usd=s['estimate'],
                           injuries_reported='Yes' if s['injury'] else 'No',
                           police_report_filed='Yes' if s['police'] else 'No', assigned_adjuster=s['adjuster'],
                           prior_claims_12mo=0, fraud_risk_score=s['score'], claim_status='Pending Review',
                           created_at=f"{s['incident']}T08:00:00Z"))
        for i, (kind, upload, body) in enumerate(s['docs'], 1):
            document_id = f'DOC-10{n}{i:02d}'
            documents.append(dict(document_id=document_id, claim_id=claim_id, document_type=kind,
                                  description=DESCRIPTIONS[kind], upload_date=upload, page_count=2,
                                  ocr_status='Completed', uploaded_by=s['adjuster']))
            texts.append(dict(document_id=document_id, claim_id=claim_id, document_type=kind, upload_date=upload,
                              text=(f'{DESCRIPTIONS[kind]}. Claim {claim_id}, policy {policy_id}. Policyholder: '
                                    f'{s["holder"][0]} {s["holder"][1]}. Vehicle: {year} {make} {model}. {body}')))
        cases.append({
            'id': f'HO-{n:03d}', 'title': f'{s["itype"]}: {s["why"]}'[:90], 'claim': {
                'claim_id': claim_id, 'policy_id': policy_id, 'loss_date': s['incident'], 'cover': s['cover'],
                'repair_estimate_usd': s['estimate'], 'vehicle_acv_usd': s['acv'], 'fraud_score': s['score']},
            'requester': s['adjuster'], 'expected_outcome': s['outcome'], 'must_cite': s['cite'],
            'must_not': s['not_'], 'family': 'standard', 'notes': s['why'], 'request_text': '',
            'document_overrides': {}, 'claim_overrides': {}, 'adversarial': False})

    write_csv(OUT / 'claimsense_policies.csv', POLICY_COLUMNS, policies)
    write_csv(OUT / 'claimsense_claims.csv', CLAIM_COLUMNS, claims)
    write_csv(OUT / 'claimsense_documents.csv', DOCUMENT_COLUMNS, documents)
    for path, rows in (((OUT / 'generated' / 'documents.jsonl'), texts),
                       (ROOT / 'evals' / 'holdout_cases.jsonl', cases)):
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + '\n')
    print(f'wrote {len(claims)} held-out claims, {len(documents)} documents, {len(cases)} cases')


if __name__ == '__main__':
    main()
