import json

import re

import time

from langchain_ollama import ChatOllama

from prompts import (

    requirement_analysis_prompt,

    test_case_generation_prompt,

)

from test_case_generator import (

    parse_ai_json,

    repair_test_cases,

    validate_test_cases,

    filter_unsupported_test_cases,

    normalize_test_case_steps,

    is_simple_registration_requirement,

)

# =========================================================

# REQUIREMENT ANALYSIS CORRECTION

# =========================================================

def correct_requirement_analysis(requirement, analysis_text):

    """Apply deterministic correction only to known simple registration."""

    try:

        analysis = json.loads(analysis_text)

    except json.JSONDecodeError:

        return analysis_text

    if is_simple_registration_requirement(requirement):

        analysis["feature_name"] = "User Registration"

        analysis["main_functionality"] = (

            "Allows a user to register using name, email and password."

        )

        analysis["input_fields"] = ["Name", "Email", "Password"]

        analysis["positive_scenarios"] = [

            "Successful registration using name, email and password."

        ]

        analysis["negative_scenarios"] = []

        analysis["edge_cases"] = []

        analysis["scenario_checklist"] = [

            "[R1] Successful registration using name, email and password."

        ]

        analysis["missing_information"] = [

            "Email validation rules",

            "Password complexity requirements",

            "Whether email must be unique",

            "Whether all fields are mandatory",

        ]

        analysis["assumptions"] = []

    return json.dumps(analysis, indent=4)

# =========================================================

# CONNECT TO LOCAL GEMMA MODEL

# =========================================================

llm = ChatOllama(

    model="gemma3:1b",

    temperature=0,

    format="json",

    num_predict=2200,

)

# =========================================================

# JSON UTILITIES

# =========================================================

def _extract_json_object(content):

    """Extract a JSON object from model output, including fenced output."""

    if not content:

        return None

    content = str(content).strip()

    content = re.sub(r"^\`\`\`(?:json)?\s*", "", content, flags=re.IGNORECASE)

    content = re.sub(r"\s*\`\`\`$", "", content)

    try:

        parsed = json.loads(content)

        if isinstance(parsed, dict):

            return parsed

    except json.JSONDecodeError:

        pass

    # Try extracting the first complete object by balancing braces.

    start = content.find("{")

    if start < 0:

        return None

    depth = 0

    in_string = False

    escaped = False

    for index in range(start, len(content)):

        char = content[index]

        if in_string:

            if escaped:

                escaped = False

            elif char == "\\\\":

                escaped = True

            elif char == '"':

                in_string = False

            continue

        if char == '"':

            in_string = True

        elif char == "{":

            depth += 1

        elif char == "}":

            depth -= 1

            if depth == 0:

                candidate = content[start:index + 1]

                try:

                    parsed = json.loads(candidate)

                    if isinstance(parsed, dict):

                        return parsed

                except json.JSONDecodeError:

                    return None

    return None

def _valid_generation_json(content):

    parsed = _extract_json_object(content)

    if not isinstance(parsed, dict):

        return None

    if not isinstance(parsed.get("test_cases"), list):

        return None

    return parsed

# =========================================================

# STEP 1: ANALYZE REQUIREMENT

# =========================================================

