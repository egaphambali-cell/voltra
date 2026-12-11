"""Rule-based validation and safety checks for AI-generated programs."""

LEVEL_DAY_SET_CAP = {"Beginner": 20, "Intermediate": 26, "Advanced": 32}
LEVEL_WEEKLY_MUSCLE_CAP = {"Beginner": 16, "Intermediate": 22, "Advanced": 28}

# Keywords that imply equipment the user does not have (simple, intentionally conservative).
BLOCKED_BY_EQUIPMENT = {
    "Dumbbells only": ["barbell", "machine", "cable", "pulldown", "leg press", "smith"],
    "No equipment": ["barbell", "dumbbell", "machine", "cable", "pulldown", "leg press", "smith"],
}

REQUIRED_KEYS = ["summary", "split_name", "days", "guidelines_used", "safety_note"]


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def validate_program(program, profile, known_sources=None):
    """Return a list of error strings. Empty list means the program passed."""
    errors = []

    if not isinstance(program, dict):
        return ["Output is not a JSON object."]

    for key in REQUIRED_KEYS:
        if key not in program:
            errors.append(f"Field '{key}' is missing.")
    if errors:
        return errors

    if not str(program["safety_note"]).strip():
        errors.append("safety_note is empty.")

    days = program["days"]
    if not isinstance(days, list):
        return errors + ["'days' must be a list."]

    wanted_days = profile["days"]
    if len(days) != wanted_days:
        errors.append(f"Program has {len(days)} training days, expected {wanted_days}.")

    level = profile["level"]
    equipment = profile["equipment"]
    blocked = BLOCKED_BY_EQUIPMENT.get(equipment, [])
    weekly_muscle_sets = {}

    for i, day in enumerate(days, start=1):
        label = f"Day {i}"
        if not isinstance(day, dict):
            errors.append(f"{label}: wrong format.")
            continue
        if not str(day.get("focus", "")).strip():
            errors.append(f"{label}: 'focus' is empty.")

        exercises = day.get("exercises")
        if not isinstance(exercises, list) or not (3 <= len(exercises) <= 9):
            errors.append(f"{label}: number of exercises must be 3-9.")
            continue

        day_sets = 0
        for ex in exercises:
            if not isinstance(ex, dict):
                errors.append(f"{label}: exercise has wrong format.")
                continue
            name = str(ex.get("name", "")).strip()
            if not name:
                errors.append(f"{label}: an exercise has no name.")
                continue

            sets = ex.get("sets")
            if not _is_int(sets) or not (1 <= sets <= 6):
                errors.append(f"{label} - {name}: 'sets' must be an integer 1-6.")
            else:
                day_sets += sets
                muscle = str(ex.get("muscle", "")).strip().lower()
                if muscle:
                    weekly_muscle_sets[muscle] = weekly_muscle_sets.get(muscle, 0) + sets

            if not str(ex.get("reps", "")).strip():
                errors.append(f"{label} - {name}: 'reps' is empty.")

            rest = ex.get("rest_seconds")
            if not _is_int(rest) or not (20 <= rest <= 300):
                errors.append(f"{label} - {name}: 'rest_seconds' must be 20-300.")

            lowered = name.lower()
            for word in blocked:
                if word in lowered:
                    errors.append(f"{label} - {name}: needs equipment that is not available ({equipment}).")
                    break

        cap = LEVEL_DAY_SET_CAP.get(level, 26)
        if day_sets > cap:
            errors.append(f"{label}: {day_sets} total sets exceeds the limit of {cap} for level {level}.")

    muscle_cap = LEVEL_WEEKLY_MUSCLE_CAP.get(level, 22)
    for muscle, total in weekly_muscle_sets.items():
        if total > muscle_cap:
            errors.append(f"Weekly volume for '{muscle}' is {total} sets, above the limit of {muscle_cap} for level {level}.")

    if known_sources is not None:
        used = program["guidelines_used"]
        if not isinstance(used, list) or not any(s in known_sources for s in used):
            errors.append("'guidelines_used' must contain at least one valid guideline document name.")

    return errors
