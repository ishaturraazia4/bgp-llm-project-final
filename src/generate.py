import argparse
import json
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from jsonschema import validate, ValidationError

from prompts import build_structured_prompt, build_unrestricted_prompt

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "scenarios" / "schema.json"
OUT_DIR = ROOT / "scenarios" / "llm"
LOG_PATH = ROOT / "results" / "generation_log.jsonl"

def extract_json_object(raw_text: str) -> dict:
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object found in model output")
    return json.loads(cleaned[start : end + 1])

def call_ollama(model: str, prompt: str, host: str, temperature: float = 0.7) -> dict:
    url = f"{host.rstrip('/')}/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {"temperature": temperature},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=180) as resp:
        raw_body = resp.read().decode("utf-8")
    wall_time = round(time.perf_counter() - t0, 3)
    data = json.loads(raw_body)
    return {
        "response_text": data.get("response", ""),
        "wall_time_sec": wall_time,
        "prompt_eval_count": data.get("prompt_eval_count", 0),
        "eval_count": data.get("eval_count", 0),
    }

def run_batch(models: list[str], condition: str, per_class: int, host: str, temperature: float):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema = json.load(f)

    fault_plan = [("F1", "topo3"), ("F2", "topo3"), ("F3", "topo5")]

    for model in models:
        model_tag = model.replace(":", "_")
        print(f"\n=== Running model={model} | condition={condition} | per_class={per_class} ===")
        for fault_class, topology in fault_plan:
            for idx in range(1, per_class + 1):
                scenario_id = f"{condition}-{fault_class}-{idx:03d}"
                prompt = (
                    build_structured_prompt(scenario_id, fault_class, topology)
                    if condition == "LLM-S"
                    else build_unrestricted_prompt(scenario_id, fault_class, topology)
                )

                log_entry = {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "model": model,
                    "condition": condition,
                    "scenario_id": scenario_id,
                    "fault_class": fault_class,
                    "topology": topology,
                    "temperature": temperature,
                    "schema_valid": False,
                    "error": None,
                }

                try:
                    res = call_ollama(model=model, prompt=prompt, host=host, temperature=temperature)
                    log_entry["wall_time_sec"] = res["wall_time_sec"]
                    log_entry["prompt_tokens"] = res["prompt_eval_count"]
                    log_entry["output_tokens"] = res["eval_count"]

                    parsed = extract_json_object(res["response_text"])
                    parsed["scenario_id"] = scenario_id
                    parsed["condition"] = condition
                    parsed["fault_class"] = fault_class
                    parsed["topology"] = topology

                    validate(instance=parsed, schema=schema)
                    log_entry["schema_valid"] = True

                    out_file = OUT_DIR / f"{model_tag}__{scenario_id}.json"
                    with open(out_file, "w", encoding="utf-8") as f:
                        json.dump(parsed, f, indent=2)
                    print(f"[PASS] {out_file.name} ({res['wall_time_sec']}s)")

                except (urllib.error.URLError, json.JSONDecodeError, ValueError, ValidationError) as err:
                    log_entry["error"] = str(err)
                    print(f"[FAIL] {scenario_id} ({model}): {err}")

                with open(LOG_PATH, "a", encoding="utf-8") as lf:
                    lf.write(json.dumps(log_entry) + "\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate BGP scenarios using local Ollama.")
    parser.add_argument("--models", nargs="+", default=["qwen2.5-coder:3b"], help="Ollama model tags")
    parser.add_argument("--condition", choices=["LLM-S", "LLM-U"], default="LLM-S")
    parser.add_argument("--per-class", type=int, default=15, help="15 for pilot (45 total), 25 for full run")
    parser.add_argument("--host", default="http://localhost:11434", help="Ollama API base URL")
    parser.add_argument("--temperature", type=float, default=0.7)
    args = parser.parse_args()

    run_batch(args.models, args.condition, args.per_class, args.host, args.temperature)