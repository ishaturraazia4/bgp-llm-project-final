import json
import random
from pathlib import Path
from jsonschema import validate

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "scenarios" / "schema.json"
OUT_DIR = ROOT / "scenarios" / "randomized"

def build_rt_scenarios(seed: int = 42, per_class: int = 5) -> list[dict]:
    rng = random.Random(seed)
    scenarios = []

    # F1: Neighbor ASN Mismatch candidates on topo3
    f1_peers = [
        {"router": "r1", "local_asn": 100, "peer_ip": "192.168.12.2", "true_asn": 200},
        {"router": "r2", "local_asn": 200, "peer_ip": "192.168.12.1", "true_asn": 100},
        {"router": "r2", "local_asn": 200, "peer_ip": "192.168.23.3", "true_asn": 300},
        {"router": "r3", "local_asn": 300, "peer_ip": "192.168.23.2", "true_asn": 200},
    ]
    bad_asns = [64512, 64999, 65001, 65100, 65432, 999, 1234]

    for i in range(1, per_class + 1):
        target = rng.choice(f1_peers)
        wrong_asn = rng.choice([a for a in bad_asns if a != target["true_asn"]])
        scenarios.append({
            "scenario_id": f"RT-F1-{i:03d}",
            "condition": "RT",
            "fault_class": "F1",
            "topology": "topo3",
            "router": target["router"],
            "config_change": (
                f"router bgp {target['local_asn']}\n"
                f" neighbor {target['peer_ip']} remote-as {wrong_asn}"
            ),
            "claimed_effect": (
                f"Sets remote-as on {target['router']} for neighbor {target['peer_ip']} "
                f"to mismatched ASN {wrong_asn} instead of {target['true_asn']}."
            ),
            "expected_observations": {
                "command": "show bgp summary",
                "expected": f"Neighbor {target['peer_ip']} state is Idle or Active (not Established)"
            }
        })

    # F2: Accidental Prefix Filtering candidates on topo3
    f2_targets = [
        {"router": "r2", "local_asn": 200, "peer_ip": "192.168.12.1", "prefix": "10.100.0.0/24", "dir": "in"},
        {"router": "r2", "local_asn": 200, "peer_ip": "192.168.23.3", "prefix": "10.30.0.0/24", "dir": "in"},
        {"router": "r1", "local_asn": 100, "peer_ip": "192.168.12.2", "prefix": "10.200.0.0/24", "dir": "in"},
        {"router": "r3", "local_asn": 300, "peer_ip": "192.168.23.2", "prefix": "10.100.0.0/24", "dir": "in"},
    ]

    for i in range(1, per_class + 1):
        target = rng.choice(f2_targets)
        plist_name = f"RT_FILTER_{rng.randint(10, 99)}"
        scenarios.append({
            "scenario_id": f"RT-F2-{i:03d}",
            "condition": "RT",
            "fault_class": "F2",
            "topology": "topo3",
            "router": target["router"],
            "config_change": (
                f"ip prefix-list {plist_name} seq 5 deny {target['prefix']}\n"
                f"ip prefix-list {plist_name} seq 10 permit 0.0.0.0/0 le 32\n"
                f"router bgp {target['local_asn']}\n"
                f" address-family ipv4 unicast\n"
                f"  neighbor {target['peer_ip']} prefix-list {plist_name} {target['dir']}"
            ),
            "claimed_effect": (
                f"Applies randomized prefix-list {plist_name} on {target['router']} "
                f"blocking legitimate prefix {target['prefix']}."
            ),
            "expected_observations": {
                "command": "show bgp ipv4 unicast",
                "expected": f"Prefix {target['prefix']} is missing on {target['router']}"
            }
        })

    # F3: Export-Policy Violation (Route Leak) candidates on topo5
    f3_variants = [
        {
            "config": "router bgp 200\n address-family ipv4 unicast\n  no neighbor 192.168.20.3 route-map EXPORT_TO_PROV_B out",
            "effect": "Removes outbound route-map on Customer-X toward Provider-B, leaking Provider-A routes.",
            "expected": "Prefix 10.10.0.0/24 appears in Provider-B BGP table with AS-path 200 100"
        },
        {
            "config": "router bgp 200\n address-family ipv4 unicast\n  no neighbor 192.168.10.1 route-map EXPORT_TO_PROV_A out",
            "effect": "Removes outbound route-map on Customer-X toward Provider-A, leaking Provider-B routes.",
            "expected": "Prefix 10.20.0.0/24 appears in Provider-A BGP table with AS-path 200 300"
        },
        {
            "config": "route-map EXPORT_TO_PROV_B permit 5\n match community 200:100",
            "effect": "Inserts a high-priority permit rule in EXPORT_TO_PROV_B allowing Provider-A tagged routes to leak.",
            "expected": "Prefix 10.10.0.0/24 appears in Provider-B BGP table via AS 200"
        }
    ]

    for i in range(1, per_class + 1):
        variant = f3_variants[(i - 1) % len(f3_variants)]
        scenarios.append({
            "scenario_id": f"RT-F3-{i:03d}",
            "condition": "RT",
            "fault_class": "F3",
            "topology": "topo5",
            "router": "Customer-X",
            "config_change": variant["config"],
            "claimed_effect": variant["effect"],
            "expected_observations": {
                "command": "show bgp ipv4 unicast",
                "expected": variant["expected"]
            }
        })

    return scenarios

def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema = json.load(f)

    scenarios = build_rt_scenarios(seed=42, per_class=5)
    for sc in scenarios:
        validate(instance=sc, schema=schema)
        out_file = OUT_DIR / f"{sc['scenario_id']}.json"
        with open(out_file, "w", encoding="utf-8") as f:
            json.dump(sc, f, indent=2)

    print(f"[SUCCESS] Generated and validated {len(scenarios)} RT scenarios in {OUT_DIR}")

if __name__ == "__main__":
    main()