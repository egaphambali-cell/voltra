"""Run the generator over test profiles and report pass rate, attempts and latency.

Usage: python evaluate.py

- Results are saved after every profile in evaluation_results.json.
- Re-running only retries profiles that have no model response yet (API errors),
  so you can continue the next day if the free-tier daily quota runs out.
- Delete evaluation_results.json to start a fresh evaluation.
- Free API tiers have rate limits, so a pause is added between calls
  (EVAL_SLEEP seconds, default 15).
"""
import json
import os
import time

from generator import DailyQuotaExceeded, generate_program

RESULTS_FILE = "evaluation_results.json"

PROFILES = [
    {"level": "Beginner", "goal": "Build muscle", "days": 3, "equipment": "Full gym", "limits": ""},
    {"level": "Beginner", "goal": "Lose fat", "days": 2, "equipment": "Dumbbells only", "limits": ""},
    {"level": "Beginner", "goal": "Strength", "days": 3, "equipment": "No equipment", "limits": ""},
    {"level": "Beginner", "goal": "Build muscle", "days": 4, "equipment": "Full gym", "limits": "knee pain during deep squats"},
    {"level": "Intermediate", "goal": "Build muscle", "days": 4, "equipment": "Full gym", "limits": ""},
    {"level": "Intermediate", "goal": "Strength", "days": 5, "equipment": "Full gym", "limits": "right shoulder pain during overhead press"},
    {"level": "Intermediate", "goal": "Lose fat", "days": 3, "equipment": "Dumbbells only", "limits": ""},
    {"level": "Advanced", "goal": "Build muscle", "days": 6, "equipment": "Full gym", "limits": ""},
    {"level": "Advanced", "goal": "Strength", "days": 4, "equipment": "Full gym", "limits": "lower back pain during deadlifts"},
    {"level": "Beginner", "goal": "Build muscle", "days": 6, "equipment": "No equipment", "limits": ""},
]


def load_results():
    """Return {profile_index: row} from a previous run, if any."""
    if not os.path.exists(RESULTS_FILE):
        return {}
    try:
        with open(RESULTS_FILE, encoding="utf-8") as f:
            rows = json.load(f)
        return {r["index"]: r for r in rows if isinstance(r, dict) and "index" in r}
    except (json.JSONDecodeError, OSError):
        return {}


def save_results(results):
    rows = [results[i] for i in sorted(results)]
    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


def print_summary(results):
    answered = [r for r in results.values() if r["attempts"] > 0]
    api_failed = [r for r in results.values() if r["attempts"] == 0]
    print("\n=== Summary ===")
    print(f"Profiles evaluated: {len(results)}/{len(PROFILES)}")
    if api_failed:
        print(f"Profiles with API errors (no model response, run again to retry): {len(api_failed)}")
    if not answered:
        return
    passed = sum(1 for r in answered if r["valid"])
    first_try = sum(1 for r in answered if r["valid"] and r["attempts"] == 1)
    avg_time = sum(r["seconds"] for r in answered) / len(answered)
    print(f"Passed validation: {passed}/{len(answered)} ({passed / len(answered):.0%})")
    print(f"Passed on first attempt: {first_try}/{len(answered)} ({first_try / len(answered):.0%})")
    print(f"Average time per program: {avg_time:.1f}s")


def main():
    sleep_s = float(os.getenv("EVAL_SLEEP", "15"))
    results = load_results()

    for i, profile in enumerate(PROFILES):
        done = results.get(i)
        if done and done["attempts"] > 0:
            print(f"[{i + 1}/{len(PROFILES)}] skipped (already evaluated)")
            continue
        try:
            r = generate_program(profile)
            row = {"index": i, "profile": profile, "valid": r["valid"], "attempts": r["attempts"],
                   "seconds": r["seconds"], "errors": r["errors"]}
        except DailyQuotaExceeded as exc:
            print(f"\nSTOPPED: {exc}")
            print("Progress is saved. Run `python evaluate.py` again later to continue.")
            break
        except Exception as exc:
            row = {"index": i, "profile": profile, "valid": False, "attempts": 0, "seconds": 0,
                   "errors": [str(exc)]}
            print(f"   ERROR: {exc}")
        results[i] = row
        save_results(results)
        print(f"[{i + 1}/{len(PROFILES)}] valid={row['valid']} attempts={row['attempts']} time={row['seconds']}s")
        time.sleep(sleep_s)

    print_summary(results)
    print(f"Details saved to {RESULTS_FILE}")


if __name__ == "__main__":
    main()
