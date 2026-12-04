#!/usr/bin/env python3
"""Generate the policy-clause corpus and document text that the example CSVs do not include.

Reads data/claimsense_{claims,policies,documents}.csv (never modified) and writes
data/generated/policy_clauses.jsonl and data/generated/documents.jsonl.
All text is synthetic. There is no randomness, so every run gives identical output.

Documents whose OCR status is "Pending" get no text: the pipeline cannot read them yet.
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'
OUT = DATA / 'generated'

FULL, LIAB = 'Full Coverage', 'Liability Only'

CLAUSES = [
    # clause_id, title, applies_to, wording
    ('CL-PER-01', 'Policy period', [FULL, LIAB],
     'We cover a loss only if it happens on or between the policy start date and the policy end date shown '
     'in the schedule.'),
    ('CL-LIA-01', 'Liability to others', [FULL, LIAB],
     'We pay for bodily injury and property damage to others for which an insured person is legally '
     'responsible, up to the liability limit shown in the schedule.'),
    ('CL-LIA-02', 'No own-damage cover on a liability-only policy', [LIAB],
     'A liability-only policy does not pay for loss of or damage to the insured vehicle, however caused, '
     'including where another party is at fault.'),
    ('CL-COL-01', 'Collision', [FULL],
     'We pay for direct damage to the insured vehicle caused by collision with another vehicle or object, '
     'or by overturning. This includes parked-vehicle strikes, hit-and-run, backing into an object and '
     'pothole impact.'),
    ('CL-CMP-01', 'Comprehensive (other than collision)', [FULL],
     'We pay for direct damage to or loss of the insured vehicle caused by theft, carjacking, vandalism, '
     'fire, hail, windstorm, flood, falling objects or contact with an animal.'),
    ('CL-DED-01', 'Deductible', [FULL],
     'Each collision or comprehensive payment is reduced by the matching deductible shown in the schedule.'),
    ('CL-TL-01', 'Total loss review', [FULL],
     'Where the repair estimate is 70% or more of the actual cash value of the vehicle, the claim goes to '
     'total loss review before any repair is authorised.'),
    ('CL-MED-01', 'Medical payments', [FULL],
     'We pay reasonable medical expenses for occupants of the insured vehicle injured in an accident, up to '
     'the medical payments limit shown in the schedule.'),
    ('CL-POL-01', 'Police reporting', [FULL, LIAB],
     'Theft and carjacking must be reported to the police promptly and the report reference given to us. '
     'For other losses a police report supports the claim but is not a condition of cover.'),
    ('CL-FRD-01', 'Accurate account and cooperation', [FULL, LIAB],
     'The insured must give a truthful and complete account of the loss and cooperate with our enquiries. '
     'Material inconsistencies may be referred for special investigation before a claim is settled.'),
]

# What the claimant reported on the First Notice of Loss: (time and place, account).
FNOL = {
    '1800': ('2:30 PM, grocery store parking lot, Houston', 'I was reversing out of my space when another car hit my rear. The other driver said it was their fault.'),
    '1873': ('2:14 AM, inbound freeway median, Houston', 'The car drifted into the median barrier. I was alone and driving home. The road was clear and dry. Nobody saw it.'),
    '1946': ('5:45 PM, signalled intersection, Houston', 'A driver ran the red light and hit my driver side at about 45 mph. Police attended.'),
    '2019': ('4:10 PM, home driveway', 'Hail about two inches across damaged the truck during a severe thunderstorm.'),
    '2092': ('7:20 AM, highway', 'I was struck from behind at highway speed. I pulled onto the shoulder safely.'),
    '2165': ('overnight, apartment complex lot', 'I found the parked truck damaged in the morning. I did not see the vehicle that hit it.'),
    '2238': ('6:50 PM at dusk, rural highway', 'A deer ran out and I hit it. I took photos at the scene.'),
    '2311': ('3:00 PM, low-lying street in a declared flood zone', 'Flash flood water rose over the hood and the engine stopped.'),
    '2384': ('between 9 AM and 5 PM, parking garage', 'I came back to find the paint keyed and both mirrors smashed. I asked the garage for surveillance footage.'),
    '2457': ('6:15 AM, iced overpass', 'I lost control on ice and the car rolled one and a half times.'),
    '2530': ('6:05 PM, employer parking garage', 'I backed into a concrete pillar while leaving work.'),
    '2603': ('overnight, street outside home', 'The car was stolen. I had both keys. A friend found it 72 hours later with the interior damaged. I have not made a police report.'),
    '2676': ('8:05 AM, I-10', 'Three cars collided in a chain. I was the second vehicle.'),
    '2749': ('12:30 PM, multi-lane road', 'The vehicle beside me merged without signalling and sideswiped me at about 45 mph.'),
    '2822': ('9:15 PM, city street', 'I hit a large pothole. A tyre blew out and the suspension was damaged.'),
    '2895': ('during a named storm, outside home', 'A large oak branch fell on my car.'),
    '2968': ('9:40 PM, outside a convenience store', 'A man with a gun forced me out and drove off in my car. He struck my wrist with the gun.'),
    '3041': ('1:20 PM, red light', 'It was a low-speed fender-bender. We both stayed at the scene.'),
    '3114': ('3:00 AM, shared garage', 'The car next to mine caught fire and the fire spread to my truck.'),
    '3187': ('10:30 PM, roadside', 'I ran into the back of a stopped trailer at low speed and the front went under it.'),
}

# Text for the other documents, keyed by (claim, document type).
BODY = {
    ('1800', 'WITNESS_STATEMENT'): 'I was the driver of the other car. I did not look properly and drove into the rear of the Camry as it reversed out. It was my fault.',
    ('1800', 'POLICE_REPORT'): 'Parking-lot collision at 2:30 PM. Other driver admitted fault at the scene. No injuries.',
    ('1800', 'REPAIR_ESTIMATE'): 'Rear bumper assembly, trunk lid and rear parking sensors. Total USD 3,200.',
    ('1800', 'DAMAGE_PHOTOS'): 'Eight photographs. Impact damage to rear bumper and trunk lid. Parking sensors dislodged.',
    ('1873', 'RENTAL_RECEIPT'): 'Replacement rental opened to the policyholder on 2024-01-21 at 2:10 PM, returned 2024-01-25.',
    ('1873', 'DAMAGE_PHOTOS'): 'Both driver-side doors and front quarter panel damaged, airbags deployed. Red paint transfer on the doors. No concrete scuffing visible.',
    ('1873', 'MEDICAL_REPORT'): 'Policyholder seen 2024-01-22 for a precautionary check. No injury found. Patient could not say what time the collision happened.',
    ('1946', 'MEDICAL_REPORT'): 'Brought in by EMS after side-impact collision. Rib fractures and left shoulder injury. Admitted overnight.',
    ('1946', 'WITNESS_STATEMENT'): 'I saw the other car go through the red light and hit the Civic on the driver side.',
    ('1946', 'POLICE_REPORT'): 'HPD attended a T-bone collision. The other driver ran the red light and was cited.',
    ('2019', 'POLICE_REPORT'): 'Weather damage reported. NOAA station records hail of about two inches that afternoon.',
    ('2019', 'RENTAL_RECEIPT'): 'Rental vehicle opened 2024-02-24 while the truck awaited inspection.',
    ('2019', 'WITNESS_STATEMENT'): 'Neighbour: very large hail fell for several minutes and the truck was parked in the open.',
    ('2092', 'MEDICAL_REPORT'): 'Precautionary examination after rear-end collision. No injury found. Discharged.',
    ('2092', 'POLICE_REPORT'): 'Rear-end collision on highway. Following driver cited for failure to control speed.',
    ('2092', 'RENTAL_RECEIPT'): 'Rental vehicle opened 2024-02-13 while the Model 3 awaited repair.',
    ('2165', 'WITNESS_STATEMENT'): 'Resident: I heard a bang in the lot late at night and saw tail lights leaving. I did not get a plate.',
    ('2165', 'REPAIR_ESTIMATE'): 'Driver door, rear quarter panel and mirror. Total USD 4,200.',
    ('2238', 'MEDICAL_REPORT'): 'Precautionary check after animal collision. No injury found.',
    ('2238', 'WITNESS_STATEMENT'): 'Passing driver: I stopped to help and saw a dead deer beside the damaged Subaru.',
    ('2238', 'DAMAGE_PHOTOS'): 'Hood, grille, radiator and left headlight damaged. Animal hair on the grille.',
    ('2311', 'MEDICAL_REPORT'): 'Checked after leaving a flooded vehicle. No injury found.',
    ('2311', 'RENTAL_RECEIPT'): 'Rental vehicle opened 2024-02-09 after the flood.',
    ('2311', 'REPAIR_ESTIMATE'): 'Engine hydrolocked, full interior and electrical systems. Total USD 18,500.',
    ('2384', 'DAMAGE_PHOTOS'): 'Deep key scratches on hood, roof and both doors. Both mirrors broken.',
    ('2457', 'MEDICAL_REPORT'): 'Brought in by EMS after rollover. Concussion and neck strain. Follow-up required.',
    ('2457', 'DAMAGE_PHOTOS'): 'Roof crushed, all airbags deployed, ice visible on the roadway.',
    ('2530', 'REPAIR_ESTIMATE'): 'Rear bumper, tailgate and tow hitch receiver. Total USD 2,800.',
    ('2603', 'DAMAGE_PHOTOS'): 'Doors and windows intact. Steering column cover removed with its fasteners set aside. Interior trim stripped.',
    ('2603', 'REPAIR_ESTIMATE'): 'Ignition, steering column and interior. No damage to locks or glass. Total USD 12,400.',
    ('2676', 'MEDICAL_REPORT'): 'Policyholder treated for whiplash and chest bruising from airbag after a multi-vehicle collision.',
    ('2676', 'WITNESS_STATEMENT'): 'Third-vehicle driver: traffic stopped suddenly, the Nissan hit the car ahead and I hit the Nissan.',
    ('2749', 'REPAIR_ESTIMATE'): 'Driver door, mirror and rear quarter panel. Total USD 5,200.',
    ('2749', 'RENTAL_RECEIPT'): 'Rental vehicle opened 2024-02-07 during repair.',
    ('2749', 'WITNESS_STATEMENT'): 'Following driver: the other car moved into the Ram without any signal.',
    ('2822', 'DAMAGE_PHOTOS'): 'Two damaged tyres, bent rim and lower control arm. Pothole photographed at the scene.',
    ('2895', 'REPAIR_ESTIMATE'): 'Roof, windshield and hood. Total USD 9,200.',
    ('2895', 'DAMAGE_PHOTOS'): 'Large oak branch resting on the roof. Windshield shattered, hood dented.',
    ('2968', 'MEDICAL_REPORT'): 'Seen 2024-01-20 for a sprained wrist. Patient states the injury came from a fall on stairs at home two days earlier.',
    ('3041', 'DAMAGE_PHOTOS'): 'Front bumper cover, hood latch and driver headlight damaged. Rest of the vehicle appears undamaged.',
    ('3041', 'REPAIR_ESTIMATE'): 'Front bumper cover, hood latch and driver headlight. Total USD 4,800.',
    ('3114', 'RENTAL_RECEIPT'): 'Rental vehicle opened 2024-02-02 after the fire.',
    ('3187', 'MEDICAL_REPORT'): 'Brought in by EMS after underride collision. Facial lacerations and wrist fracture.',
    ('3187', 'RENTAL_RECEIPT'): 'Rental vehicle opened 2024-01-19.',
}


def read_csv(name):
    with open(DATA / f'claimsense_{name}.csv', encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def document_text(doc, claim, policy):
    key = claim['claim_id'][-4:]
    kind = doc['document_type']
    if kind == 'FNOL_FORM':
        when_where, account = FNOL[key]
        body = f'Loss date: {claim["incident_date"]}. Time and place: {when_where}. Claimant account: {account}'
    else:
        body = BODY[(key, kind)]
    vehicle = f'{claim["vehicle_year"]} {claim["vehicle_make"]} {claim["vehicle_model"]}'
    return (f'{doc["description"]}. Claim {claim["claim_id"]}, policy {claim["policy_id"]}. '
            f'Policyholder: {policy["holder_first"]} {policy["holder_last"]}. Vehicle: {vehicle}. {body}')


def write_jsonl(path, rows):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')


def main():
    claims = {c['claim_id']: c for c in read_csv('claims')}
    policies = {p['policy_id']: p for p in read_csv('policies')}
    documents = read_csv('documents')

    clauses = [{'clause_id': i, 'title': t, 'applies_to': a, 'text': x} for i, t, a, x in CLAUSES]
    texts = []
    for doc in documents:
        if doc['ocr_status'] != 'Completed':
            continue
        claim = claims[doc['claim_id']]
        texts.append({'document_id': doc['document_id'], 'claim_id': doc['claim_id'],
                      'document_type': doc['document_type'], 'upload_date': doc['upload_date'],
                      'text': document_text(doc, claim, policies[claim['policy_id']])})

    OUT.mkdir(parents=True, exist_ok=True)
    write_jsonl(OUT / 'policy_clauses.jsonl', clauses)
    write_jsonl(OUT / 'documents.jsonl', texts)
    print(f'wrote {len(clauses)} clauses and {len(texts)} document texts to {OUT.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
