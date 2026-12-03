# Open discovery questions

Found in the example data.

| Finding | Claims | Question |
|---|---|---|
| Incident outside the policy period | CLM-2024-2530, CLM-2024-2822 | Both are marked Approved. Was cover extended, or were these paid in error? |
| Police report marked filed, none on file | CLM-2024-2238, CLM-2024-2384, CLM-2024-2457, CLM-2024-2530, CLM-2024-2749, CLM-2024-2822, CLM-2024-2968, CLM-2024-3041, CLM-2024-3114, CLM-2024-3187 | Where are the reports held? |
| Medical report on file, injury marked No | CLM-2024-1873, CLM-2024-2092, CLM-2024-2238, CLM-2024-2311 | Are these precautionary checks, or is the flag wrong? |
| Several claims on one policy while prior_claims_12mo is mostly 0 | CLM-2024-1800, CLM-2024-1873, CLM-2024-1946, CLM-2024-2019, CLM-2024-2092, CLM-2024-2895, CLM-2024-2968, CLM-2024-3041, CLM-2024-3114, CLM-2024-3187 | What does the field count? |
| Carjacking and barrier crash on one vehicle | CLM-2024-2968, CLM-2024-1873 | The crash falls on the day the stolen car was to be recovered. Which record is right? |
| Badly damaged vehicle in a later minor claim | CLM-2024-1946 then 3041; CLM-2024-3187 then 2092 | Was the vehicle repaired in time, or is a record wrong? |
| Documents awaiting OCR | 10 documents | How long does OCR take, and should a decision wait? |
| claim_status values | all claims | No Denied status exists. We do not use status as the gold label; is that right? |
| Rental receipts | several claims | No rental cover appears in the policy data. Is rental reimbursable? |
| Evaluation hold-out | all claims | All 20 claims are in the eval set. Which unseen claims will test generalisation? |
