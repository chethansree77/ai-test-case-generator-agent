import streamlit as st
import json
import re
from agent import run_test_case_generator
from database import (
    create_history_table,
    save_test_case_history,
    get_all_test_case_history,
    search_test_case_history,
    delete_test_case_history
)
from export_utils import export_test_cases_to_csv
# =================================
# REQUIREMENT COVERAGE ANALYSIS
# =================================
def extract_requirement_items(requirement_text):
    """
    Extract meaningful requirement statements while excluding section headings,
    project titles, and labels.
    """
    if not requirement_text:
        return []

    heading_labels = {
        "functional requirements", "validation rules", "expected behavior",
        "requirements", "overview", "description", "non functional requirements",
        "non-functional requirements", "acceptance criteria", "business rules",
        "features", "scope", "system requirements"
    }
    action_words = {
        "allow", "allows", "enable", "enables", "provide", "provides",
        "support", "supports", "display", "displays", "show", "shows",
        "create", "creates", "add", "adds", "update", "updates", "delete",
        "deletes", "remove", "removes", "validate", "validates", "check",
        "checks", "calculate", "calculates", "store", "stores", "save",
        "saves", "send", "sends", "receive", "receives", "manage", "manages",
        "login", "register", "search", "filter", "sort", "upload", "download",
        "must", "should", "shall", "can", "will", "has", "have", "is",
        "are", "be", "return", "returns", "reject", "rejects", "prevent",
        "prevents", "navigate", "navigates"
    }

    items = []
    seen = set()

    for raw_line in requirement_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        is_markdown_heading = line.startswith("#")
        line = line.lstrip("#").strip()
        line = re.sub(r"^(?:[-*•]\\s*|\\d+[.)]\\s*)", "", line).strip()

        if not line or len(line) < 12:
            continue
        normalized = re.sub(r"\\s+", " ", line).lower().rstrip(":")
        if normalized in heading_labels:
            continue
        if line.endswith(":") and len(line.split()) <= 8:
            continue

        words = re.findall(r"[a-zA-Z]+", line.lower())
        has_action = any(word in action_words for word in words)
        # A markdown heading or title-like phrase is not a requirement statement.
        if is_markdown_heading or (len(words) <= 8 and not has_action and not any(
            word in {"user", "users", "customer", "customers", "system"} for word in words
        )):
            continue

        normalized = re.sub(r"\\s+", " ", line).lower()
        if normalized not in seen:
            seen.add(normalized)
            items.append(line)

    return items

def _coverage_text(test_case):
    if not isinstance(test_case, dict):
        return ""

    steps = test_case.get("steps", [])
    preconditions = test_case.get("preconditions", [])

    if not isinstance(steps, (list, tuple)):
        steps = [steps] if steps else []
    if not isinstance(preconditions, (list, tuple)):
        preconditions = [preconditions] if preconditions else []

    parts = [
        test_case.get("title", ""),
        test_case.get("scenario_type", ""),
        test_case.get("scenario", ""),
        test_case.get("test_data", ""),
        test_case.get("expected_result", ""),
        " ".join(str(item) for item in steps),
        " ".join(str(item) for item in preconditions),
    ]
    return " ".join(str(part) for part in parts if part is not None).lower()

def _requirement_keywords(requirement):
    text = requirement.lower()
    # Remove common filler words, but preserve useful action words.
    words = re.findall(r"[a-z0-9]+", text)
    stop_words = {
        "the", "a", "an", "to", "be", "is", "are", "was", "were", "should",
        "must", "can", "could", "will", "would", "when", "whenever", "with",
        "by", "for", "of", "and", "or", "in", "on", "from", "using", "user",
        "users", "system", "successfully", "correctly", "automatically"
    }
    return {word for word in words if word not in stop_words and len(word) > 2}
