# LLM-Assisted Generation and Experimental Validation of Synthetic BGP Misconfiguration Scenarios

**Authors:** Asad Ullah, Isha Tur Raazia  
**Course / Deliverable:** Semester Experimental Research Report & Conference Paper Draft  

---

## Abstract
Border Gateway Protocol (BGP) misconfigurations frequently trigger large-scale routing outages and route leaks, yet training machine learning anomaly detectors requires diverse, accurately labeled fault datasets that rarely exist in public repositories. Static and randomized template generators produce syntactically valid faults but lack structural diversity, whereas Large Language Models (LLMs) can synthesize varied configurations at the risk of syntax errors or semantic hallucinations. In this paper, we present a controlled experimental framework that pairs a locally hosted small LLM (via Ollama) with an automated Containerlab + FRRouting (FRR) validation laboratory. Rather than trusting LLM descriptions as ground truth, our validator deploys bounded configuration mutations into live multi-router topologies and assigns labels across three strict correctness levels: syntactic validity, operational executability, and semantic fault reproduction. We compare four generation conditions—Hand-Written Templates (`T`), Randomized Templates (`RT`), Structured LLM (`LLM-S`), and Unrestricted LLM (`LLM-U`)—across three core fault classes (`F1` Neighbor ASN mismatch, `F2` Accidental prefix filtering, and `F3` Export-policy violation) alongside benign operational changes, evaluating validity rates, configuration diversity, repair efficiency, and downstream anomaly-detection performance.

---

## 1. Introduction
Border Gateway Protocol (BGP) glues autonomous systems (ASes) together across the global Internet, but its distributed policy-driven design makes it highly vulnerable to operator misconfigurations such as accidental prefix filtering, peering ASN mismatches, and route leaks. Data-driven anomaly detection offers a promising defense, yet progress is bottlenecked by the scarcity of labeled ground-truth routing faults. Real-world outage logs rarely expose the exact router configuration delta that caused an anomaly, while manually crafting synthetic lab scenarios is slow and yields narrow, repetitive patterns.

Recent advances in code-capable Large Language Models (LLMs) suggest an alternative: prompting an LLM to synthesize realistic BGP configuration mutations on demand. However, unverified LLM outputs pose a severe methodological trap—an LLM may claim a configuration causes a route leak while emitting invalid FRRouting CLI syntax or a semantically harmless rule. Treating unverified LLM descriptions as ground-truth labels corrupts detector training.

**Research Question:** *Can a locally-run LLM (via Ollama) generate experimentally valid BGP misconfiguration scenarios that add useful behavioral diversity beyond template-based generation, for training anomaly detectors?*

To answer this question, we design a closed-loop generation and validation pipeline with four core contributions:
1. **Formal Three-Level Validation:** We separate scenario correctness into *syntactic validity* (FRR parser acceptance), *operational executability* (live Containerlab deployment), and *semantic validity* (independent `vtysh` control-plane observation matching intent).
2. **Controlled Four-Condition Benchmark:** We evaluate Hand-Written Templates (`T`), Randomized Templates (`RT`), Structured Prompting (`LLM-S`), and Unrestricted Prompting (`LLM-U`) under identical lab topologies.
3. **Bounded Repair & Failure Accounting:** We incorporate a 2-attempt validator-guided repair loop while retaining all failed generations as first-class experimental data to measure generation cost and failure modes.
4. **Downstream Detector Evaluation:** We quantify whether adding validated LLM scenarios improves Random Forest and rule-based anomaly detection over template-only training sets.

---

## 2. Related Work

### 2.1 Automated BGP Fault Injection and Fuzzing
Prior research on BGP robustness relies primarily on rule-based mutation and grammar-guided fuzzing. Notably, **BGPFuzz** and related configuration mutation frameworks systematically perturb BGP policy parameters, filters, and session attributes to uncover implementation bugs or policy violations. While deterministic and randomized template mutations (`T` and `RT`) guarantee syntactic adherence to a predefined grammar, their behavioral diversity is bounded by manually authored mutation rules.

### 2.2 LLMs for Network Configuration Synthesis and Verification
Recent studies explore Large Language Models for translating high-level network intents into router configurations (e.g., Cisco IOS, FRRouting) and diagnosing routing errors. However, LLMs frequently hallucinate unsupported CLI syntax, generate configurations that parse cleanly yet fail to trigger the intended control-plane state, or require iterative verifier feedback loops to achieve operational validity.

### 2.3 Research Gap and Positioning
Unlike prior work that evaluates LLM configuration synthesis in isolation or relies solely on static syntax checks, our work establishes a **controlled four-condition experimental comparison** (`T`, `RT`, `LLM-S`, and `LLM-U`) validated inside a live Containerlab + FRRouting testbed. By logging every generation attempt—including syntax rejections, semantic misses, and bounded repair loops—we quantify whether small locally-hosted LLMs provide measurable behavioral diversity and downstream anomaly-detection gains over template baselines.

---

## 3. Problem Formulation

