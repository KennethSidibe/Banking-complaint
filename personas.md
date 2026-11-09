# User Personas: Banking Complaint Resolution Assistant

# Persona 1: Complaint Analyst

## Role Summary

The Complaint Analyst investigates customer complaints, gathers evidence, reviews policy guidance, and prepares recommendations for supervisor review.

The analyst is responsible for ensuring that complaints are supported by verified facts and approved policy evidence before proposing a next action.

References:
- Spec: Actors
- Spec: Core Flows
- Spec: High-Level Interface Expectations

---

## Responsibilities

- Review complaint submissions.
- Retrieve customer complaint information.
- Retrieve account and operational records.
- Review relevant policies and procedures.
- Identify missing or contradictory evidence.
- Prepare complaint summaries.
- Generate recommendation drafts.
- Escalate cases requiring supervisor approval.
- Record investigation activity.

References:
- Spec: Core Flows
- Spec: Scope

---

## Goals

- Resolve complaints accurately.
- Reduce investigation time.
- Ensure recommendations are supported by evidence.
- Maintain regulatory and policy compliance.
- Produce audit-ready case documentation.

References:
- Spec: Overview
- Spec: Success Criteria

---

## Primary Tasks

### Complaint Review

- Open complaint record.
- Review submitted complaint narrative.
- Review complaint identifiers.

### Evidence Collection

- Retrieve customer information.
- Retrieve transaction and account records.
- Retrieve approved policy content.

### Investigation

- Compare complaint details against evidence.
- Identify missing information.
- Identify conflicting information.
- Determine complaint category.

### Recommendation Preparation

- Generate complaint summary.
- Create proposed next action.
- Draft customer response.
- Prepare supervisor review request.

References:
- Spec: Core Flows
- Feature Specification

---

## Information Needs

The analyst needs access to:

### Complaint Information

- Complaint ID
- Complaint narrative
- Complaint status
- Prior complaint history

### Customer Information

- Customer identifier
- Account information
- Transaction history

### Policy Information

- Relevant policy passages
- Procedural requirements
- Investigation guidance

### System Information

- Audit history
- Missing evidence alerts
- Recommendation confidence statement

References:
- Spec: Preconditions
- Spec: High-Level Interface Expectations

---

## Permissions

Allowed to:

- View assigned complaints.
- Access approved customer records.
- Access approved policy documents.
- Create case summaries.
- Create recommendations.
- Request additional information.
- Submit cases for supervisor review.

Not allowed to:

- Approve sensitive outcomes.
- Finalize legal decisions.
- Finalize regulatory decisions.
- Finalize compensation decisions.
- Override audit history.

References:
- Spec: Scope
- Spec: Business Rules
- Clarification Log CL-001

---

## Constraints

- May only access information related to the current complaint.
- Must separate facts from generated analysis.
- Must identify evidence sources.
- Must stop when required information is unavailable.
- Must not approve their own recommendation.
- Must comply with data privacy requirements.

References:
- Spec: Non-Functional Requirements
- Spec: Error Conditions
- Clarification Log CL-001

---

## Success Indicators

The analyst can:

- Complete investigations efficiently.
- Produce accurate summaries.
- Create evidence-backed recommendations.
- Reduce manual document review.
- Escalate appropriate cases.

References:
- Spec: Success Criteria

---

# Persona 2: Supervisor / Reviewer

## Role Summary

The Supervisor reviews analyst recommendations and determines whether proposed actions comply with organizational and regulatory requirements.

The supervisor acts as the required human approval checkpoint for sensitive outcomes.

References:
- Spec: Actors
- Spec: Business Rules
- Clarification Log CL-001

---

## Responsibilities

- Review analyst investigations.
- Review supporting evidence.
- Review policy citations.
- Approve recommendations.
- Reject recommendations.
- Request revisions.
- Record final review decisions.

References:
- Spec: Core Flows
- Spec: High-Level Interface Expectations

---

## Goals

- Ensure complaint resolutions are accurate.
- Ensure compliance with policy.
- Prevent unsupported decisions.
- Ensure high-risk cases receive human review.
- Maintain audit readiness.

References:
- Spec: Business Rules
- Spec: Non-Functional Requirements

---

## Primary Tasks

### Review Investigation Package

- Review complaint summary.
- Review verified facts.
- Review policy evidence.
- Review generated analysis.

### Decision Review

- Approve recommendation.
- Reject recommendation.
- Request analyst changes.
- Escalate when necessary.

### Governance

- Verify evidence quality.
- Verify source traceability.
- Verify policy alignment.
- Review audit records.

References:
- Spec: Core Flows
- Spec: High-Level Interface Expectations

---

## Information Needs

The supervisor needs access to:

### Investigation Outputs

- Complaint summary
- Recommendation
- Proposed next actions
- Customer complaint details

### Supporting Evidence

- Verified facts
- Policy citations
- Supporting documentation

### Governance Information

- Audit history
- Analyst actions
- Confidence statements
- Status history

References:
- Spec: High-Level Interface Expectations
- Plan: Audit Trail Component

---

## Permissions

Allowed to:

- View all submitted review requests.
- Review evidence and summaries.
- Approve recommendations.
- Reject recommendations.
- Request modifications.
- View full audit history.

Not allowed to:

- Edit audit records.
- Remove audit history.
- Bypass required controls.
- Use unsupported evidence.

References:
- Spec: Non-Functional Requirements
- Clarification Log CL-001

---

## Constraints

- Must review evidence before approval.
- Must ensure policy support exists.
- Must ensure recommendations remain advisory until approval.
- Must preserve auditability.
- Must ensure customer data is handled appropriately.

References:
- Spec: Business Rules
- Spec: Non-Functional Requirements

---

## Success Indicators

The supervisor can:

- Make consistent approval decisions.
- Detect unsupported recommendations.
- Reduce compliance risk.
- Maintain complete audit records.
- Ensure sensitive outcomes receive human review.

References:
- Spec: Success Criteria
- Clarification Log CL-001