import json
import sys
from pathlib import Path
from jsonschema import validate, ValidationError

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "scenarios" / "schema.json"

def verify_scenario(scenario_path: Path) -> bool:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema = json.load(f)
    with open(scenario_path, "r", encoding="utf-8") as f:
        instance = json.load(f)

    try:
        validate(instance=instance, schema=schema)
        print(f"[PASS] {scenario_path.name} matches schema.json")
        return True
    except ValidationError as e:
        print(f"[FAIL] {scenario_path.name}: {e.message}")
        return False

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python src/check_schema.py <path_to_scenario.json>")
        sys.exit(1)
    success = verify_scenario(Path(sys.argv[1]))
    sys.exit(0 if success else 1)