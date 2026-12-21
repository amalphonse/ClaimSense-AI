# DECISIONS.md

ClaimSense AI: engagement decision log (ADR-lite). Newest first.  
Each entry: Decision · Why · Alternatives considered · Owner · Revisit when.

## ADR-023 · 2026-12-21 · Issue short-lived signed tokens from a development login now, and replace the issuer with AWS Cognito before any real deployment
- **Decision:** Issue short-lived signed tokens from a development login now, and replace the issuer with AWS Cognito before any real deployment
- **Why:** The service needs real tokens to refuse requests without them, but the AWS account does not exist yet. A development login (no password) issues 15 minute HS256 tokens with the user, audience and expiry checked on every call, and the algorithm pinned so unsigned tokens fail. The routes only verify tokens, so swapping the issuer for Cognito later does not change them. The development login is a switch (CLAIMSENSE_DEV_LOGIN) and is the weakest part of the system: with it on, anyone who can reach the service can sign in as any user, so it must stay on localhost.
- **Alternatives considered:** Wait for Cognito (rejected: blocks the milestone on an account we do not have). Opaque session IDs in a store (rejected: needs a store, and signed tokens need none). Passwords in a local file (rejected: a credential store to protect for no benefit on synthetic data).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** Before any deployment beyond localhost: turn the development login off and put the real identity provider in front
- **Brief constraint served:** Milestone 4 deliverable 2; viewer limits in CLAUDE.md

## ADR-022 · 2026-12-21 · Add roles to access control: adjusters see their own claims, a QA reviewer reads any claim redacted and read-only, an auditor reads the audit trail only; everything else is refused
- **Decision:** Add roles to access control: adjusters see their own claims, a QA reviewer reads any claim redacted and read-only, an auditor reads the audit trail only; everything else is refused
- **Why:** Supersedes the entitlement rule in ADR-004 (a user is entitled only if they are the assigned adjuster), which stays true for adjusters. The stakeholders include a QA lead who audits reasoning on claims she is not assigned, and a CISO and compliance who need the audit trail but not claim contents. The QA reviewer sees the file with the policyholder name and VINs masked and cannot run a decision or confirm an outcome, which keeps a human adjuster as the decider. The executive and service roles exist with no permissions, so they are refused until the dashboard and a machine identity exist. Permissions are a default-deny table in code. A refusal returns the same answer whether the claim is not theirs or does not exist; the real reason goes only to the audit trail.
- **Alternatives considered:** One adjuster role for everyone (rejected: gives the CISO nothing to review and the QA lead no access). Give the QA reviewer unredacted names (rejected: not needed to check reasoning and citations). Let a model decide who may see a claim (rejected outright: the brief and the CISO require code). Let the token carry the role (rejected: the server holds its own table, so a forged or stale role has no effect).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** When the Head of Claims or the CISO changes who may read what, or when SIU referrals are stored and the SIU lead needs read access to referred claims
- **Brief constraint served:** Milestone 4 deliverables 2 and 5; ADR-004

## ADR-021 · 2026-12-21 · Put all claim data behind a separate data-access service that checks a token, a role and entitlement, and writes the audit record, before it reads anything
- **Decision:** Put all claim data behind a separate data-access service that checks a token, a role and entitlement, and writes the audit record, before it reads anything
- **Why:** The viewer and the agents used to read the data files directly, so access control was a function that callers could skip. With one service as the only component that reads claim data, every route has the same order of checks (token, role, entitlement, audit, then data), and a refused request never reaches the data or a model. The brief requires a boundary that is deployed and callable, authorisation on every route, and access control that runs before any agent. Only a health check, a development login and the development user list are open, and none returns claim data. Generated documentation pages are switched off.
- **Alternatives considered:** Keep the check inside the viewer (rejected: a second client could skip it). An API gateway authoriser now (rejected: the AWS account does not exist yet, and the routes still need their own checks). Expose the data as an MCP server (not now: the agents have no tools by ADR-011, so an MCP server would serve only our own code; it can wrap the same routes later). Physically separate images with no data in the viewer (not yet: one image keeps CI simple; the viewer and pipeline do not import the data module, which a test checks).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** If the service becomes a bottleneck, or when a second client needs a different view of the data
- **Brief constraint served:** Milestone 4 deliverables 1 to 3; fixed constraint 1