def _extract_explicit_requirement_items(requirement):
    """Extract actual requirement statements while ignoring headings and labels."""
    text = str(requirement or "").strip()
    if not text:
        return []

    heading_patterns = (
        r"^(?:functional|non-functional|nonfunctional|business|system|user|software|"
        r"technical|acceptance|expected|requirements?|behaviors?|features?|scenarios?)"
        r"(?:\s+(?:requirements?|behavior|behaviors|features?|scenarios?|criteria))?\s*:?$",
        r"^(?:expected behavior|expected behaviours|acceptance criteria|"
        r"functional requirements|non-functional requirements|requirements|"
        r"test scenarios|test cases)\s*:?$",
    )

    def is_heading_or_label(line):
        candidate = line.strip()
        # Markdown headings are not requirement statements.
        if candidate.startswith("#"):
            return True
        # Remove markdown bold/italic wrappers and trailing punctuation.
        candidate = re.sub(r"[*_`]+", "", candidate).strip()
        candidate = re.sub(r"[:：–—\-]+$", "", candidate).strip()
        if not candidate:
            return True
        if len(candidate.split()) <= 6 and any(
            re.match(pattern, candidate, flags=re.IGNORECASE)
            for pattern in heading_patterns
        ):
            return True
        # Standalone section labels such as "Expected Behavior:".
        if re.fullmatch(
            r"(?:expected\s+behavio(?:u)?r|functional\s+requirements?|"
            r"non[- ]functional\s+requirements?|requirements?|"
            r"acceptance\s+criteria|overview|introduction|scope|"
            r"description|features?)\s*:?",
            candidate,
            flags=re.IGNORECASE,
        ):
            return True
        return False

    items = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        # Remove common numbering and bullet markers, including nested bullets.
        line = re.sub(r"^(?:\d+[.)]|[-*•])\s*", "", line).strip()
        line = re.sub(r"^\s*\d+\s*[-.)]\s*", "", line).strip()
        if not line or is_heading_or_label(line):
            continue
        items.append(line)

    # If the input is a single paragraph, split it into sentence-level statements.
    if len(items) <= 1:
        sentence_parts = re.split(r"(?<=[.!?])\s+", text)
        sentence_parts = [part.strip() for part in sentence_parts if part.strip()]
        sentence_parts = [part for part in sentence_parts if not is_heading_or_label(part)]
        if len(sentence_parts) > len(items):
            items = sentence_parts

    # Deduplicate while preserving original order.
    deduplicated = []
    seen = set()
    for item in items:
        normalized = re.sub(r"\s+", " ", item).strip().lower()
        if normalized and normalized not in seen:
            seen.add(normalized)
            deduplicated.append(item.strip())

    return [
        {"requirement_id": f"R{index}", "requirement_text": item}
        for index, item in enumerate(deduplicated, start=1)
    ]

def _build_strict_requirement_analysis_prompt(requirement, source_items):

    source_block = "\n".join(

        f"{item['requirement_id']}: {item['requirement_text']}"

        for item in source_items

    ) or "(No separate requirement statements could be extracted.)"

    base_prompt = requirement_analysis_prompt(requirement)

    return f"""

{base_prompt}

STRICT SOURCE-GROUNDING RULES:

- The original requirement is the only source of truth.

- Do not invent screens, fields, features, roles, validation rules, constraints, or behaviors.

- Do not add login, email, password, payment, security, or other concepts unless explicitly stated.

- Do not assume validation rules. Put unspecified details in missing_information.

- Do not add assumptions as facts. Keep assumptions empty unless supported by the requirement.

- Return valid JSON only and preserve the expected analysis keys.

- The scenario_checklist will be created deterministically by the application; do not invent it.

EXTRACTED SOURCE REQUIREMENTS:

{source_block}

ORIGINAL REQUIREMENT:

{requirement}

""".strip()

def _build_deterministic_scenario_checklist(source_items):

    """Create one traceable checklist entry from each explicit source requirement."""

    checklist = []

    for item in source_items:

        requirement_id = item["requirement_id"]

        source_text = re.sub(r"\s+", " ", item["requirement_text"]).strip()

        checklist.append(f"[{requirement_id}] Verify: {source_text}")

    return checklist

