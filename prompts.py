def requirement_analysis_prompt(requirement):
    """Extract only explicitly stated test scenarios."""

    return f"""
You are a strict software testing analyst.

Analyze the requirement and extract ONLY explicitly stated
testable behaviors.

REQUIREMENT:
{requirement}

STRICT RULES:
- Use only behaviors explicitly mentioned in the requirement.
- Do not invent validations or business rules.
- Do not add password length, complexity, special-character,
  whitespace, timeout, OTP, or other rules unless stated.
- Do not create scenarios from missing information.
- Do not duplicate scenarios.
- Do not confuse email validation with password validation.
- Do not confuse registration with password reset.
- Do not change the feature name or functionality.
- Preserve the exact meaning of the requirement.

SCENARIO TYPES:

Positive:
A behavior that succeeds when valid conditions are met.

Negative:
An explicitly mentioned error, invalid input, rejection,
or unsuccessful behavior.

Edge Case:
An explicitly mentioned boundary or special condition only.
Do not invent edge cases.

SCENARIO EXTRACTION:
1. Identify the feature from the requirement.
2. Extract every explicitly stated behavior.
3. Create one independent scenario for each behavior.
4. Classify it correctly.
5. Remove duplicate scenarios.
6. Put every scenario into scenario_checklist exactly once.
7. Do not add unsupported scenarios.

IMPORTANT:
If the requirement mentions successful password reset,
success message, and redirect to login, preserve these
behaviors.

If the requirement mentions invalid email, empty email,
and password matching, extract only those stated conditions.

Do not generate registration test scenarios for a password
reset requirement.

Return COMPLETE valid JSON only.

FORMAT:
{{
  "feature_name": "",
  "main_functionality": "",
  "input_fields": [],
  "positive_scenarios": [],
  "negative_scenarios": [],
  "edge_cases": [],
  "scenario_checklist": [],
  "missing_information": [],
  "assumptions": []
}}

FINAL CHECK:
- All scenarios are explicitly supported by the requirement.
- No invented scenarios.
- No duplicate scenarios.
- No registration scenarios unless registration is explicitly
  part of the requirement.
- Every scenario appears in scenario_checklist exactly once.
- JSON is complete and valid.

Return JSON only.
"""

def test_case_generation_prompt(requirement, analysis):
    """Generate one independent test case for each checklist scenario."""

    return f"""
You are a software test case generator.

REQUIREMENT:
{requirement}

ANALYSIS:
{analysis}

MANDATORY:
Generate at least ONE test case for EVERY scenario in
scenario_checklist.

IMPORTANT:
- Do not skip checklist scenarios.
- One independent scenario = one separate test case.
- Do not combine scenarios.
- Do not invent functionality.
- Do not generate unrelated scenarios.
- Ensure test data matches the test case.
- Ensure steps match the title.
- Empty email, empty password, and both-empty fields must
  be separate cases when mentioned.
- Incorrect credentials must be separate from empty fields.
- Generate a positive test for successful behavior when mentioned.
- Do not stop early because of response length.

SCENARIO TYPES:
Positive
Negative
Edge Case

PRIORITY:
High
Medium
Low

REQUIRED FIELDS:
id
title
scenario_type
preconditions
steps
test_data
expected_result
priority

IDs must be sequential: TC001, TC002, TC003...

Return this JSON format:

{{
  "test_cases": [
    {{
      "id": "TC001",
      "title": "",
      "scenario_type": "Positive",
      "preconditions": [],
      "steps": [],
      "test_data": "",
      "expected_result": "",
      "priority": "High"
    }}
  ]
}}

FINAL CHECK:
Before returning, compare every test case against scenario_checklist.
If a scenario is missing, generate it.
If a scenario is duplicated, remove the duplicate.
Ensure all test cases are valid JSON.
Return JSON only. No Markdown or explanation.
"""