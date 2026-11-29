from test_case_generator import (
    parse_ai_json,
    validate_test_cases
)

sample_response = """
```json
{
    "test_cases": [
        {
            "id": "TC001",
            "title": "Successful User Registration",
            "scenario_type": "Positive",
            "preconditions": [],
            "steps": [
                "Open the registration page",
                "Enter valid registration details",
                "Click Register"
            ],
            "test_data": "Name: John, Email: john@example.com",
            "expected_result": "The user is registered successfully",
            "priority": "High"
        }
    ]
}
"""
# Step 1: Convert AI response into Python data
data = parse_ai_json(sample_response)

# Step 2: Validate the generated test cases
errors = validate_test_cases(data)

# Step 3: Display the result
if errors:
    print("Validation FAILED")

    for error in errors:
        print("-", error)

else:
    print("Validation SUCCESS!")
    print("All test cases have the required fields.")