def _requirement_match(requirement, test_case):
    """
    Heuristic matching with specific action/behavior checks.
    Returns 0 (not covered), 1 (partial), or 2 (covered).
    """
    req = requirement.lower()
    case_text = _coverage_text(test_case)
    keywords = _requirement_keywords(requirement)
    overlap = sum(1 for word in keywords if word in case_text)
    ratio = overlap / max(1, len(keywords))
    # Strong behavior-specific checks reduce false matches.
    checks = []
    if any(term in req for term in ["multiple different products", "different products", "multiple products"]):
        checks.append(any(term in case_text for term in ["multiple", "different product", "product 2", "banana", "orange"]))
    if "update" in req and "quantity" in req:
        checks.append("update" in case_text or "updated quantity" in case_text or "change quantity" in case_text)
    if "remove" in req or "removed" in req:
        checks.append("remove" in case_text or "removed" in case_text or "delete" in case_text)
    if "total price" in req and ("quantity" in req and ("unit price" in req or "price" in req)):
        checks.append(("total" in case_text or "calculated" in case_text) and ("quantity" in case_text or "multiply" in case_text))
    if "recalculat" in req:
        checks.append(("recalculat" in case_text or "update" in case_text) and "quantity" in case_text and "total" in case_text)
    if "negative" in req and "price" in req:
        checks.append(("negative" in case_text or "-1" in case_text) and "price" in case_text)
    if "negative" in req and "quantity" in req:
        checks.append(("negative" in case_text or "-1" in case_text) and "quantity" in case_text)
    if "zero" in req and "quantity" in req:
        checks.append(("zero" in case_text or "quantity 0" in case_text or "quantity: 0" in case_text))
    if "required" in req and any(term in req for term in ["name", "product"]):
        checks.append(("empty" in case_text or "blank" in case_text or "required" in case_text or "missing" in case_text))
    if "numeric" in req or "valid number" in req:
        checks.append(("non-numeric" in case_text or "invalid number" in case_text or "text" in case_text or "abc" in case_text))
    if "decimal" in req:
        checks.append("decimal" in case_text or re.search(r"\d+\.\d+", case_text) is not None)
    if checks:
        # A requirement with explicit behavior checks must satisfy them.
        passed = all(checks)
        if passed and ratio >= 0.45:
            return 2
        if passed or ratio >= 0.25:
            return 1
        return 0
    if ratio >= 0.65:
        return 2
    if ratio >= 0.25:
        return 1
    return 0
def analyze_requirement_coverage(requirement_text, test_cases):
    requirement_items = extract_requirement_items(requirement_text)
    report = []
    for index, req_item in enumerate(requirement_items, start=1):
        matched_cases = []
        best_score = 0
        for test_case in test_cases:
            score = _requirement_match(req_item, test_case)
            if score:
                matched_cases.append(test_case.get("id", "Unknown"))
                best_score = max(best_score, score)
        if best_score == 2:
            status = "Covered"
        elif best_score == 1:
            status = "Partially Covered"
        else:
            status = "Missing"
        report.append({
            "id": f"R{index}",
            "requirement": req_item,
            "status": status,
            "test_cases": ", ".join(matched_cases) if matched_cases else "—"
        })
    total = len(report)
    covered = sum(1 for item in report if item["status"] == "Covered")
    partial = sum(1 for item in report if item["status"] == "Partially Covered")
    missing = sum(1 for item in report if item["status"] == "Missing")
    coverage_percent = (covered / total * 100) if total else 0
    return {
        "report": report,
        "total": total,
        "covered": covered,
        "partial": partial,
        "missing": missing,
        "coverage_percent": coverage_percent,
    }
def display_requirement_coverage(requirement_text, test_cases):
    coverage = analyze_requirement_coverage(requirement_text, test_cases)
    st.divider()
    st.subheader("📊 Requirement Coverage Validation")
    st.caption(
        "Coverage is estimated by matching requirement statements against test case titles, "
        "steps, preconditions, test data, and expected results. Review the report because "
        "matching is heuristic, not a formal proof."
    )
    if coverage["total"] == 0:
        st.info("No individual requirement statements could be extracted.")
        return
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Requirements", coverage["total"])
    c2.metric("Fully Covered", coverage["covered"])
    c3.metric("Partially Covered", coverage["partial"])
    c4.metric("Missing", coverage["missing"])
    st.progress(int(coverage["coverage_percent"]) / 100)
    st.metric("Full Coverage Percentage", f'{coverage["coverage_percent"]:.1f}%')
    for item in coverage["report"]:
        if item["status"] == "Covered":
            status_icon = "🟢"
        elif item["status"] == "Partially Covered":
            status_icon = "🟡"
        else:
            status_icon = "🔴"
        with st.expander(f'{status_icon} {item["id"]} — {item["status"]}: {item["requirement"]}', expanded=False):
            st.write("**Matched test case(s):**", item["test_cases"])
            st.write("**Requirement:**", item["requirement"])
    st.write("### Coverage Report Table")
    st.dataframe(
        [
            {
                "Requirement ID": item["id"],
                "Requirement": item["requirement"],
                "Status": item["status"],
                "Matched Test Case(s)": item["test_cases"],
            }
            for item in coverage["report"]
        ],
        use_container_width=True,
        hide_index=True,
    )
    if coverage["missing"]:
        st.warning(
            f'{coverage["missing"]} requirement(s) are missing test coverage. '
            "Consider generating additional test cases for these requirements."
        )