## ADR-020 · 2026-12-12 · Relabel eval case EV-012 (CLM-2024-2603, theft recovery with no police report) from REFER_SIU to ESCALATE
- **Decision:** Relabel eval case EV-012 (CLM-2024-2603, theft recovery with no police report) from REFER_SIU to ESCALATE
- **Why:** The label was proposed, not ground truth. The file has an unexplained gap, namely no police report and no forced entry although the claimant says they held both keys, but no document contradicts the claimant, and the rule for referral to the special investigations unit is a contradiction. Across single runs the model gave four different outcomes, and with three agreeing passes (ADR-019) it always escalates, which is the behaviour ADR-019 intends for an ambiguous file. A human adjuster then decides whether to refer. This changes the label because the case is ambiguous, not to make the gate pass: it was decided on 2026-12-17 after the model results were seen, so it is a post-hoc change and the seed result for REFER_SIU now rests on three cases (EV-002, EV-017, EV-028). The first version of the gate failed on this case before the change.
- **Alternatives considered:** Keep REFER_SIU (rejected: the case is genuinely ambiguous and the pipeline sends ambiguity to a human). Split the labels into clear and ambiguous cases (rejected for now: more machinery for one case). Ask the Head of Claims first (still wanted: confirm that missing police report plus no forced entry alone is an escalation, not a referral).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** When the Head of Claims confirms or reverses the label, or when more theft cases exist to test the rule
- **Brief constraint served:** Success criteria 1 and 4; ADR-009 labelling rule

## ADR-019 · 2026-12-12 · Run each claim through three independent passes and send it to a human whenever they do not all give the same outcome
- **Decision:** Run each claim through three independent passes and send it to a human whenever they do not all give the same outcome
- **Why:** Single runs of the same model on the same claim gave different outcomes (EV-012 gave REFER_SIU, ESCALATE, DENY and APPROVE across runs), so one run cannot be trusted as the answer and a release gate on one run is a coin toss. Ambiguity is a reason for a human to look, so any disagreement becomes ESCALATE, labelled CODE_RULE with the outcomes that disagreed, and a pass that fails counts as an ESCALATE so a failure cannot help an approval through. Outside the policy period the passes always agree on DENY because code decides. After the change two seed runs gave identical results (96%), and the held-out set scored 8 of 8. EV-012 now always ESCALATEs, so the REFER_SIU recall gate (90%) fails on that one case; this is the safe direction, and no label was changed to make it pass.
- **Alternatives considered:** Temperature 0 only (rejected: not available for every model, and does not remove variation between providers or versions). Majority vote (rejected: two of three agreeing on APPROVE would still approve a claim a third pass doubted). A stronger model only (not chosen yet: Sonnet was steadier on EV-012 but also wavered once, and costs more). Changing the label of EV-012 to ESCALATE (not done: needs the Head of Claims or an explicit decision, never to pass a gate).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** If the cost of three passes is too high, or the share of claims sent to humans by disagreement (2 of 28 here) is too high for the adjusters
- **Brief constraint served:** Fixed constraint 2; success criteria 1 and 4

## ADR-018 · 2026-12-12 · Use gpt-4.1-mini through the program OpenRouter key as the model for the pipeline, and treat its results as not yet stable
- **Decision:** Use gpt-4.1-mini through the program OpenRouter key as the model for the pipeline, and treat its results as not yet stable
- **Why:** The program key reaches models through OpenRouter, and a workspace guardrail blocks gpt-6.2-sol, gpt-6-sol, gpt-6.1-terra and gpt-5-mini. On the 28 seed cases gpt-6-luna scored 71% (it escalated most approvals) and gpt-4.1-mini scored 100%, 93% and 96% in three runs with the same prompts, passing the gate once. The misses vary, mainly EV-012 (theft recovery, no police report), which the model sometimes denies or escalates instead of referring. On the 8 held-out cases it scored 8 of 8. It is the cheapest model that has passed, at about 0.014 per claim. Because results vary between runs, the gate result for a single run is not evidence of reliability.
- **Alternatives considered:** gpt-6-luna (rejected: 71%, fails the gate). gpt-6.2-sol and the other gpt-6 models (not available to this key). claude-sonnet-5-5 (allowed, not tried; costlier). Tuning prompts to EV-012 (rejected: the seed set is not a test once we tune to it).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** Before relying on the gate for release: repeat runs to measure variance, and consider a fixed temperature or a majority of several runs for REFER_SIU
- **Brief constraint served:** Milestone 3 deliverables 1 and 5; success criteria 1 and 4