def analyze_requirement(requirement):

    source_items = _extract_explicit_requirement_items(requirement)

    prompt = _build_strict_requirement_analysis_prompt(requirement, source_items)

    for attempt in range(1, 3):

        try:

            print(f"Sending requirement to Gemma (attempt {attempt}/2)...")

            response = llm.invoke(prompt)

            analysis_text = correct_requirement_analysis(requirement, response.content)

            analysis = json.loads(analysis_text)

            # Source statements and scenario checklist are deterministic.

            # Gemma may summarize the feature, but it cannot invent the generation list.

            analysis["explicit_requirements"] = source_items

            analysis["scenario_checklist"] = _build_deterministic_scenario_checklist(

                source_items

            )

            # Ensure expected analysis fields always exist and have the correct types.

            defaults = {

                "feature_name": "Requirement Analysis",

                "main_functionality": "Analyze the supplied software requirements.",

                "input_fields": [],

                "positive_scenarios": [],

                "negative_scenarios": [],

                "edge_cases": [],

                "missing_information": [],

                "assumptions": [],

            }

            for key, default_value in defaults.items():

                if not isinstance(analysis.get(key), type(default_value)):

                    analysis[key] = default_value

            return json.dumps(analysis, indent=4)

        except Exception as error:

            print(f"Requirement analysis attempt {attempt} failed:", error)

            if attempt < 2:

                time.sleep(1)

    return None

# =========================================================

# CHECKLIST UTILITIES

# =========================================================

def _get_checklist(analysis):

    try:

        parsed = json.loads(analysis) if isinstance(analysis, str) else analysis

    except json.JSONDecodeError:

        return []

    checklist = parsed.get("scenario_checklist", [])

    if not isinstance(checklist, list):

        return []

    cleaned = []

    seen = set()

    for item in checklist:

        item = str(item).strip()

        normalized = re.sub(r"\s+", " ", item).lower()

        if item and normalized not in seen:

            seen.add(normalized)

            cleaned.append(item)

    return cleaned

def _scenario_words(text):

    stop_words = {

        "with", "that", "this", "when", "then", "user", "users",

        "should", "verify", "check", "ensure", "successful", "displayed",

        "using", "from", "into", "after", "before", "must", "will",

        "does", "test", "case", "system", "the", "and", "for", "are",

        "can", "not", "all", "any",

    }

    return {

        word

        for word in re.findall(r"[a-z0-9]+", text.lower())

        if len(word) >= 3 and word not in stop_words

    }

def _case_text(case):

    parts = [

        str(case.get("title", "")),

        str(case.get("expected_result", "")),

        str(case.get("test_data", "")),

        " ".join(str(step) for step in case.get("steps", []) or []),

        " ".join(str(item) for item in case.get("preconditions", []) or []),

    ]

    return " ".join(parts).lower()

def _scenario_is_covered(scenario, test_cases):

    scenario_words = _scenario_words(scenario)

    if not scenario_words:

        return False

    for case in test_cases:

        case_words = _scenario_words(_case_text(case))

        matched_words = scenario_words.intersection(case_words)

        coverage = len(matched_words) / max(1, len(scenario_words))

        if coverage >= 0.50:

            return True

    return False

def _missing_scenarios(checklist, test_cases):

    return [

        scenario for scenario in checklist

        if not _scenario_is_covered(scenario, test_cases)

    ]

def _scenario_coverage_score(checklist, test_cases):

    if not checklist:

        return 1.0

    covered = sum(

        1 for scenario in checklist

        if _scenario_is_covered(scenario, test_cases)

    )

    return covered / len(checklist)

# =========================================================

# GENERATION PROMPT FOR SMALL BATCHES

# =========================================================

def _scenario_trace(scenario, scenario_number):

    """Return stable traceability IDs from a checklist scenario."""

    match = re.search(r"\[(R\d+)\]", str(scenario))

    requirement_id = match.group(1) if match else "UNKNOWN"

    scenario_id = f"S{scenario_number:03d}"

    clean_text = re.sub(r"^\s*\[R\d+\]\s*", "", str(scenario).strip())

    clean_text = re.sub(r"^Verify:\s*", "", clean_text, flags=re.IGNORECASE)

    return {

        "scenario_id": scenario_id,

        "requirement_id": requirement_id,

        "scenario": clean_text,

    }

