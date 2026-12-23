---
doc_id: ref-2024-knoechel-care-responsible-ai
citation_key: Knoechel2024CARE
title: "Principles for Responsible Usage of Generative AI in Research (CARE Checklist) & PNAS / PCI Generative AI Policy Synthesis"
authors:
  - "Knoechel, Tim-Dorian"
  - "Schweizer, Konrad J."
  - "Acar, Oguz A."
  - "Aczel, Balazs"
year: 2024
venue: "PsyArXiv Preprint (Delphi Consensus of 16 Experts; OSF Preregistration r4w9b)"
doi: "10.31234/osf.io/g3m5f"
pmid: ""
evidence_tier: preprint
kind: reference
status: active
domain_tags:
  - responsible-ai
  - care-checklist
  - psyarxiv-policy
  - pnas-policy
  - research-integrity
  - provenance-governance
key_entities:
  - CARE-Checklist
  - PNAS-AI-Policy
  - PCI-Psychology
  - PsyArXiv
  - LLM-Disclosure
  - CRediT
parser_pipeline: markdown-normalizer
source_sha256: "user-uploaded-pdf-2026-12-23"
ingested_at: "2026-12-23"
---

# Principles for Responsible Usage of Generative AI in Research (Knoechel, Schweizer, ..., & Aczel, 2024) & PNAS / PCI Policy Synthesis

## Atomic Claims Summary {#sec-atomic-claims}
- `[anchor:Knoechel2024CARE:c01]` A preregistered Delphi consensus of 16 international multidisciplinary experts (`https://osf.io/r4w9b`) established an ordered 8-principle ladder for responsible generative AI usage in research (`Fig. 1`, pp. 2–5): **1. Regulations -> 2. Data Security -> 3. Quality Control -> 4. Originality -> 5. Bias Mitigation -> 6. Accountability -> 7. Transparency -> 8. Broader Impact**.
- `[anchor:Knoechel2024CARE:c02]` Under **Principle 3 (Quality Control, p. 3 & Table 1 p. 6)**, AI outputs cannot be blindly trusted and must undergo pre-specified human verification across four explicit criteria—**Correctness**, **Logical Reasoning**, **Relevance**, and **Professional/Evidence Quality**—with verification procedures transparently reported in the manuscript.
- `[anchor:Knoechel2024CARE:c03]` Under **Principle 4 (Originality, p. 3)**, human authors must verify all references against fabricated citations and plagiarism; crucially, *"Avoiding the direct use of AI-generated text in publications is a cardinal way of preventing originality issues."*
- `[anchor:Knoechel2024CARE:c04]` Under **Principle 7 (Transparency, pp. 4 & 6)**, researchers must document exact AI tools, model/version identifiers, **dates of usage** (Hosseini et al., 2023), and prompt/steering documentation (Wang et al., 2024), and are advised to attach/link a completed **CARE Checklist report** (`Table 1 Note`, p. 6) within the pre-registration, preprint, or article.
- `[anchor:Knoechel2024CARE:c05]` Under the **PNAS Generative AI Policy** (`pnas.org/post/update/pnas-policy-for-chatgpt-generative-ai`), AI tools **cannot be listed as authors**, mandatory AI disclosures must be placed inside **Materials and Methods** (or Acknowledgments only if no Methods section exists), **generative AI is strictly prohibited for creating or altering images representing research data**, and peer reviewers may never upload confidential manuscripts into LLMs.
- `[anchor:Knoechel2024CARE:c06]` Under **Principle 5 (Bias Mitigation)** and **Principle 8 (Broader Impact, pp. 4–6)**, researchers must systematically audit AI outputs for demographic, cultural, consensus, and citation biases and account for environmental compute footprint and human-labor impacts.

## The 8 Ordered Principles & CARE Checklist (`Table 1`, pp. 3–6) {#sec-care-ladder}

| Rung | Principle | Operational Preparation | Mandatory CARE Checklist Question(s) |
| :---: | :--- | :--- | :--- |
| **1** | **Regulations** | Comply with institutional, national, international, and publisher AI policies plus Ethical Review Board (IRB/ERB) risk assessment. | Do applicable regulations and policies allow the use of AI tools in your work? |
| **2** | **Data Security** | (i) Anonymize or pseudonymize all input data, (ii) opt out of AI provider data storage/training where possible, (iii) consult data protection guidance and inform participants when relevant. | Is your research using AI compatible with data privacy and security regulations? |
| **3** | **Quality Control** | Define verifiable quality criteria before execution (*Correctness*, *Reasoning*, *Relevance*, *Professional Quality*) and ensure a human contributor evaluates every AI output against them. | Do you have specific quality criteria for AI outputs? Did a human contributor assess outcomes against those criteria? |
| **4** | **Originality** | Ensure all text, figures, data, and metadata are plagiarism-free and accurately cite verified original sources; avoid pasting raw AI-generated text directly into publications. | Did you ensure you did not use someone else's work without appropriate accreditation? |
| **5** | **Bias Mitigation** | Systematically audit whether AI outputs create, reflect, or amplify demographic, societal, or academic-consensus biases and document mitigation steps. | Did you check and mitigate biases or unfairness introduced or amplified by AI usage? |
| **6** | **Accountability** | Only humans are liable agents; use AI solely in domains where the human author has sufficient competence and primary evidence to explain and defend every output. | Can you explain the AI output? Do you accept full accountability for all resulting content? |
| **7** | **Transparency** | Document exact AI tools, model versions, **dates of usage**, prompt/steering records, and human validation steps; link a completed CARE report in the preprint/repository. | Is the use of AI documented and reported transparently? |
| **8** | **Broader Impact** | Consider environmental energy/compute footprint (e.g., minimizing redundant cloud LLM runs via local deterministic pipelines) and social/labor impacts. | Are you aware of social, economic, and environmental impacts of your AI use and considered alternatives? |

## PNAS & PCI Psychology Policy Synthesis {#sec-pnas-pci}
1. **No AI Authorship:** Generative AI / LLMs cannot be listed as authors because they cannot take public responsibility or legal/ethical accountability for data integrity or manuscript claims.
2. **Mandatory Methods Placement:** Substantive AI assistance (drafting/editing support, literature triage, code generation, or analysis tooling) must be disclosed inside **Materials and Methods** (or Acknowledgments only when no Methods section exists), naming the specific software, model/version, dates of use, and exact role.
3. **Strict Ban on Generative-AI Data Images:** Generative AI must **never** create, modify, or enhance images representing research data (charts, statistical plots, microscopy, clinical imagery). All empirical figures must be plotted deterministically from verified code and datasets; any purely conceptual illustration must explicitly disclose AI generation in its figure legend.
4. **Confidentiality in Peer Review & Sensitive Data:** Unpublished manuscripts under peer review and identifiable participant records must never be uploaded to external LLMs that retain or train on prompt inputs.
5. **PCI Network Alignment:** Peer Community In (PCI) networks enforce 100% human intellectual responsibility, zero AI authorship, transparent disclosure of writing/coding AI support, and strict confidentiality for unpublished preprints under review.
