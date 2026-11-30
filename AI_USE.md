# AI Use Log

This file records material use of generative AI throughout the project. It is organised by project phase rather than as a message-by-message chat history.

For each phase, record:

- Date / period
- Tool
- Purpose
- Representative prompt(s)
- AI contribution
- How the output was verified

Only material uses should be recorded. Minor wording questions or unrelated chat do not need to be logged.

---

## Phase 1 — Proposal Development

**Date / Period:**  
**Tool:**  
**Purpose:**  
**Representative Prompt(s):**  
**AI Contribution:**  
**How Verified:**  

---

## Phase 2 — Data Understanding & Project Setup

**Date / Period:**  
**Tool:**  
**Purpose:**  
**Representative Prompt(s):**  
**AI Contribution:**  
**How Verified:**  

---

## Phase 3 — Validation & Method Design

**Date / Period:**  
**Tool:**  
**Purpose:**  
**Representative Prompt(s):**  
**AI Contribution:**  
**How Verified:**  

---

## Phase 4 — Implementation & Debugging

**Date / Period:**  
**Tool:**  
**Purpose:**  
**Representative Prompt(s):**  
**AI Contribution:**  
**How Verified:**  

---

## Phase 5 — Analysis & Evaluation

**Date / Period:**  
**Tool:**  
**Purpose:**  
**Representative Prompt(s):**  
**AI Contribution:**  
**How Verified:**  

---

## Phase 6 — Report & Presentation

**Date / Period:** 23 November 2026, G05 Stage 5  
**Tool:** OpenAI Codex  
**Purpose:** Draft the academic G05 section, format the tables and figures, and assemble the reproducibility handover.  
**Representative Prompt(s):** Use the frozen validation and held-out results to answer the research question, document limitations, and verify the reported numbers.  
**AI Contribution:** Generated report text, figures, and documentation from the existing verified artifacts.  
**How Verified:** Checked artifact SHA-256 pins, model settings, counts, metric denominators, reported differences, and bootstrap intervals. The group should review the interpretation before submission.  

## G06 — Shared recommendation and evaluation protocol

OpenAI Codex assisted with the methodological audit, contract documentation, and synthetic regression tests. Verification used existing aggregate evidence, frozen code digests, and executed tests. No held-out labels or private per-user artifacts were opened, and no G05 evaluation was rerun.

## G09 — Metric verification and baseline benchmark

OpenAI Codex assisted with the G06 test-path repair, the independent M0 validation-only verifier, exploratory diagnostics, and the reviewer evidence package. Both G06 test invocations passed. The verifier reconciled every Top-20 list, all five official metrics and the subgroup denominators. It used the approved 2018 validation bundle. No 2019 test access, model retuning, or changes to frozen results occurred.

## G12 — Frozen explicit ALS verification

OpenAI Codex assisted with the source audit, independent objective and ridge-block checks, synthetic M2 ranking fixture, and reviewer evidence package. Verification used synthetic ratings, permitted G05 aggregate evidence, and frozen SHA-256 pins. The reviewer-package replay passed all 16 tests.

## G13 — Frozen M2 tuning and diagnostics review

OpenAI Codex assisted with the retrospective aggregate verifier, evidence audit, documentation and reviewer package. The reviewer independently reproduced the selection from six configurations, checked 30 published metric cells and verified the source pins. The review used permitted aggregate evidence and metadata. Model fitting, final-test evaluation and private payloads were outside its scope.

## G14 — Frozen 2019 model comparison

OpenAI Codex assisted with the aggregate reconciliation, report and reviewer package. The review checked the published validation and held-out metrics, recalculated coverage, exposure and baseline-relative changes, and reconciled the frozen interval endpoints. An independent reviewer reproduced the aggregate checks. Model fitting, per-user outcomes and bootstrap replay were outside the review scope.

## G02 and G08 — Reproducible checks

**Period:** 18–25 November 2026, with repository integration on 29 November 2026.  
**Tool:** ChatGPT Work Mode / OpenAI Codex.  
**Purpose:** Audit MovieLens 25M, independently verify the popularity baseline, and document how to rerun the accepted work.  
**Representative prompts:** Run the G02 audit, verify G08 against the approved criteria, and publish the reusable outputs to the team repository.  
**AI contribution:** Drafted and verified audit, acquisition, benchmark, and baseline verification scripts. Selected the reviewed files for the repository and documented their invocation.  
**How verified:** Full-data G02 audit and independent checks, G08 synthetic and full-data verification, and SHA-256 comparison with the reviewed source packages. G08 evaluated only the 2018 development cohort.

## G10 — Frozen neighbourhood recommender verification

**Date:** 29 November 2026, Singapore time.  
**Tool:** ChatGPT Work Mode / OpenAI Codex.  
**Purpose and representative prompt:** Verify the frozen G10 M1 implementation and prepare reproducible evidence for review.  
**Contribution:** Checked the frozen configuration and Handbook, drafted synthetic tests and reviewed archived feasibility evidence.  
**Verification:** All seven archived module hashes matched the freeze. Eight synthetic tests passed against the archived source and against the team GitHub source. The original Option C payload and 2018 M1 timing log were unavailable. No new full-data run used protected labels.

## Local reproduction handoff

- **Date:** 30 November 2026 (Singapore time)
- **Tool:** OpenAI Codex
- **Purpose and representative prompt:** Resolve team handoff and reproduction issues before studying the project.
- **Material contribution:** Consolidated execution instructions, carried forward the approved EDA script and documented the internal protocol-test replay, and restored the model source byte pins. The published aggregate remained at its existing byte revision.
- **Verification:** Compared the proposed files with the reviewed archives and reran the protocol and model smoke tests. The guide records the scope of aggregate verification and lists the controlled inputs required for a complete historical replay.