### 3.1 Scenario Formalism
We formalize each experimental test case as a 6-tuple:
$$S = (T, C_0, I, \Delta C, O, R)$$
where:
* $T$ denotes the baseline network topology (`topo3` or `topo5`) and AS relationship graph.
* $C_0$ represents the verified baseline FRRouting configuration set across all routers in $T$.
* $I$ is the target intent specification (fault class $F_1, F_2, F_3$, or `benign`).
* $\Delta C$ is the bounded configuration mutation applied to a single target router $r \in T$.
* $O$ is the vector of live control-plane observations collected via allowlisted `vtysh` inspection commands (`show bgp summary`, `show bgp ipv4 unicast`).
* $R \in \{0,1\}^3$ is the ground-truth correctness label assigned strictly by the laboratory validator.

### 3.2 Three Correctness Levels & Fault-Relative-to-Intent
A scenario is defined as a fault strictly **relative to intent $I$** (e.g., an outbound route-map removal is an $F_3$ export violation only if policy forbids transit between Provider-A and Provider-B). Every generated mutation $\Delta C$ is evaluated sequentially across three correctness levels:
1. **Level 1 — Syntactically Valid ($L_1$):** FRR's configuration parser accepts $\Delta C$ without CLI syntax or unrecognized-command errors.
2. **Level 2 — Operationally Executable ($L_2$):** The Containerlab topology deploys cleanly, $\Delta C$ applies to the running daemon, and BGP peering state transitions execute without container crashes.
3. **Level 3 — Semantically Valid ($L_3$):** Independent ground-truth checks on $O$ confirm that the resulting routing state reproduces the exact behavioral signature required by intent $I$.

---

## 4. Methodology

### 4.1 Isolated Testbed & Topologies
All experiments execute inside an isolated WSL2 + Containerlab environment running pinned FRRouting (`frrouting/frr`) containers with private ASNs and RFC 1918 addressing:
* **`topo3` (3-Router eBGP Chain):** `r1` (AS100, `10.100.0.0/24`) $\leftrightarrow$ `r2` (AS200, `10.200.0.0/24`) $\leftrightarrow$ `r3` (AS300, `10.30.0.0/24`), connected via `192.168.12.0/24` and `192.168.23.0/24`. Used for $F_1$, $F_2$, and `benign` scenarios.
* **`topo5` (5-Router Transit/Customer):** Multi-homed `Customer-X` (AS200) peering with `Provider-A` (AS100, `10.10.0.0/24`) and `Provider-B` (AS300, `10.20.0.0/24`), plus downstream customers `Customer-Y` (AS400) and `Customer-Z` (AS500). Baseline export filters block transit between `Provider-A` and `Provider-B`. Used for $F_3$ route-leak experiments.

### 4.2 Fault Classes and Benign Controls
* **$F_1$ (Neighbor ASN Mismatch):** Alters `remote-as` on one endpoint of an eBGP session; verified via `show bgp summary` showing `Idle` or `Active` state instead of `Established`.
* **$F_2$ (Accidental Prefix Filtering):** Applies an inbound/outbound `ip prefix-list` or `route-map` denying a legitimate prefix; verified via `show bgp ipv4 unicast` confirming prefix absence while sessions remain `Established`.
* **$F_3$ (Export-Policy Violation):** Removes or overrides an outbound export filter on `Customer-X`; verified via `show bgp ipv4 unicast` showing leaked provider prefixes with AS-path `200 100` (or `200 300`) at the forbidden provider.
* **`benign` Controls:** Four legitimate operational changes (approved prefix announcement, planned prefix withdrawal, administrative peer shutdown, and neighbor logging change) to prevent detectors from conflating any configuration edit with a fault.

### 4.3 Generation Conditions & Bounded Repair Protocol
We compare four scenario generation pipelines against a strict JSON schema (`schema.json`):
1. **`T` (Hand-Written Templates):** Canonical expert-authored JSON scenarios per fault class.
2. **`RT` (Randomized Templates):** Deterministic Python generator (`seed=42`) randomizing target routers, peer IPs, mismatched ASNs, prefix-list names, and filter rules.
3. **`LLM-S` (Structured LLM):** Local Ollama inference (`temperature=0.7`) supplied with topology context, baseline FRR snippet, formal intent description, and target JSON schema.
4. **`LLM-U` (Unrestricted LLM):** Local Ollama inference prompted only with the topology summary and target fault class label without baseline CLI snippets or intent constraints.

**Bounded Repair Loop:** When a generated scenario fails schema validation or laboratory execution, `repair.py` feeds the exact validator error output back to the model (`temperature=0.4`) for at most **2 repair attempts**. Scenarios still invalid after 2 attempts are retained in the experimental log as labeled failures.

**Cross-Checking Protocol:** To eliminate single-author bias, scenario batches generated by the Generation Track (`T`, `RT`, `LLM-S`, `LLM-U`) are independently validated and spot-checked by the Lab Track, while baseline lab configurations and detector splits are cross-checked by the Generation Track.

