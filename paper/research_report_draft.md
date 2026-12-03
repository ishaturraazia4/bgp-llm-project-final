# LLM-Assisted Generation and Experimental Validation of Synthetic BGP Misconfiguration Scenarios

**Authors:** Asad Ullah, Isha Tur Raazia  
**Target Deliverable:** Research Report & Conference Paper

## 1. Introduction
- **Motivation:** BGP misconfigurations cause major routing outages, yet public labeled datasets for training anomaly detectors are scarce.
- **Research Question:** Can a locally-run LLM (via Ollama) generate experimentally valid BGP misconfiguration scenarios that add useful behavioral diversity beyond template-based generation, for training anomaly detectors?

## 2. Related Work
- *BGPFuzz* and automated BGP fault mutation frameworks (to be expanded in Step 3).
- LLMs for network configuration synthesis and verification.
- Positioning: Controlled experimental comparison across T, RT, LLM-S, and LLM-U.

## 3. Problem Formulation
- Scenario formalism: $S = (T, C_0, I, \Delta C, O, R)$
- Three correctness levels: (1) Syntactically valid, (2) Operationally executable, (3) Semantically valid.
- Fault-relative-to-intent definition.

## 4. Methodology
- Lab topologies (`topo3` 3-router chain, `topo5` 5-router transit/customer).
- Fault classes (`F1` Neighbor ASN mismatch, `F2` Accidental prefix filtering, `F3` Export-policy violation, plus `benign`).
- Generation conditions (`T`, `RT`, `LLM-S`, `LLM-U`) and bounded repair protocol (max 2 attempts).
- Anomaly detectors (Rule baseline and Random Forest).

## 5. Results
- RQ1–RQ5 tables (Validity rates, diversity metrics, detector F1 impact, repair cost).
- Failure case studies.

## 6. Discussion
- When LLMs help vs. fail, compute/time cost-benefit, and threats to validity.

## 7. Conclusion & Artifacts
- Summary of findings and release of reproducible repository (`scenarios/`, `configs/`, `src/`, `data/`).