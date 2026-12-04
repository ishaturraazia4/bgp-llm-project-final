# Evaluating Local Small Language Models for Automated BGP Misconfiguration Generation and Anomaly Detection

**Authors:** Asad Ullah, Isha Tur Raazia  
**Affiliation:** Department of Software Engineering, University of Engineering and Technology (UET), Lahore, Pakistan  

---

## Abstract
Generating realistic, ground-truth Border Gateway Protocol (BGP) misconfiguration datasets for anomaly detection is labor-intensive and error-prone. While Large Language Models (LLMs) offer a promising path toward automated fault synthesis, the reliability of lightweight, locally hosted 3B-parameter models on real routing control planes remains underexplored. We present an automated evaluation pipeline combining local Ollama inference (`llama3.2:3b` and `qwen2.5-coder:3b`) with Containerlab and FRRouting (FRR) across two topologies: a 3-router chain (`topo3`) and a 5-router provider-customer topology (`topo5`). We evaluate four scenario-generation conditions—Static Templates (`T`), Randomized Templates (`RT`), Structured LLM Prompting (`LLM-S`), and Unrestricted LLM Prompting (`LLM-U`)—across three fault classes of increasing complexity: `F1` (Neighbor ASN Mismatch), `F2` (Inbound Prefix Filtering), and `F3` (Outbound Export-Policy Route Leak). Our results reveal a sharp complexity cliff: under `LLM-S`, both models achieve 85.7–100.0% Pass@3 on single-line `F1` edits, but drop to 0.0–42.9% on multi-step `F2` policies and 0.0–20.0% on `F3` route leaks, while `LLM-U` achieves 0.0% semantic validity (0/6). Crucially, 40.0% of `F3` attempts and 100.0% of `qwen2.5-coder:3b` `LLM-U` attempts pass FRR syntax checks yet fail semantically, demonstrating that static syntax validation is insufficient without live control-plane verification. Finally, Random Forest detectors trained on template and benign scenarios generalize with 1.00 F1 to validated LLM-generated faults on both `topo3` (20/20) and `topo5` (1/1).

---

## 1. Introduction
Border Gateway Protocol (BGP) misconfigurations—including neighbor session misconfigurations, accidental prefix filtering, and valley-free export-policy violations (route leaks)—remain a leading cause of Internet reachability outages. Training and benchmarking machine-learning (ML) detectors for BGP anomalies requires labeled datasets that capture real control-plane state transitions. Manual template authoring scales poorly, while purely synthetic feature perturbation lacks operational realism.

Recent work explores using Large Language Models (LLMs) to synthesize network configurations and fault scenarios. However, cloud-hosted frontier models introduce cost, privacy, and reproducibility barriers. In this paper, we empirically evaluate whether small, locally hosted 3B-parameter models running on CPU-only hardware can reliably generate valid FRRouting (FRR) BGP faults when paired with an automated Containerlab verification and repair loop:
* **RQ1 (Validity):** How accurately do local 3B models generate syntactically and semantically valid BGP faults across increasing policy complexity (`F1`–`F3`) and prompting structure (`LLM-S` vs. `LLM-U`)?
* **RQ2 (Repair Effectiveness):** To what extent does feeding live `vtysh` CLI errors and control-plane oracle feedback back to the model improve Pass@3 over Pass@1?
* **RQ3 (Diversity):** How does the configuration diversity of validated LLM outputs (`LLM-S`) compare against static (`T`) and randomized (`RT`) templates?
* **RQ4 (Detector Generalization):** Does an ML detector trained on template and benign scenarios generalize to validated LLM-generated faults?
* **RQ5 (Cost):** What is the token and wall-clock time cost per valid scenario on CPU-only local inference?

---

## 2. Related Work
Automated BGP fault and configuration testing has historically relied on static verification and grammar-based fuzzing. Most closely related to our work is **BGPFuzz** [1], which introduces grammar-aware, stateful configuration fuzzing for BGP in GNS3 on Cisco IOS to uncover protocol and implementation bugs. While BGPFuzz mutates configurations via formal grammar rules, our study conducts a controlled empirical comparison of *locally hosted 3B LLMs* (`LLM-S`, `LLM-U`) against static (`T`) and randomized (`RT`) templates on containerized FRRouting [2, 3], pairing generation with a closed-loop CLI repair oracle and downstream ML anomaly-detector evaluation.

---

