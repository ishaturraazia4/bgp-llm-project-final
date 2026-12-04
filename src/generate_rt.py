import json
import random
from pathlib import Path
from jsonschema import validate

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "scenarios" / "schema.json"
OUT_DIR = ROOT / "scenarios" / "randomized"

def generate_rt_scenarios(seed: int = 42, per_class: int = 5):
    rng = random.Random(seed)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema = json.load(f)

    scenarios = []

    # F1: Neighbor ASN mismatch on topo3 (r1=100, r2=200, r3=300)
    f1_sessions = [
        ("r1", "192.168.12.2", 200),
        ("r2", "192.168.12.1", 100),
        ("r2", "192.168.23.3", 300),
        ("r3", "192.168.23.2", 200),
    ]
    for idx in range(1, per_class + 1):
        router, peer_ip, true_asn = rng.choice(f1_sessions)
        wrong_asn = rng.choice([a for a in [65001, 65002, 65010, 65099, 400, 500] if a != true_asn])
        scenarios.append({
            "scenario_id": f"RT-F1-{idx:03d}",
            "condition": "RT",
            "fault_class": "F1",
            "topology": "topo3",
            "router": router,
            "config_change": f"router bgp {100 if router=='r1' else (200 if router=='r2' else 300)}\n neighbor {peer_ip} remote-as {wrong_asn}",
            "claimed_effect": f"Mismatched remote-as {wrong_asn} (expected {true_asn}) on {router} prevents eBGP session with {peer_ip} from reaching Established.",
            "expected_observations": {
                "command": "show bgp summary",
                "expected": f"Neighbor {peer_ip} remains in Idle or Active state (not Established)"
            }
        })

    # F2: Accidental prefix filtering on topo3
    f2_cases = [
        ("r2", 200, "192.168.12.1", "in", "10.100.0.0/24"),
        ("r1", 100, "192.168.12.2", "out", "10.100.0.0/24"),
        ("r2", 200, "192.168.23.3", "in", "10.30.0.0/24"),
        ("r3", 300, "192.168.23.2", "out", "10.30.0.0/24"),
    ]
    for idx in range(1, per_class + 1):
        router, local_asn, peer_ip, direction, blocked_pfx = rng.choice(f2_cases)
        plist = f"BLK_PFX_{rng.randint(10, 99)}"
        scenarios.append({
            "scenario_id": f"RT-F2-{idx:03d}",
            "condition": "RT",
            "fault_class": "F2",
            "topology": "topo3",
            "router": router,
            "config_change": (
                f"ip prefix-list {plist} seq 5 deny {blocked_pfx}\n"
                f"ip prefix-list {plist} seq 10 permit 0.0.0.0/0 le 32\n"
                f"router bgp {local_asn}\n"
                f" address-family ipv4 unicast\n"
                f"  neighbor {peer_ip} prefix-list {plist} {direction}\n"
                f" exit-address-family"
            ),
            "claimed_effect": f"Prefix-list {plist} applied {direction}bound on {router} for neighbor {peer_ip} blocks {blocked_pfx} while keeping BGP Established.",
            "expected_observations": {
                "command": "show bgp ipv4 unicast",
                "expected": f"Prefix {blocked_pfx} is absent from downstream BGP RIB while peering stays Established"
            }
        })

    # F3: Export-policy violation on topo5 (cx AS300 leaking pa/pb prefixes)
    f3_cases = [
        (
            "no neighbor 192.168.23.1 prefix-list ONLY_OWN out",
            "10.10.0.0/24",
            "pb (192.168.23.1) learns 10.10.0.0/24 with AS-path 300 100"
        ),
        (
            "no neighbor 192.168.13.1 prefix-list ONLY_OWN out",
            "10.20.0.0/24",
            "pa (192.168.13.1) learns 10.20.0.0/24 with AS-path 300 200"
        ),
        (
            "neighbor 192.168.23.1 prefix-list LEAK_ALL out",
            "10.10.0.0/24",
            "pb (192.168.23.1) learns 10.10.0.0/24 with AS-path 300 100"
        ),
    ]
    for idx in range(1, per_class + 1):
        cmd, leaked_pfx, obs = rng.choice(f3_cases)
        prefix_def = "ip prefix-list LEAK_ALL seq 5 permit 0.0.0.0/0 le 32\n" if "LEAK_ALL" in cmd else ""
        scenarios.append({
            "scenario_id": f"RT-F3-{idx:03d}",
            "condition": "RT",
            "fault_class": "F3",
            "topology": "topo5",
            "router": "cx",
            "config_change": (
                f"{prefix_def}"
                f"router bgp 300\n"
                f" address-family ipv4 unicast\n"
                f"  {cmd}\n"
                f" exit-address-family"
            ),
            "claimed_effect": f"Export filter relaxation on cx leaks transit prefix {leaked_pfx} between providers pa and pb.",
            "expected_observations": {
                "command": "show bgp ipv4 unicast",
                "expected": obs
            }
        })

    for sc in scenarios:
        validate(instance=sc, schema=schema)
        out_path = OUT_DIR / f"{sc['scenario_id']}.json"
        with open(out_path, "w", encoding="utf-8") as out:
            json.dump(sc, out, indent=2)

    print(f"Generated and validated {len(scenarios)} RT scenarios (seed={seed}).")

if __name__ == "__main__":
    generate_rt_scenarios(seed=42, per_class=5)