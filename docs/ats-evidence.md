# Interpreting ATS job evidence

Company Intel reports public job postings as evidence that a company may be hiring. A posting that mentions a product or skill is not proof that the employer uses that product, has selected it, or intends to buy it.

## Check the employer association

- **source-linked** means the ATS board was linked from the employer's website.
- **review-needed** means the board identity was inferred and should be checked against the employer's careers site before treating its postings as a signal.
- **unknown** means the available metadata is not enough to establish the board's relationship to the employer.

A matching company name or domain guess alone does not verify an employer. Keep uncertain results in review; do not present them as confirmed hiring evidence. Matches from inferred boards are quarantined from the primary job-signal fields and shown in a separate review queue. Batch exports retain those postings in the Job Evidence sheet with `qualification_status=review-needed`, while the primary vendor columns remain empty until the board is linked from the employer's site.

## Read mentions in context

A keyword can appear in a required or preferred skill, a customer project, a historical note, or an unrelated passage. Open the source posting and check who performs the work and whether the technology is part of the role. A mention is a research lead, not confirmation of installed software or buying intent.

## Dates and coverage

Use a posting's published or updated date only when the source provides it. Company Intel preserves source-provided Workday `posted_date`/normalized `posted_at` fields in single-scan evidence and batch exports. The scan observation time says when Company Intel saw the result; it does not say when the job was published. Missing dates and locations remain blank/unknown. Blocked or partial feeds mean coverage is incomplete, not that the employer has no relevant jobs.

When sharing results, retain the posting URL and qualification status so another reviewer can reproduce the assessment.


## Mention context labels

The scanner applies simple phrase rules to the text around each match. It labels direct role responsibilities, required or preferred skills, customer or consulting projects, historical or migration mentions, and ambiguous mentions. These labels are triage hints, not verified classifications: all labels except a clear responsibility phrase remain marked for manual review, and even a responsibility mention does not prove installed software or buying intent. Ambiguous wording stays reviewable rather than receiving a confidence score.
