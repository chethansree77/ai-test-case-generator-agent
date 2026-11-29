from agent import correct_requirement_analysis
from test_case_generator import is_simple_registration_requirement

requirement = """
A user should be able to register using name,
email and password.
"""

fake_ai_analysis = """
{
    "feature_name": "User Registration",
    "main_functionality": "Allow users to create new accounts.",
    "input_fields": ["Name", "Email", "Password"],
    "positive_scenarios": [
        "Successful registration with valid credentials.",
        "Registration with an invalid email address.",
        "Registration with a weak password."
    ],
    "negative_scenarios": [],
    "edge_cases": [],
    "missing_information": [],
    "assumptions": []
}
"""

print("Simple registration detected:")
print(is_simple_registration_requirement(requirement))

print("\\nCorrected analysis:")
print(correct_requirement_analysis(requirement, fake_ai_analysis))