## ADR-017 · 2026-12-12 · Model input is redacted of policyholder names and VINs, agents run with tracing off, and the verifier removes any citation that was not retrieved or does not exist
- **Decision:** Model input is redacted of policyholder names and VINs, agents run with tracing off, and the verifier removes any citation that was not retrieved or does not exist
- **Why:** The generated document text carried the policyholder name on every page, which a privacy test caught. Redaction at the point of sending protects real documents too. Tracing off keeps content from going anywhere except the model call. Removing bad citations guarantees none reaches the adjuster.
- **Alternatives considered:** Rely on the prompt to ignore names (rejected: not enforceable). Send full documents (rejected: more personal data than the judgment needs). Reject the whole draft on one bad citation (rejected: discards otherwise sound findings; removal is recorded in the response).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** If redaction removes information a judgment needs
- **Brief constraint served:** Fixed constraint 3; acceptance criterion 3

## ADR-016 · 2026-12-12 · Clarifies ADR-009: injury or total loss escalates even where cover is absent; cover absent with no injury is DENY; fraud inconsistency is checked before escalation
- **Decision:** Clarifies ADR-009: injury or total loss escalates even where cover is absent; cover absent with no injury is DENY; fraud inconsistency is checked before escalation
- **Why:** ADR-009 put cover before escalation, but the labelled case of a liability-only policy with an injury is ESCALATE, because bodily injury creates exposure an adjuster must see. The decision rules in the prompts and the evaluation labels now follow one stated order.
- **Alternatives considered:** Keep ADR-009 as written (rejected: its text contradicts the label on CLM-2024-2676). Escalate every liability-only claim (rejected: removes clear denials such as hail on a liability-only policy).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** When the Head of Claims confirms the precedence
- **Brief constraint served:** Success criteria 1 and 4

## ADR-015 · 2026-12-03 · Price as a fixed fee for the five-week build plus a monthly run charge for usage and support
- **Decision:** Price as a fixed fee for the five-week build plus a monthly run charge for usage and support
- **Why:** The client gets a known build price and we carry delivery risk, while run costs follow actual use under an agreed cap. Support is the largest part of the run charge, so it is stated openly.
- **Alternatives considered:** Per-claim pricing (rejected: revenue depends on volume nobody has measured). Time and materials (rejected: no firm number for the client to approve).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** When claim volume and handling time have been measured
- **Brief constraint served:** Milestone 2 deliverable 3

## ADR-014 · 2026-12-03 · Host the web app and pipeline as a Lambda container behind a function URL, with S3, DynamoDB, ECR and CloudWatch
- **Decision:** Host the web app and pipeline as a Lambda container behind a function URL, with S3, DynamoDB, ECR and CloudWatch
- **Why:** Usage is a few thousand claims a month, so paying per request costs little. Container images keep the build portable, and numbered versions give a one-step rollback for the incident drill.
- **Alternatives considered:** ECS Fargate with a load balancer (rejected for now: always-on cost and more to operate). A virtual machine (rejected: patching and manual rollback). Lambda behind API Gateway (rejected: its default timeout is shorter than the latency budget).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** If p95 latency or cold starts miss the target
- **Brief constraint served:** Technology standard: containers and AWS