# =================================
# PAGE CONFIGURATION
# =================================
st.set_page_config(
    page_title="AI Test Case Generator",
    page_icon="🧪",
    layout="wide"
)
# =================================
# INITIALIZE DATABASE
# =================================
create_history_table()
# =================================
# INITIALIZE SESSION STATE
# =================================
if "generated_result" not in st.session_state:
    st.session_state.generated_result = None
if "generated_requirement" not in st.session_state:
    st.session_state.generated_requirement = ""
if "generation_error" not in st.session_state:
    st.session_state.generation_error = ""
# =================================
# APPLICATION TITLE
# =================================
st.title("🧪 AI Test Case Generator Agent")
st.write(
    "Generate software test cases from plain-English "
    "requirements using Artificial Intelligence."
)
st.divider()
# =================================
# REQUIREMENT INPUT FORM
# =================================
st.subheader("Enter Your Software Requirement")
with st.form("requirement_form"):
    requirement = st.text_area(
        "Describe your software requirement:",
        placeholder=(
            "Example: A user should be able to register "
            "using name, email and password."
        ),
        height=150
    )
    generate_button = st.form_submit_button(
        "Generate Test Cases",
        type="primary"
    )
# =================================
# GENERATE TEST CASES
# =================================
if generate_button:
    if not requirement.strip():
        st.warning("Please enter a software requirement.")
    else:
        try:
            st.session_state.generation_error = ""
            with st.status(
                "🤖 AI Test Case Generation in Progress...",
                expanded=True
            ) as generation_status:
                st.write("📋 Analyzing your software requirement...")
                st.write("🧠 Generating test scenarios and test cases...")
                st.write("🔍 Validating and preparing the results...")
                result = run_test_case_generator(requirement)
                if result is not None:
                    generation_status.update(
                        label="✅ Test Case Generation Completed!",
                        state="complete",
                        expanded=False
                    )
                else:
                    generation_status.update(
                        label="❌ Test Case Generation Failed",
                        state="error",
                        expanded=True
                    )
            # =================================
            # SAVE RESULT IN SESSION STATE
            # =================================
            if result is None:
                st.session_state.generated_result = None
                st.session_state.generated_requirement = ""
                st.session_state.generation_error = (
                    "Test case generation failed. "
                    "Please check the terminal for details."
                )
            else:
                st.session_state.generated_result = result
                st.session_state.generated_requirement = requirement
                # =================================
                # SAVE HISTORY
                # =================================
                save_test_case_history(
                    requirement,
                    result
                )
                st.success(
                    "✅ Test cases generated and saved to history!"
                )
        except Exception as error:
            st.session_state.generated_result = None
            st.session_state.generation_error = str(error)
# =================================
# DISPLAY GENERATION ERROR
# =================================
if st.session_state.generation_error:
    st.error(
        st.session_state.generation_error
    )