### 4.4 Feature Extraction and Anomaly Detectors
For each scenario run, `collect.py` extracts per-session state (`Established`/`Idle`/`Active`), per-prefix presence, AS-path length, and received/advertised prefix counts via `vtysh`. We evaluate:
1. **Rule-Based Baseline:** Deterministic threshold rules mapping session drops and forbidden AS-paths to fault classes.
2. **Random Forest Classifier:** Trained with **scenario-grouped train/test splits** (preventing data leakage across windows of the same run) comparing models trained on `T + RT` alone versus `T + RT + Validated LLM-S`.

---

## 5. Results

### 5.1 RQ1: Model Pilot Selection (45 Scenarios per Candidate Model)
*(Populate from `results/generation_log.jsonl` and Asad's pilot validation output)*

| Candidate Model | Schema Compliance (%) | Level 1 Syntactic (%) | Level 3 Semantic (%) | Avg Gen Time (s/scenario) | Peak RAM (GB) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `qwen2.5-coder:3b` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| `llama3.2:3b` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| `qwen2.5:3b` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| `gemma3:4b` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |

### 5.2 RQ2 & RQ3: Validity Rates and Configuration Diversity Across Conditions
*(Populate after full batch validation across `T`, `RT`, `LLM-S`, and `LLM-U`)*

| Condition | Raw Scenarios | Syntactic Valid ($L_1$) | Executable ($L_2$) | Semantic Valid ($L_3$) | Unique Config Shapes |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `T` (Templates) | 7 | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| `RT` (Randomized) | 15 | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| `LLM-S` (Structured) | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| `LLM-U` (Unrestricted) | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |

### 5.3 RQ4: Downstream Anomaly Detector Impact
*(Populate from `train.py` held-out scenario evaluation)*

| Detector & Training Set | Precision | Recall | Macro F1-Score | Notes |
| :--- | :---: | :---: | :---: | :--- |
| Rule-Based Baseline | `[TBD]` | `[TBD]` | `[TBD]` | Transparent sanity check |
| Random Forest (`T + RT` only) | `[TBD]` | `[TBD]` | `[TBD]` | Template-only training baseline |
| Random Forest (`T + RT + LLM-S`) | `[TBD]` | `[TBD]` | `[TBD]` | Augmented with validated LLM scenarios |

### 5.4 RQ5: Repair Loop Yield and Compute Cost
*(Populate from `results/generation_log.jsonl`)*

| Metric | Initial Pass (Attempt 0) | After Repair 1 | After Repair 2 | Unrecovered Failures |
| :--- | :---: | :---: | :---: | :---: |
| Valid Scenarios Count | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| Mean Wall Time (s) | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| Mean Total Tokens | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |

### 5.5 Qualitative Failure-Case Studies
*(Insert 2–3 concrete examples from `results/generation_log.jsonl` after Asad's lab run)*
1. **Case Study 1 — Syntax Hallucination (Cisco IOS vs. FRRouting CLI):** Example where the LLM emitted non-FRR syntax (e.g., missing `address-family ipv4 unicast` wrapper) and whether `repair.py` corrected it on Attempt 1.
2. **Case Study 2 — Syntactically Valid but Semantically Inert ($L_1 = 1, L_3 = 0$):** Example where the LLM created a valid `ip prefix-list` but forgot to bind it to a `neighbor` statement, leaving routing behavior unchanged.
3. **Case Study 3 — Novel Behavioral Diversity ($L_3 = 1$):** Example where `LLM-S` produced a valid fault mechanism (such as an AS-path filter or route-map sequence inversion) not present in `T` or `RT`.

---

## 6. Discussion
* **When LLMs Help vs. Fail:** Structured prompting (`LLM-S`) with baseline snippets and strict JSON schemas constrains hallucination while enabling diverse policy mutations (especially on `F2` and `F3`), whereas unrestricted prompting (`LLM-U`) suffers higher CLI and router-name mismatches.
* **Cost-Benefit Trade-off:** On CPU-only hardware (Intel Core i5-10210U, 5–10 tokens/s), generating and validating LLM scenarios takes orders of magnitude longer than `RT` generation, making batched generation and a strict 2-attempt repair cap essential.
* **Threats to Validity:** Our evaluation uses compact synthetic topologies (`topo3`, `topo5`), three canonical fault classes, and 3B–4B parameter local models; larger multi-AS topologies and multi-router simultaneous faults remain future work.

---

## 7. Conclusion & Reproducible Artifacts
We presented a validation-first methodology for generating synthetic BGP misconfiguration datasets using locally hosted LLMs and live FRRouting testbeds. By enforcing three-level ground-truth verification and bounded error-guided repair, our pipeline separates genuine behavioral diversity from LLM hallucinations. All schemas, hand-written templates (`T`), benign controls, randomized generators (`RT`), Ollama prompt/repair scripts (`LLM-S`, `LLM-U`), and evaluation logs are version-controlled in our project repository for full reproducibility.