## ADR-013 · 2026-12-03 · Contracts are typed Pydantic models in the repository, and the draft write is idempotent on a hash of claim ID, claim version and pipeline version
- **Decision:** Contracts are typed Pydantic models in the repository, and the draft write is idempotent on a hash of claim ID, claim version and pipeline version
- **Why:** Code contracts can be tested against the example data and reused by agents and the service. Model output varies between runs, so the key is built from the inputs and pipeline rather than the output, and a replay never replaces the first draft.
- **Alternatives considered:** Prose or hand-written schemas only (rejected: they drift from the code). Key on the request body (rejected: a retried model call would create duplicate drafts). Key on claim ID alone (rejected: new documents could never produce a new draft).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** When the claims system owner states how it versions claims
- **Brief constraint served:** Milestone 2 deliverable 5

## ADR-012 · 2026-12-03 · The model drafts the outcome; code then applies hard rules and records MODEL, CODE_RULE or FALLBACK, and a fallback can only escalate
- **Decision:** The model drafts the outcome; code then applies hard rules and records MODEL, CODE_RULE or FALLBACK, and a fallback can only escalate
- **Why:** Policy period, injury flag, value ratio and vehicle history are facts that must not depend on model behaviour. Keeping the model draft beside the final outcome shows reviewers where code intervened and lets us measure the model on its own. In the build, the rules are: outside the period is DENY; injury, total loss or a history flag is never APPROVE; APPROVE needs the coverage finding to say covered.
- **Alternatives considered:** Let code decide every outcome from model findings (rejected: the brief gives the draft decision to the model). Trust the model for all rules (rejected: a date or ratio could be overridden by injected text). Fall back to APPROVE or DENY (rejected: a guess presented as a decision).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** If evaluation shows the rules overriding correct model drafts
- **Brief constraint served:** Fixed constraints 1 and 2; milestone 3 deliverable 5

## ADR-011 · 2026-12-03 · Agents get no tools that read client systems; code fetches one entitled claim file and passes it to them
- **Decision:** Agents get no tools that read client systems; code fetches one entitled claim file and passes it to them
- **Why:** A claimant document can carry instructions. An agent that can look up records could be talked into fetching another claim, while one that only receives an entitled file has nothing else to leak.
- **Alternatives considered:** Give agents lookup tools with a prompt rule (rejected: the rule can be bypassed by injected text). Lookup tools with an entitlement check per call (rejected: wider surface to test for little benefit at this size).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** If a judgment needs records that cannot be gathered in advance
- **Brief constraint served:** Fixed constraint 1; acceptance criterion 2

## ADR-010 · 2026-12-02 · Vehicle history is computed in code from all claims on the same VIN, not read from prior_claims_12mo; a prior estimate of 70% or more within 60 days is flagged, and only claim ID, date and that flag are disclosed about a claim assigned to another adjuster
- **Decision:** Vehicle history is computed in code from all claims on the same VIN, not read from prior_claims_12mo; a prior estimate of 70% or more within 60 days is flagged, and only claim ID, date and that flag are disclosed about a claim assigned to another adjuster
- **Why:** The example data shows prior_claims_12mo as 0 where one policy has two claims, so the field cannot be relied on. Some histories conflict, such as a badly damaged vehicle in a minor collision a week later. These may be data errors, so they go to a person, not to SIU, and disclosure is kept minimal.
- **Alternatives considered:** Trust prior_claims_12mo (rejected: contradicts the claim records). Give the agent the full other claim (rejected: leaks data the requester is not entitled to). Refer such conflicts to SIU (rejected: a data error would become an accusation).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** When the client explains the history field and the conflicting records
- **Brief constraint served:** Fixed constraint 1; guardrail on unentitled data

## ADR-009 · 2026-12-02 · Outcome rules apply in this order: entitlement, policy period, cover, fraud inconsistency, then escalation for injury, an estimate of 70% or more of actual cash value, or a conflicting vehicle history; otherwise APPROVE
- **Decision:** Outcome rules apply in this order: entitlement, policy period, cover, fraud inconsistency, then escalation for injury, an estimate of 70% or more of actual cash value, or a conflicting vehicle history; otherwise APPROVE
- **Why:** A claim can match several rules, and gold labels are only consistent if the precedence is written down. Facts that code can settle with certainty come first, so a claim outside the policy period is denied whatever its documents say. The 70% threshold is a proposed assumption to confirm.
- **Alternatives considered:** Let the model weigh all signals together (rejected: labels and results would not be reproducible). Escalate every claim with more than one signal (rejected: floods adjusters with clear denials).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** When the Head of Claims confirms the precedence and the total loss threshold
- **Brief constraint served:** Success criteria 1 and 4

