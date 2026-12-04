import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from jsonschema import validate

from generate import call_ollama, extract_json_object, SCHEMA_PATH, LOG_PATH

MAX_REPAIR_ATTEMPTS = 2

def build_repair_prompt(scenario: dict, validator_error: str, attempt: int) -> str:
    return f"""Your previous FRRouting BGP configuration scenario failed validation (Attempt {attempt}/{MAX_REPAIR_ATTEMPTS}).

Original Scenario JSON:
{json.dumps(scenario, indent=2)}

Validator Error / Failure Reason:
{validator_error}

Fix ONLY the `config_change` (and `expected_observations` if needed) so the configuration is valid FRRouting vtysh syntax and reproduces the intended fault ({scenario['fault_class']}).
Keep `scenario_id`, `condition`, `fault_class`, `topology`, and `router` unchanged.
Return ONLY valid JSON with no markdown or extra text."""

def repair_scenario_file(scenario_path: Path, validator_error: str, model: str, host: str) -> bool:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema = json.load(f)
    with open(scenario_path, "r", encoding="utf-8") as f:
        current_sc = json.load(f)

    for attempt in range(1, MAX_REPAIR_ATTEMPTS + 1):
        prompt = build_repair_prompt(current_sc, validator_error, attempt)
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": "repair",
            "attempt": attempt,
            "model": model,
            "scenario_id": current_sc["scenario_id"],
            "validator_error": validator_error,
            "repaired_schema_valid": False,
        }
        try:
            res = call_ollama(model=model, prompt=prompt, host=host, temperature=0.4)
            repaired = extract_json_object(res["response_text"])
            repaired["scenario_id"] = current_sc["scenario_id"]
            repaired["condition"] = current_sc["condition"]
            repaired["fault_class"] = current_sc["fault_class"]
            repaired["topology"] = current_sc["topology"]
            repaired["router"] = current_sc["router"]

            validate(instance=repaired, schema=schema)
            log_entry["repaired_schema_valid"] = True
            log_entry["wall_time_sec"] = res["wall_time_sec"]

            repaired_path = scenario_path.with_name(f"{scenario_path.stem}_repair{attempt}.json")
            with open(repaired_path, "w", encoding="utf-8") as out:
                json.dump(repaired, out, indent=2)

            with open(LOG_PATH, "a", encoding="utf-8") as lf:
                lf.write(json.dumps(log_entry) + "\n")

            print(f"[REPAIRED] Saved {repaired_path.name} on attempt {attempt}")
            return True

        except Exception as err:
            log_entry["error"] = str(err)
            with open(LOG_PATH, "a", encoding="utf-8") as lf:
                lf.write(json.dumps(log_entry) + "\n")
            print(f"[FAIL] Repair attempt {attempt} failed: {err}")

    print(f"[FINAL FAIL] {scenario_path.name} exceeded {MAX_REPAIR_ATTEMPTS} repair attempts.")
    return False

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bounded 2-attempt LLM scenario repair.")
    parser.add_argument("--scenario", required=True, help="Path to failed scenario JSON")
    parser.add_argument("--error", required=True, help="Validator error message")
    parser.add_argument("--model", default="qwen2.5-coder:3b")
    parser.add_argument("--host", default="http://localhost:11434")
    args = parser.parse_args()

    repair_scenario_file(Path(args.scenario), args.error, args.model, args.host)