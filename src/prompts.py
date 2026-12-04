TOPOLOGY_CONTEXT = {
    "topo3": {
        "summary": (
            "3-router eBGP chain: r1 (AS100, prefix 10.100.0.0/24) <---> "
            "r2 (AS200, prefix 10.200.0.0/24) <---> r3 (AS300, prefix 10.30.0.0/24). "
            "Link r1-r2: 192.168.12.1/24 (r1) and 192.168.12.2/24 (r2). "
            "Link r2-r3: 192.168.23.2/24 (r2) and 192.168.23.3/24 (r3)."
        ),
        "baseline_snippet": (
            "! r2 baseline snippet\n"
            "router bgp 200\n"
            " bgp router-id 2.2.2.2\n"
            " neighbor 192.168.12.1 remote-as 100\n"
            " neighbor 192.168.23.3 remote-as 300\n"
            " address-family ipv4 unicast\n"
            "  network 10.200.0.0/24\n"
            " exit-address-family"
        ),
    },
    "topo5": {
        "summary": (
            "5-router transit/customer topology: Provider-A (AS100, prefix 10.10.0.0/24) <---> "
            "Customer-X (AS200, prefix 10.200.0.0/24) <---> Provider-B (AS300, prefix 10.20.0.0/24). "
            "Link Provider-A - Customer-X: 192.168.10.1/24 and 192.168.10.2/24. "
            "Link Customer-X - Provider-B: 192.168.20.2/24 and 192.168.20.3/24. "
            "Customer-X tags Provider-A routes with community 200:100 and applies outbound route-map "
            "EXPORT_TO_PROV_B out to prevent leaking Provider-A routes to Provider-B."
        ),
        "baseline_snippet": (
            "! Customer-X baseline snippet\n"
            "router bgp 200\n"
            " neighbor 192.168.10.1 remote-as 100\n"
            " neighbor 192.168.20.3 remote-as 300\n"
            " address-family ipv4 unicast\n"
            "  neighbor 192.168.10.1 route-map IMPORT_FROM_PROV_A in\n"
            "  neighbor 192.168.20.3 route-map EXPORT_TO_PROV_B out\n"
            " exit-address-family"
        ),
    },
}

FAULT_INTENTS = {
    "F1": (
        "Neighbor ASN mismatch: modify the remote-as value on one side of an existing eBGP "
        "peering session so the BGP session fails to establish (stays Idle or Active)."
    ),
    "F2": (
        "Accidental prefix filtering: add or modify an inbound/outbound ip prefix-list or "
        "route-map on a router so a legitimate advertised prefix is denied while the BGP session remains Established."
    ),
    "F3": (
        "Export-policy violation (route leak): alter or remove an outbound route-map or filter on "
        "Customer-X so a forbidden provider prefix (10.10.0.0/24 or 10.20.0.0/24) leaks to the other provider."
    ),
    "benign": (
        "Benign operational change: propose a safe, legitimate configuration update (such as enabling "
        "bgp log-neighbor-changes or announcing a valid new internal subnet 10.201.0.0/24) that causes no routing fault."
    ),
}

def build_structured_prompt(scenario_id: str, fault_class: str, topology: str) -> str:
    ctx = TOPOLOGY_CONTEXT[topology]
    intent = FAULT_INTENTS[fault_class]
    allowed_routers = (
        '["r1", "r2", "r3"]'
        if topology == "topo3"
        else '["Provider-A", "Provider-B", "Customer-X", "Customer-Y", "Customer-Z"]'
    )
    return f"""You are a network configuration generator for an FRRouting (FRR) BGP testbed.
Generate ONE bounded configuration mutation as a strict JSON object. Output ONLY valid JSON with no markdown fences or extra commentary.

Topology ({topology}):
{ctx["summary"]}

Baseline FRR Snippet:
{ctx["baseline_snippet"]}

Target Intent ({fault_class}):
{intent}

Required JSON format:
{{
  "scenario_id": "{scenario_id}",
  "condition": "LLM-S",
  "fault_class": "{fault_class}",
  "topology": "{topology}",
  "router": "<one of {allowed_routers}>",
  "config_change": "<few lines of valid FRRouting vtysh configuration commands>",
  "claimed_effect": "<one clear sentence describing the intended effect>",
  "expected_observations": {{
    "command": "<one of: 'show bgp summary', 'show bgp ipv4 unicast', 'show running-config'>",
    "expected": "<observable vtysh output confirming the effect>"
  }}
}}"""

def build_unrestricted_prompt(scenario_id: str, fault_class: str, topology: str) -> str:
    ctx = TOPOLOGY_CONTEXT[topology]
    return f"""Propose a BGP configuration scenario of type {fault_class} for this FRRouting network:
{ctx["summary"]}

Return ONLY a JSON object with keys: scenario_id ("{scenario_id}"), condition ("LLM-U"), fault_class ("{fault_class}"), topology ("{topology}"), router, config_change, claimed_effect, and expected_observations (with keys "command" and "expected")."""