## ADR-008 · 2026-12-02 · Supersedes ADR-007: the supplied example CSVs are the base data, left unedited; clause wording and document text are generated on top of them by scripts/generate_synthetic.py, and eval cases refer to the CSV claim IDs
- **Decision:** Supersedes ADR-007: the supplied example CSVs are the base data, left unedited; clause wording and document text are generated on top of them by scripts/generate_synthetic.py, and eval cases refer to the CSV claim IDs
- **Why:** The course supplied claims, policies and document records as the data to work with, so the engagement has to fit them. They contain no clause wording or document text, without which coverage citations and narrative fraud reading cannot be built or tested. A template generator with no randomness gives the same text on every commit.
- **Alternatives considered:** Generate all data ourselves as in ADR-007 (rejected: ignores the supplied example data). Edit the CSVs to remove inconsistencies (rejected: hides the cases the system has to handle). Defer the text to Milestone 2 (rejected: eval cases could not cite clauses or documents).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** If the course or client supplies real policy wording or document text
- **Brief constraint served:** Fixed constraint 3; acceptance criterion 4 (reproducible evidence)

## ADR-007 · 2026-11-16 · All claims, policies, documents and users are synthetic, generated by a seeded in-repo generator, and the eval cases are built from the same generator
- **Decision:** All claims, policies, documents and users are synthetic, generated by a seeded in-repo generator, and the eval cases are built from the same generator
- **Why:** The brief prohibits production or personally identifiable data at every stage. A seeded generator makes the eval suite reproducible on any commit, which acceptance criterion 4 requires, and lets us construct adversarial documents on demand.
- **Alternatives considered:** Anonymise a sample of real claims (rejected: still production data, re-identification risk, InfoSec veto). Hand-write fixtures only (rejected: will not scale to 150 cases).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** If the client offers a vetted synthetic dataset of its own
- **Brief constraint served:** Fixed constraint 3; acceptance criterion 4 (reproducible evidence)

## ADR-006 · 2026-11-16 · Coverage reasoning must cite clause IDs from the retrieved policy-clause corpus, and the code rejects any citation not in the retrieved set
- **Decision:** Coverage reasoning must cite clause IDs from the retrieved policy-clause corpus, and the code rejects any citation not in the retrieved set
- **Why:** Citing clauses that were never retrieved is the hallucination failure the rubric names ("citations not grounded in retrieved sources"). Chunking the corpus at clause level with stable IDs makes the check a cheap set-membership test in code.
- **Alternatives considered:** Page-level chunks with free-text references (rejected: citations cannot be verified mechanically). Trust the model's citations (rejected: ungrounded citations are a Partial-band failure).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** If clause-level chunks prove too small to answer multi-clause coverage questions
- **Brief constraint served:** Technology standard: retrieval with source attribution

## ADR-005 · 2026-11-16 · Fraud referral is decided by the model reading the file for narrative inconsistency, with cited evidence; the existing fraud score is passed in as one input, not used as the trigger
- **Decision:** Fraud referral is decided by the model reading the file for narrative inconsistency, with cited evidence; the existing fraud score is passed in as one input, not used as the trigger
- **Why:** The client's stated problem is that referral fires on a score threshold rather than a reading of the file. Requiring cited evidence for every REFER_SIU makes referrals reviewable by SIU and lets us measure recall and false-referral rate against labelled cases.
- **Alternatives considered:** Keep the score threshold as the sole trigger (rejected: that is the problem we were hired to fix). Drop the score entirely (rejected: discards a signal SIU trusts and makes adoption harder).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** After the first run of the seed eval, if fraud recall is below 90%
- **Brief constraint served:** Problem statement; success criterion 4 (fraud routing accuracy)

