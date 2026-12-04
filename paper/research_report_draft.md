# LLM-Assisted Generation and Experimental Validation of Synthetic BGP Misconfiguration Scenarios

**Authors:** Asad Ullah, Isha Tur Raazia  
**Target Deliverable:** Research Report & Conference Paper

## 1. Introduction
- **Motivation:** BGP misconfigurations cause major routing outages, yet public labeled datasets for training anomaly detectors are scarce.
- **Research Question:** Can a locally-run LLM (via Ollama) generate experimentally valid BGP misconfiguration scenarios that add useful behavioral diversity beyond template-based generation, for training anomaly detectors?

## 2. Related Work
## 2. Related Work

### 2.1 Automated BGP Fault Injection and Fuzzing
Prior research on BGP robustness relies primarily on rule-based mutation and grammar-guided fuzzing. Notably, **BGPFuzz** and similar configuration mutation frameworks systematically perturb BGP policy parameters, filters, and session attributes to uncover implementation bugs or policy violations. While deterministic and randomized template mutations (`T` and `RT`) guarantee syntactic adherence to a predefined grammar, their behavioral diversity is bounded by manually authored mutation rules.

### 2.2 LLMs for Network Configuration Synthesis and Verification
Recent studies explore Large Language Models for translating high-level network intents into router configurations (e.g., Cisco IOS, FRRouting) and diagnosing routing errors. However, LLMs frequently hallucinate unsupported CLI syntax, generate configurations that parse cleanly yet fail to trigger the intended control-plane state, or require iterative verifier feedback loops to achieve operational validity.

### 2.3 Research Gap and Positioning
Unlike prior work that evaluates LLM configuration synthesis in isolation or relies solely on static syntax checks, our work establishes a **controlled four-condition experimental comparison** (`T`, `RT`, `LLM-S`, and `LLM-U`) validated inside a live Containerlab + FRRouting testbed. By logging every generation attempt—including syntax rejections, semantic misses, and bounded repair loops—we quantify whether small locally-hosted LLMs provide measurable behavioral diversity and downstream anomaly-detection gains over template baselines.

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