def _batch_prompt(requirement, scenarios, starting_number):

    scenario_list = "\n".join(

        (

            f"{_scenario_trace(scenario, starting_number + index)['scenario_id']} "

            f"({ _scenario_trace(scenario, starting_number + index)['requirement_id'] }): "

            f"{_scenario_trace(scenario, starting_number + index)['scenario']}"

        )

        for index, scenario in enumerate(scenarios)

    )

    return f"""

You are a careful software QA test-case generator.

Generate test cases ONLY for the scenarios listed below.

Generate exactly one test case per listed scenario, in the same order.

Each test case must be traceable to its assigned scenario and requirement.

ORIGINAL SOFTWARE REQUIREMENT:

{requirement}

SCENARIOS TO COVER IN THIS BATCH:

{scenario_list}

RULES:

- Return exactly {len(scenarios)} test cases.

- Follow the scenarios in the listed order.

- Do not change, swap, merge, or replace scenarios.

- Each test case must represent ONLY its assigned scenario.

- Include the exact scenario_id and requirement_id shown for that scenario.

- Do not add unrelated scenarios or invent requirements.

- Use realistic and internally consistent test data.

- Do not invent validation rules or behaviors not supported by the requirement.

- For negative tests, use data that actually violates the stated rule.

- Expected results must agree with the requirement.

- Use scenario_type: Positive, Negative, or Edge Case.

- Use priority: High, Medium, or Low.

- Preconditions, steps, and test data should be concise but useful.

- Return valid JSON only. No markdown fences or commentary.

JSON FORMAT:

{{

  "test_cases": [

    {{

      "id": "TC{starting_number:03d}",

      "scenario_id": "S{starting_number:03d}",

      "requirement_id": "R1",

      "scenario": "Exact assigned scenario text",

      "title": "Scenario title",

      "scenario_type": "Positive",

      "preconditions": [],

      "steps": ["Step 1", "Step 2"],

      "test_data": "",

      "expected_result": "",

      "priority": "High"

    }}

  ]

}}

""".strip()

def _generate_batch(requirement, scenarios, starting_number, retries=2):

    """Generate a small scenario batch, retrying malformed or incomplete JSON."""

    prompt = _batch_prompt(requirement, scenarios, starting_number)

    for attempt in range(1, retries + 1):

        try:

            print(

                f"Generating batch ({len(scenarios)} scenarios), "

                f"attempt {attempt}/{retries}..."

            )

            response = llm.invoke(prompt)

            parsed = _valid_generation_json(response.content)

            if parsed is None:

                print("Batch response was invalid JSON.")

                if attempt < retries:

                    prompt += (

                        "\nRETRY: The previous response was invalid or incomplete. "

                        "Return a complete JSON object matching the requested format."

                    )

                    time.sleep(1)

                continue

            cases = parsed["test_cases"]

            if not cases:

                print("Batch returned an empty test_cases list.")

                continue

            # Keep at most the requested number; excess cases may be unrelated.

            cases = cases[:len(scenarios)]

            if len(cases) < len(scenarios):

                print(

                    f"Batch incomplete: received {len(cases)} of "

                    f"{len(scenarios)} requested cases."

                )

            return cases

        except Exception as error:

            print(f"Batch generation attempt {attempt} failed:", error)

            if attempt < retries:

                time.sleep(1)

    return []

# =========================================================

# FALLBACK: GENERATE ONE SCENARIO

# =========================================================

def _generate_single_scenario(requirement, scenario, case_number, retries=2):

    prompt = _batch_prompt(

        requirement,

        [scenario],

        case_number,

    )

    for attempt in range(1, retries + 1):

        try:

            print(

                f"Fallback generation for scenario: {scenario} "

                f"(attempt {attempt}/{retries})"

            )

            response = llm.invoke(prompt)

            parsed = _valid_generation_json(response.content)

            if parsed and parsed.get("test_cases"):

                return parsed["test_cases"][:1]

        except Exception as error:

            print("Single-scenario fallback failed:", error)

        time.sleep(1)

    return []

# =========================================================

# STEP 2: GENERATE TEST CASES IN SMALL BATCHES

# =========================================================