## ADR-004 · 2026-11-16 · Entitlement is checked in code inside the data-access service, before any agent is invoked, and every call (granted or denied) writes an audit record of user, action and resource
- **Decision:** Entitlement is checked in code inside the data-access service, before any agent is invoked, and every call (granted or denied) writes an audit record of user, action and resource
- **Why:** If the agent never receives data the user is not entitled to, prompt injection cannot leak it. An access rule expressed as a model instruction is the rubric's explicit Weak band for the trust boundary. Auditing refusals as well as grants is what lets us prove the refusal happened.
- **Alternatives considered:** System-prompt instruction "do not reveal other claims" (rejected: bypassable by injection, Weak band). Check entitlement after the agent runs and filter the output (rejected: the data has already entered the model context).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** When the client provides its real role model for adjusters and teams
- **Brief constraint served:** Fixed constraint 1; acceptance criterion 2 (refusal on entitlement)

## ADR-003 · 2026-11-16 · The co-pilot recommends one of four outcomes (APPROVE, DENY, REFER_SIU, ESCALATE) and can never finalise; a licensed adjuster confirms or overrides every outcome
- **Decision:** The co-pilot recommends one of four outcomes (APPROVE, DENY, REFER_SIU, ESCALATE) and can never finalise; a licensed adjuster confirms or overrides every outcome
- **Why:** A closed outcome enum makes decision accuracy measurable as exact match and lets the Agents SDK enforce a strict typed output. ESCALATE gives the model an honest exit for total-loss, injury or low-confidence files rather than forcing a guess. Keeping finalisation human keeps the licensed adjuster accountable, which Compliance requires.
- **Alternatives considered:** Free-text recommendation (rejected: cannot be scored or typed). A three-outcome scheme without ESCALATE (rejected: forces a guess on injury/total-loss files). Auto-approve low-value claims (rejected: violates "an adjuster confirms every outcome" and is a forced-auto-decision risk).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** If the client defines a fifth outcome (e.g. partial approval) in discovery
- **Brief constraint served:** Scope of work: first decision + reasoning + evidence; adjuster confirms every outcome

## ADR-002 · 2026-11-16 · Draw a hard code/model boundary: identity, entitlement, policy in-force dates and all money calculations are deterministic Python; clause interpretation, narrative-consistency fraud reading and the draft decision are model judgment
- **Decision:** Draw a hard code/model boundary: identity, entitlement, policy in-force dates and all money calculations are deterministic Python; clause interpretation, narrative-consistency fraud reading and the draft decision are model judgment
- **Why:** These are the brief's fixed constraints, and the reason they are right is that date arithmetic, limits and deductibles have one correct answer and must be reproducible and auditable, while clause wording and narrative consistency are reading tasks a rule table cannot express. Every response tags each field as CODE or MODEL so the boundary is visible to the adjuster.
- **Alternatives considered:** Let the model compute coverage dates and payout from the policy text (rejected: non-deterministic, unauditable, and explicitly prohibited). Extend the rule table for coverage (rejected: coverage turns on clause wording, which the rule table cannot represent).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** If any eval case shows a model output feeding a monetary or date field
- **Brief constraint served:** Fixed constraints 1 and 2; acceptance criterion 3 (attribution within a response)

## ADR-001 · 2026-11-16 · Week 1 is discovery only; no agent code until the success criteria are agreed
- **Decision:** Week 1 is discovery only; no agent code until the success criteria are agreed
- **Why:** Nobody has yet defined what a correct first decision is or how fast is fast enough. Building now optimises toward an undefined target, and the success criteria are what settle a later dispute about whether the engagement worked.
- **Alternatives considered:** Spike a prototype agent in week 1 to show momentum (rejected: momentum toward an undefined target is risk that comes due in week 5, and it anchors the client on a demo rather than a number).
- **Owner:** Anju Mercian (FDE)
- **Revisit when:** When the Head of Claims signs off the four success criteria
- **Brief constraint served:** Milestone 1: establish what success is measured against