# =================================
# DISPLAY GENERATED RESULTS
# =================================
if st.session_state.generated_result is not None:
    result = st.session_state.generated_result
    test_cases = result.get("test_cases", []) if isinstance(result, dict) else []
    if not isinstance(test_cases, list):
        test_cases = []
    test_cases = [case for case in test_cases if isinstance(case, dict)]
    st.divider()
    st.subheader("Generated Test Cases")
    st.write(
        "**Requirement:**",
        st.session_state.generated_requirement
    )
    st.metric(
        "Total Test Cases",
        len(test_cases)
    )
    # =================================
    # DISPLAY EACH TEST CASE
    # =================================
    for test_case in test_cases:
        with st.expander(
            f'{test_case.get("id", "TC-Unknown")} - {test_case.get("title", "Untitled Test Case")}',
            expanded=True
        ):
            st.write(
                "**Scenario Type:**",
                test_case.get("scenario_type", "Not specified")
            )
            st.write(
                "**Priority:**",
                test_case.get("priority", "Not specified")
            )
            st.write("### Preconditions")
            if test_case.get("preconditions", []):
                for item in (test_case.get("preconditions", []) if isinstance(test_case.get("preconditions", []), (list, tuple)) else [test_case.get("preconditions")]):
                    st.write(f"- {item}")
            else:
                st.write("No preconditions required.")
            st.write("### Test Steps")
            for number, step in enumerate(
                (test_case.get("steps", []) if isinstance(test_case.get("steps", []), (list, tuple)) else [test_case.get("steps")]),
                start=1
            ):
                st.write(f"{number}. {step}")
            st.write("### Test Data")
            st.code(
                test_case.get("test_data", "") or "No test data"
            )
            st.write("### Expected Result")
            st.success(
                test_case.get("expected_result") or "Not specified"
            )
    # =================================
    # REQUIREMENT COVERAGE
    # =================================
    display_requirement_coverage(
        st.session_state.generated_requirement,
        test_cases
    )
    # =================================
    # DOWNLOAD TEST CASES AS CSV
    # =================================
    if test_cases:
        csv_data = export_test_cases_to_csv(
            test_cases
        )
        st.divider()
        st.subheader("📥 Export Test Cases")
        st.download_button(
            label="📥 Download Test Cases as CSV",
            data=csv_data,
            file_name="test_cases.csv",
            mime="text/csv",
            key="download_test_cases_csv"
        )
# =================================
# HISTORY SECTION
# =================================
st.divider()
st.header("📚 Test Case History")
st.write(
    "View, search, and delete previously generated test cases."
)
# =================================
# SEARCH HISTORY
# =================================
search_keyword = st.text_input(
    "Search history by requirement:",
    placeholder="Enter a keyword, for example: register"
)
if search_keyword.strip():
    history_records = search_test_case_history(
        search_keyword
    )
else:
    history_records = get_all_test_case_history()
# =================================
# DISPLAY HISTORY RECORDS
# =================================
if history_records:
    st.write(
        f"**Found {len(history_records)} history record(s).**"
    )
    for record in history_records:
        history_id = record["id"]
        with st.expander(
            f"History #{history_id} - {record['requirement']}"
        ):
            st.write("### Requirement")
            st.write(record["requirement"])
            st.caption(
                f"Created at: {record['created_at']}"
            )
            # =================================
            # LOAD SAVED TEST CASES
            # =================================
            saved_result = json.loads(
                record["test_cases"]
            )
            saved_test_cases = saved_result.get(
                "test_cases",
                []
            )
            # =================================
            # DISPLAY SAVED TEST CASES
            # =================================
            st.write("### Generated Test Cases")
            st.metric(
                "Total Test Cases",
                len(saved_test_cases)
            )
            # Display historical test cases
            for test_case in saved_test_cases:
                with st.expander(
                    f'{test_case.get("id", "TC-Unknown")} - {test_case.get("title", "Untitled Test Case")}',
                    expanded=False
                ):
                    st.write(
                        "**Scenario Type:**",
                        test_case.get("scenario_type", "Not specified")
                    )
                    st.write(
                        "**Priority:**",
                        test_case.get("priority", "Not specified")
                    )
                    st.write("### Preconditions")
                    if test_case.get("preconditions", []):
                        for item in (test_case.get("preconditions", []) if isinstance(test_case.get("preconditions", []), (list, tuple)) else [test_case.get("preconditions")]):
                            st.write(f"- {item}")
                    else:
                        st.write("No preconditions required.")
                    st.write("### Test Steps")
                    for number, step in enumerate(
                        (test_case.get("steps", []) if isinstance(test_case.get("steps", []), (list, tuple)) else [test_case.get("steps")]),
                        start=1
                    ):
                        st.write(f"{number}. {step}")
                    st.write("### Test Data")
                    st.code(
                        test_case.get("test_data", "") or "No test data"
                    )
                    st.write("### Expected Result")
                    st.success(
                        test_case.get("expected_result") or "Not specified"
                    )
            # =================================
            # DELETE HISTORY
            # =================================
            if st.button(
                "🗑️ Delete This History",
                key=f"delete_history_{history_id}"
            ):
                deleted = delete_test_case_history(
                    history_id
                )
                if deleted:
                    st.success(
                        "History deleted successfully!"
                    )
                    st.rerun()
                else:
                    st.error(
                        "History record could not be deleted."
                    )
else:
    st.info(
        "No history records found."
    )