## 3. Problem Formulation
We formalize a BGP fault scenario as a 6-tuple $S = (T, C_0, I, \Delta C, O, R)$, where $T$ is the emulated network topology, $C_0$ is the converged baseline router configuration, $I$ is the intended routing policy, $\Delta C$ is a bounded configuration mutation proposed for a target router, $O$ is the observed post-mutation control-plane state, and $R \in \{\text{PASS}, \text{FAIL}\}$ is the independent oracle verdict. A fault is defined strictly relative to intent $I$: the LLM's natural-language description is never used as ground truth. Every generated scenario is labeled across three correctness levels:
1. **Syntactically Valid:** FRR `vtysh` accepts $\Delta C$ without syntax or unknown-command errors.
2. **Operationally Executable:** The lab runs cleanly, $\Delta C$ applies, and BGP peering state transitions execute.
3. **Semantically Valid:** The live control-plane state $O$ violates intent $I$ in the exact manner required by the target fault class.

---

## 4. Methodology and Experimental Setup

### 4.1 Emulated Topologies and Fault Classes
All experiments run in an isolated WSL2 environment using Containerlab [3] and FRRouting (`frrouting/frr:latest`, version `8.4_git`) [2] on a 16 GB RAM laptop (Intel Core i5-10210U, CPU-only Ollama inference):
* **`topo3` (3-Router Chain):** `r1` (AS 100, `10.100.0.0/24`) — `r2` (AS 200, `10.200.0.0/24`) — `r3` (AS 300, `10.30.0.0/24`). Used for **F1 (ASN Mismatch)** and **F2 (Inbound Prefix Filtering)** on `r2`.
* **`topo5` (5-Router Provider-Customer):** Customer `cx` (AS 300) dual-homed to providers `pa` (AS 100, `10.10.0.0/24`) and `pb` (AS 200, `10.20.0.0/24`), with leaf customers `cy` (AS 400) and `cz` (AS 500). In baseline, `cx` enforces an outbound `ONLY_OWN` prefix-list preventing transit. Used for **F3 (Export-Policy Route Leak)**.

### 4.2 Generation Conditions, Verification, and Cross-Checking
We compare four conditions: **T** (hand-written gold-standard templates), **RT** (parameter-randomized templates), **LLM-S** (Ollama at $T = 0.7$ with topology context, baseline FRR snippet, and strict JSON schema), and **LLM-U** (unrestricted natural-language prompt with no schema or baseline snippet). For `LLM-S`, each trial resets routers via `frr-reload.py`, applies $\Delta C$ via `vtysh`, and checks live JSON control-plane state against deterministic oracles (`F1`: `r1` down, `r3` up; `F2`: `10.100.0.0/24` absent on `r2`, sessions up; `F3`: `10.10.0.0/24` present on `pb` with AS-path `300 100`). Failed attempts trigger up to 2 automated repair iterations containing raw `vtysh` output and oracle failure reasons. To prevent self-confirmation bias, generated scenario batches and labels were independently cross-checked between the two authors.

---

## 5. Experimental Results

### 5.1 Validity, Prompt Structure, and Repair (RQ1 & RQ2)
Across 38 `LLM-S` pilot runs, both models excel on single-line `F1` edits (100.0% for `llama3.2:3b`, 85.7% for `qwen2.5-coder:3b`), but degrade sharply on multi-step policies. On `F2`, CLI repair feedback lifted `llama3.2:3b` from 28.6% (Pass@1) to 42.9% (Pass@3), whereas `qwen2.5-coder:3b` failed all 7 runs. On `F3`, both models reached 40.0% Attempt-1 syntax validity, yet `llama3.2:3b` scored 0.0% Pass@3 and `qwen2.5-coder:3b` scored 20.0% (1/5). Under unrestricted prompting (`LLM-U`, 6 trials), **0/6 (0.0%)** achieved semantic validity and **0/6** complied with JSON schema.

| Model | Fault | Runs | Syntax OK (Att 1) | Pass@1 | Pass@3 | Avg Att. |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `llama3.2:3b` | F1 | 7 | 100.0% | 100.0% | 100.0% | 1.00 |
| `llama3.2:3b` | F2 | 7 | 28.6% | 28.6% | 42.9% | 2.29 |
| `llama3.2:3b` | F3 | 5 | 40.0% | 0.0% | 0.0% | 3.00 |
| `qwen2.5-coder:3b` | F1 | 7 | 85.7% | 85.7% | 85.7% | 1.29 |
| `qwen2.5-coder:3b` | F2 | 7 | 0.0% | 0.0% | 0.0% | 3.00 |
| `qwen2.5-coder:3b` | F3 | 5 | 40.0% | 20.0% | 20.0% | 2.60 |

