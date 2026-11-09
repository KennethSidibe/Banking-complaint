# LLM Output Contract

Every LLM call takes a **masked evidence bundle** and returns a Pydantic-validated structured
output (research R4). The LLM never receives tools or database access.

## Input: EvidenceBundle (sent to the model)

```json
{
  "complaint_id": "CMP-2026-00042",
  "narrative": "<original narrative, PII masked>",
  "triage": {"category": "FEES", "urgency": "STANDARD"},
  "facts": [{"fact_id": "transaction:TXN-000311:amount", "label": "NSF fee amount", "value": "-45.00 CAD"}],
  "policy_chunks": [{"chunk_id": "POL-FEE-001#nsf-fee-reversal", "section": "4.2", "text": "..."}],
  "issues": [{"kind": "MISSING", "description": "..."}]
}
```

## Output 0: `IntakeExtraction` (CL-003, research R13)

Input: the narrative only. Personal identifiers in it are masked to tokens such as
`[ACCOUNT_1]` before sending, and token offsets are mapped back to the original narrative.

```json
{"fields": [
  {"field": "REQUESTED_OUTCOME", "value": "reverse the fee and explain",
   "quote": "I want the fee reversed and an explanation"},
  {"field": "AUTHORIZATION_STATEMENT", "value": "customer did not authorize",
   "quote": "I do not recognize"},
  {"field": "MERCHANT", "value": null, "quote": null}
]}
```
**Post-validation in code**:
1. The `quote` must occur verbatim in the (masked) narrative. Otherwise the field is dropped,
   recorded as `MISSING`, and logged as `INVENTED_VALUE`.
2. `value: null` means `MISSING`.
3. Only fields the rules pass did not fill are accepted. If both passes fill a field and
   disagree, the field becomes `CONFLICT` and the rule value is kept.

## Output 1: `ClassificationFallback` (only when rules are silent or ambiguous)

```json
{"candidates": [{"category": "FEES", "confidence": 0.62}, {"category": "SERVICE_QUALITY", "confidence": 0.31}],
 "rationale": "..."}
```
Validation: 1 to 3 candidates. Categories must come from the taxonomy enum. Confidences are in
[0,1].

## Output 2: `AnalysisAndRecommendation`

```json
{
  "analysis_text": "...",
  "cited_fact_ids": ["..."],
  "cited_chunk_ids": ["..."],
  "proposed_action": "REQUEST_MORE_INFORMATION",
  "recommendation_text": "...",
  "unknowns": ["Deposit posting time on 2026-03-04"],
  "confidence": "LOW | MEDIUM | HIGH",
  "confidence_statement": "Medium confidence: the fee and payment are verified, but ..."
}
```

**Post-validation (in code, not trusted to the model):**
1. Every `cited_*_id` must be present in the bundle. Otherwise the output is rejected, audited
   as `UNCITED_POLICY_CLAIM`, and the case goes to `FLAGGED_FOR_ANALYST`.
2. If the bundle has a `MISSING` issue required for the category, `proposed_action` must be
   `REQUEST_MORE_INFORMATION`. Otherwise the code overrides it and records the override.
3. A `NO_POLICY_FOUND` issue means `cited_chunk_ids` must be empty.
4. The output is shown only under the "System-generated" label, never in the policy evidence
   section.

## Output 3: `ResponseDraft`

`{"subject": "...", "body": "..."}`. Inputs are the approved decision and the masked facts only.
The body must not contain unmasked identifiers. A regex check for 5 or more consecutive digits,
emails and phone numbers runs on the body.

## Call settings

Model `claude-opus-5-5`. `output_config.effort` is `medium` for Output 2 and Output 3, and `low`
for Output 0 and Output 1. Refusal fallback is enabled. A `stop_reason` of `refusal` or `max_tokens` makes the
workflow halt to `FLAGGED_FOR_ANALYST` (audit `WORKFLOW_HALTED`, eval failure category
`REFUSAL`). Prompt templates live in `src/complaint_assistant/llm/prompts/` and carry a version
string that is logged with each call.