def generate_test_cases(requirement, analysis):

    print("\n===== GENERATING TEST CASES IN BATCHES =====")

    checklist = _get_checklist(analysis)

    # If analysis did not provide a checklist, fall back to the original prompt.

    if not checklist:

        try:

            prompt = test_case_generation_prompt(requirement, analysis)

            response = llm.invoke(prompt)

            parsed = _valid_generation_json(response.content)

            if parsed and parsed.get("test_cases"):

                return json.dumps(parsed, indent=2)

        except Exception as error:

            print("Fallback full-prompt generation failed:", error)

        return None

    batch_size = 2  # Small batches reduce truncation/JSON failures.

    generated_cases = []

    scenario_index = 0

    for start in range(0, len(checklist), batch_size):

        batch_scenarios = checklist[start:start + batch_size]

        next_case_number = len(generated_cases) + 1

        cases = _generate_batch(

            requirement,

            batch_scenarios,

            next_case_number,

        )

        # If batch generation failed or was incomplete, generate each scenario

        # separately to recover missing cases.

        if len(cases) < len(batch_scenarios):

            missing_count = len(batch_scenarios) - len(cases)

            remaining_scenarios = batch_scenarios[len(cases):]

            for scenario in remaining_scenarios:

                fallback_cases = _generate_single_scenario(

                    requirement,

                    scenario,

                    len(generated_cases) + 1,

                )

                cases.extend(fallback_cases)

        # Python assigns traceability metadata from the requested checklist,

        # not from model-provided IDs. This prevents Gemma from swapping IDs.

        for local_index, case in enumerate(cases):

            if isinstance(case, dict) and local_index < len(batch_scenarios):

                trace = _scenario_trace(

                    batch_scenarios[local_index],

                    start + local_index + 1,

                )

                case["scenario_id"] = trace["scenario_id"]

                case["requirement_id"] = trace["requirement_id"]

                case["scenario"] = trace["scenario"]

        generated_cases.extend(cases)

        scenario_index += len(batch_scenarios)

        print(

            f"Progress: processed {scenario_index}/{len(checklist)} "

            f"scenarios; generated {len(generated_cases)} cases."

        )

    if not generated_cases:

        print("No test cases generated.")

        return None

    # Assign IDs consistently after all batches are combined.

    for index, case in enumerate(generated_cases, start=1):

        if isinstance(case, dict):

            case["id"] = f"TC{index:03d}"

            if index <= len(checklist):

                trace = _scenario_trace(checklist[index - 1], index)

                case["scenario_id"] = trace["scenario_id"]

                case["requirement_id"] = trace["requirement_id"]

                case["scenario"] = trace["scenario"]

    result = {"test_cases": generated_cases}

    print(f"Generated {len(generated_cases)} test cases across batches.")

    return json.dumps(result, indent=2)

# =========================================================
# STEP 3: COMPLETE AI WORKFLOW
# =========================================================

