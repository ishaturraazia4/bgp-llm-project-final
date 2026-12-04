Evaluating Local Small Language Models for Automated BGP Misconfiguration Generation and Anomaly DetectionAuthors: Asad Ullah, Isha Tur RaaziaAffiliation: Department of Software Engineering, University of Engineering and Technology (UET), Lahore, PakistanAn end-to-end experimental pipeline pairing locally hosted 3B-parameter Large Language Models (via Ollama) with an automated Containerlab and FRRouting (FRR) control-plane verification testbed to synthesize, repair, and benchmark Border Gateway Protocol (BGP) misconfiguration scenarios for machine-learning anomaly detection.Key FindingsComplexity Cliff Across Fault Classes: Under structured prompting (LLM-S), both llama3.2:3b and qwen2.5-coder:3b achieve 85.7%–100.0% Pass@3 on single-line neighbor ASN mismatches (F1), but drop to 0.0%–42.9% on multi-step inbound prefix filters (F2) and 0.0%–20.0% on outbound export-policy route leaks (F3).Static Syntax Validation Is Insufficient: 40.0% of F3 attempts and 100.0% of qwen2.5-coder:3b unrestricted (LLM-U) attempts pass FRRouting vtysh syntax checks yet fail semantically (producing orphan policy definitions or semantic no-ops), confirming the necessity of live control-plane verification.Downstream Detector Generalization: Random Forest classifiers trained strictly on template (T, RT) and benign scenarios generalize with 1.00 F1-score to validated LLM-S faults on both topo3 (20/20) and topo5 (1/1).Repository Structurebgp-llm-project/
├── lab/
│   ├── topo3.clab.yml             # 3-router eBGP chain topology (r1, r2, r3)
│   ├── topo5.clab.yml             # 5-router transit/customer topology (pa, pb, cx, cy, cz)
│   ├── configs/                   # Baseline FRR configs for topo3
│   └── configs_topo5/             # Baseline FRR configs for topo5 (with ONLY_OWN export filter)
├── scenarios/
│   ├── schema.json                # Strict JSON Schema contract for all scenario specifications
│   ├── templates/                 # Hand-written gold-standard fault templates (T-F1, T-F2, T-F3)
│   ├── benign/                    # Legitimate operational change controls (T-benign-001..004)
│   ├── randomized/                # Parameter-randomized template scenarios (RT-F1..RT-F3)
│   └── llm/                       # Generated LLM-S and LLM-U scenario JSONs
├── src/
│   ├── check_schema.py            # Local JSON Schema validator across all scenario directories
│   ├── generate_rt.py             # Deterministic randomized template generator (seed=42)
│   ├── prompts.py                 # Topology contexts and structured (LLM-S) / unrestricted (LLM-U) prompts
│   ├── generate.py                # Zero-dependency Ollama scenario generator with JSONL cost logging
│   ├── repair.py                  # Bounded 2-attempt validator-guided LLM repair loop
│   └── make_figures.py            # Zero-dependency PDF vector figure generator for the IEEE paper
├── results/
│   └── generation_log.jsonl       # Complete audit log of latency, token counts, and pass/fail verdicts
└── paper/
    ├── main.tex                   # Final IEEEtran conference manuscript
    ├── research_report_draft.md   # Markdown research report synchronized with final RQ1–RQ5 tables
    ├── fig1_validity_gap.pdf      # Syntax validity vs. Semantic Pass@1 / Pass@3 chart
    └── fig2_cpu_cost.pdf          # CPU-only wall time per run vs. per valid scenario chart
Emulated Topologies & Fault Taxonomy1. Network Topologiestopo3 (3-Router eBGP Chain): r1 (AS 100, 10.100.0.0/24) $\leftrightarrow$ r2 (AS 200, 10.200.0.0/24) $\leftrightarrow$ r3 (AS 300, 10.30.0.0/24). Used for F1, F2, and benign experiments.topo5 (5-Router Transit/Customer): Customer cx (AS 300, 10.30.0.0/24) dual-homed to providers pa (AS 100, 10.10.0.0/24) and pb (AS 200, 10.20.0.0/24), with leaf customers cy (AS 400) and cz (AS 500). In baseline, cx enforces ip prefix-list ONLY_OWN out toward pa and pb to prevent transit leaks. Used for F3 experiments.2. Fault Classes & Generation ConditionsFault Classes:F1 (Neighbor ASN Mismatch): Modifies remote-as on one side of an eBGP session so peering remains Idle/Active.F2 (Inbound Prefix Filtering): Applies an inbound/outbound ip prefix-list or route-map blocking a legitimate prefix while keeping sessions Established.F3 (Export-Policy Route Leak): Removes or overrides ONLY_OWN on cx, leaking 10.10.0.0/24 to pb with AS-path 300 100.benign: Safe operational changes (prefix additions/withdrawals, logging updates) verifying detector specificity.Generation Conditions: T (Hand-Written Templates), RT (Randomized Templates), LLM-S (Structured Prompting with baseline FRR snippets and JSON schema), and LLM-U (Unrestricted Prompting).Quickstart & ReproductionPrerequisitesGeneration & Figure Scripts: Python 3.10+ and jsonschema (pip install jsonschema). All Ollama API calls (src/generate.py, src/repair.py) and figure rendering (src/make_figures.py) use Python's standard library with zero external dependencies.Live Control-Plane Lab: Linux / WSL2 with Containerlab, Docker (frrouting/frr:latest), and Ollama (llama3.2:3b, qwen2.5-coder:3b).1. Validate All Scenario JSONs Against Schemapython src/check_schema.py
2. Regenerate Randomized Templates (RT)python src/generate_rt.py
3. Generate LLM Scenarios via Local Ollama# Structured prompting (LLM-S)
python src/generate.py --models llama3.2:3b qwen2.5-coder:3b --condition LLM-S --per-class 7

# Unrestricted prompting (LLM-U)
python src/generate.py --models llama3.2:3b qwen2.5-coder:3b --condition LLM-U --per-class 3
4. Run Bounded 2-Attempt Repair on a Failed Scenariopython src/repair.py --scenario scenarios/llm/qwen2.5-coder_3b__LLM-S-F2-001.json --error "Prefix 10.100.0.0/24 still present in r2 BGP RIB" --model qwen2.5-coder:3b
5. Regenerate Paper Vector Figures & Compile IEEE PDFpython src/make_figures.py
cd paper && pdflatex main.tex && pdflatex main.tex
CitationIf you use this benchmark, schema, or experimental pipeline in your research, please cite:@inproceedings{ullah2026bgp_llm,
  title     = {Evaluating Local Small Language Models for Automated BGP Misconfiguration Generation and Anomaly Detection},
  author    = {Ullah, Asad and Raazia, Isha Tur},
  booktitle = {Department of Software Engineering Research Report},
  institution = {University of Engineering and Technology (UET), Lahore},
  year      = {2026}
}