### 5.2 Qualitative Failure Taxonomy
1. **Vendor Syntax Bleed:** Unanchored prompts caused models to emit Juniper Junos syntax (e.g., `set policy-options prefix-list ...`) instead of FRR CLI.
2. **Orphan Policy Definitions:** On `F2`, `qwen2.5-coder:3b` defined syntactically valid `ip prefix-list` rules but omitted attaching them under `router bgp 200` $\rightarrow$ `address-family ipv4 unicast`.
3. **Semantic No-Op on Export Policies:** On `F3`, models produced syntactically valid `vtysh` edits that failed to remove or override `ONLY_OWN` toward `192.168.23.1`.

### 5.3 Configuration Diversity and CPU Cost (RQ3 & RQ5)

| Condition | Total | Unique Shapes | Uniqueness |
| :--- | :---: | :---: | :---: |
| Static Templates (`T`) | 3 | 3 | 100.0% |
| Randomized Templates (`RT`) | 25 | 25 | 100.0% |
| Validated `LLM-S` (`PASS`) | 21 | 14 | 66.7% |

| Model | Fault | Total Tok. | Avg Tok. | Avg Time (s) | Valid | Time/Valid (s) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `llama3.2:3b` | F1 | 4,231 | 604 | 47.0 | 7 | 47.0 |
| `llama3.2:3b` | F2 | 15,299 | 2,186 | 188.4 | 3 | 439.7 |
| `llama3.2:3b` | F3 | 14,221 | 2,844 | 188.9 | 0 | N/A |
| `qwen2.5-coder:3b` | F1 | 6,424 | 918 | 47.9 | 6 | 55.9 |
| `qwen2.5-coder:3b` | F2 | 23,157 | 3,308 | 230.4 | 0 | N/A |
| `qwen2.5-coder:3b` | F3 | 13,795 | 2,759 | 144.7 | 1 | 723.3 |

### 5.4 Detector Generalization (RQ4)
* **`topo3` (54 scenarios: 28 F1, 14 F2, 12 benign):** Both the rule-based baseline and Random Forest achieved **1.00 macro-F1** on a 70/30 stratified scenario split (17/17). In cross-condition evaluation (trained on `T + RT + benign`, tested on 20 validated `LLM-S` scenarios: 17 F1, 3 F2), Random Forest achieved **1.00 F1** (20/20). Top feature importances were `total_routes_r1` (0.1785), `established_count` (0.1690), and `total_routes_r3` (0.1595).
* **`topo5` (13 scenarios: 7 F3, 6 benign):** Both the rule-based baseline (13/13) and Random Forest (70/30 split, 4/4) achieved **1.00 macro-F1**. In cross-condition evaluation (trained on `T + RT + benign`, tested on the validated `LLM-S` F3 scenario), Random Forest achieved **1.00 F1** (1/1).

---

## 6. Discussion and Threats to Validity
The 1.00 F1 detector scores on `topo3` and `topo5` should not be interpreted as solving BGP anomaly detection in general; rather, they demonstrate that in clean emulated topologies, `F1`, `F2`, and `F3` produce separable control-plane signatures and that template-trained detectors transfer cleanly to validated LLM faults. Key threats to validity include: (1) modest sample sizes per cell (5–7 trials) constrained by CPU-only inference latency; (2) evaluation limited to 3B-parameter local models; and (3) absence of background Internet routing churn or multi-path flap noise.

---

## 7. Conclusion
We built and evaluated an end-to-end Containerlab/FRR pipeline for automated BGP fault generation using local 3B LLMs. While lightweight models reliably synthesize single-line session faults (`F1`), they struggle with multi-step inbound and outbound routing policies (`F2`, `F3`) and fail completely under unrestricted prompting (`LLM-U`), frequently producing syntactically valid but semantically inert configurations. Pairing LLM generation with live control-plane verification is therefore essential for trustworthy synthetic routing datasets.

---

## References
1. C. Zhang, A. Pasdar, and V.-T. Pham, "BGPFuzz: Automated Configuration Fuzzing of the Border Gateway Protocol," *arXiv preprint arXiv:2512.05358*, Dec. 2025.
2. FRRouting Project, "FRRouting User Guide," https://docs.frrouting.org/, 2026.
3. Containerlab, "Container-based Networking Labs," https://containerlab.dev/, 2026.