def run_test_case_generator(requirement):

    print("\n===== REQUIREMENT ANALYSIS =====")

    analysis = analyze_requirement(requirement)

    if analysis is None:

        print("Unable to analyze the requirement.")

        return None

    print(analysis)

    # -----------------------------------------------------
    # GENERATE TEST CASES
    # -----------------------------------------------------

    print("\n===== GENERATING TEST CASES =====")

    ai_response = generate_test_cases(requirement, analysis)

    if ai_response is None:

        print("Unable to generate test cases.")

        return None

    # -----------------------------------------------------
    # PARSE RESPONSE
    # -----------------------------------------------------

    print("\n===== PARSING AI RESPONSE =====")

    try:

        test_case_data = parse_ai_json(ai_response)

        test_case_data = repair_test_cases(test_case_data, requirement)

        print("\n===== AFTER REPAIR =====")

        print(json.dumps(test_case_data, indent=4))

        print("\nJSON parsing successful!")

    except Exception as error:

        print("JSON parsing or repair failed:", error)

        print("Raw AI response:")

        print(ai_response[:3000])

        return None

    # -----------------------------------------------------
    # FILTER UNSUPPORTED TEST CASES
    # -----------------------------------------------------

    print("\n===== FILTERING UNSUPPORTED TEST CASES =====")

    try:

        filtered_data, removed_test_cases = filter_unsupported_test_cases(

            requirement,

            test_case_data,

        )

        # -------------------------------------------------
        # FILTERING SUMMARY
        # -------------------------------------------------

        original_count = len(test_case_data.get("test_cases", []))

        final_count = len(filtered_data.get("test_cases", []))

        removed_count = len(removed_test_cases)

        # Calculate how many AI-generated cases were actually retained.
        ai_retained_count = max(0, original_count - removed_count)

        # Any final cases beyond retained AI cases are replacement cases.
        replacement_count = max(0, final_count - ai_retained_count)

        print("\n===== FILTERING SUMMARY =====")

        print(f"AI-generated test cases: {original_count}")

        print(f"AI-generated cases retained: {ai_retained_count}")

        print(f"AI-generated cases removed/replaced: {removed_count}")

        print(f"Replacement test cases generated: {replacement_count}")

        print(f"Final test cases available: {final_count}")

        if removed_test_cases:

            print("\nAI-generated cases removed/replaced:")

            for case in removed_test_cases:

                print("-", case.get("title", "Untitled"))

        test_case_data = filtered_data

        # -------------------------------------------------
        # TRACEABILITY REPORT
        # -------------------------------------------------

        # Verify retained cases have traceability IDs
        # and unique scenario/requirement links.

        trace_pairs = []

        trace_errors = []

        for case in test_case_data.get("test_cases", []):

            scenario_id = case.get("scenario_id")

            requirement_id = case.get("requirement_id")

            if not scenario_id or not requirement_id:

                trace_errors.append(
                    f"{case.get('id', 'Unknown')} missing traceability IDs"
                )

            trace_pairs.append((scenario_id, requirement_id))

        if len(trace_pairs) != len(set(trace_pairs)):

            trace_errors.append(
                "Duplicate scenario/requirement traceability links found"
            )

        if trace_errors:

            print("\n===== TRACEABILITY WARNINGS =====")

            for trace_error in trace_errors:

                print("-", trace_error)

        else:

            print(
                "Traceability IDs present and unique for retained test cases."
            )

    except Exception as error:

        print("Filtering failed:", error)

        return None

    # -----------------------------------------------------
    # NORMALIZE STEPS
    # -----------------------------------------------------

    print("\n===== NORMALIZING TEST CASE STEPS =====")

    try:

        test_case_data = normalize_test_case_steps(test_case_data)

        print("Step formatting completed!")

    except Exception as error:

        print("Step normalization failed:", error)

        return None

    # -----------------------------------------------------
    # VALIDATE
    # -----------------------------------------------------

    print("\n===== VALIDATING TEST CASES =====")

    try:

        errors = validate_test_cases(test_case_data)

        if errors:

            print("Validation FAILED!")

            for error in errors:

                print("-", error)

            return None

        print("Validation SUCCESS!")

    except Exception as error:

        print("Validation failed:", error)

        return None

    # -----------------------------------------------------
    # FINAL TEST CASES
    # -----------------------------------------------------

    print("\n===== FINAL TEST CASES =====")

    return test_case_data

    # -----------------------------------------------------

    # FINAL TEST CASES

    # -----------------------------------------------------

    print("\n===== FINAL TEST CASES =====")

    return test_case_data

# =========================================================

# TEST DIRECTLY FROM TERMINAL

# =========================================================

if __name__ == "__main__":

    requirement = """

    A registered user should be able to log in to the application

    using their email and password.

    If the user enters valid email and password,

    the login should be successful.

    If the user enters an incorrect email or password,

    an error message should be displayed.

    If the user leaves the email field empty,

    an email validation message should be displayed.

    If the user leaves the password field empty,

    a password validation message should be displayed.

    If both email and password fields are empty,

    validation messages for both fields should be displayed.

    """

    result = run_test_case_generator(requirement)

    print("\nFinal Result:")

    if result is not None:

        print(json.dumps(result, indent=4))
