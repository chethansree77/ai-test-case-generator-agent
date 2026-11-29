from export_utils import export_test_cases_to_csv

# Sample test case
test_cases = [
    {
        "id": "TC001",
        "title": "Successful User Registration",
        "scenario_type": "Positive",
        "priority": "High",
        "preconditions": [
            "The user can access the registration page."
        ],
        "steps": [
            "Enter the name.",
            "Enter the email address.",
            "Enter the password.",
            "Click the Register button."
        ],
        "test_data": "Name: John, Email: john@example.com, Password: Test123",
        "expected_result": "The user is successfully registered."
    }
]

# Convert test cases into CSV data
csv_data = export_test_cases_to_csv(test_cases)

# Save CSV file
with open("test_cases.csv", "wb") as file:
    file.write(csv_data)

print("CSV export successful!")