import csv
import io


def export_test_cases_to_csv(test_cases):
    """
    Export generated test cases to CSV format.

    Args:
        test_cases: List of test case dictionaries

    Returns:
        CSV file content as UTF-8-SIG bytes
    """

    output = io.StringIO()

    columns = [
        "Test Case ID",
        "Title",
        "Scenario Type",
        "Priority",
        "Preconditions",
        "Test Steps",
        "Test Data",
        "Expected Result",
    ]

    writer = csv.DictWriter(
        output,
        fieldnames=columns
    )

    writer.writeheader()

    for test_case in test_cases:
        writer.writerow({
            "Test Case ID": test_case.get("test_case_id", ""),
            "Title": test_case.get("title", ""),
            "Scenario Type": test_case.get("scenario_type", ""),
            "Priority": test_case.get("priority", ""),
            "Preconditions": test_case.get("preconditions", ""),
            "Test Steps": "\n".join(
                test_case.get("test_steps", [])
                if isinstance(test_case.get("test_steps", []), list)
                else [str(test_case.get("test_steps", ""))]
            ),
            "Test Data": "\n".join(
                test_case.get("test_data", [])
                if isinstance(test_case.get("test_data", []), list)
                else [str(test_case.get("test_data", ""))]
            ),
            "Expected Result": test_case.get("expected_result", ""),
        })

    # Convert CSV content to UTF-8-SIG bytes
    # This encoding helps Excel correctly display the CSV file.
    return output.getvalue().encode("utf-8-sig")