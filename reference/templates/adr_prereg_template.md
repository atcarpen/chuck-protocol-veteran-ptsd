---
doc_id: "ADR-NNN"
citation_key: "ADR-NNN"
title: "<Decision title>"
date: "YYYY-MM-DD"
evidence_tier: "internal_empirical"
kind: "adr"
status: "active" # active | superseded
domain_tags: ["preregistration", "evaluation-contract"]
---
# ADR-NNN: <Decision Title>

## Context & Problem Statement {#sec-context}
- Research question and adaptive search risk (preventing p-hacking / post-hoc endpoint switching).

## Frozen Evaluation Contract {#sec-contract}
- Primary & secondary endpoints, exact comparators, statistical tests, multiple-testing corrections (e.g., Benjamini-Hochberg FDR), and holdout split rules.

## Acceptance Gates & Falsification Criteria {#sec-gates}
- Explicit numeric thresholds that confirm or falsify each competing hypothesis.
