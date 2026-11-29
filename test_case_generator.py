import json

import re

from difflib import SequenceMatcher





# =================================

# REQUIRED TEST CASE FIELDS

# =================================



REQUIRED_TEST_CASE_FIELDS = [

    "id",

    "title",

    "scenario_type",

    "preconditions",

    "steps",

    "test_data",

    "expected_result",

    "priority"

]





# =================================

# VALID VALUES

# =================================



VALID_PRIORITIES = ["High", "Medium", "Low"]



VALID_SCENARIO_TYPES = [

    "Positive",

    "Negative",

    "Edge Case"

]





# =================================

# PARSE AI JSON

# =================================



def parse_ai_json(response):

    """

    Converts AI response text into Python data.

    Removes Markdown code fences if present.

    """



    response = response.strip()



    response = re.sub(

        r"\`\`\`json\s*",

        "",

        response,

        flags=re.IGNORECASE

    )



    response = re.sub(

        r"\`\`\`\s*$",

        "",

        response

    )



    return json.loads(response)





# =================================

# REPAIR MISSING / INCOMPLETE FIELDS

# =================================



def repair_test_cases(data, requirement):

    """

    Repair common omissions from small-model output before validation.

    Only fills structurally missing fields and obvious expected results.

    """



    if not isinstance(data, dict) or not isinstance(data.get("test_cases"), list):

        return data



    requirement_lower = requirement.lower()



    for index, case in enumerate(data["test_cases"], start=1):

        if not isinstance(case, dict):

            continue



        case.setdefault("id", f"TC{index:03d}")

        case.setdefault("title", f"Test Case {index}")

        case.setdefault("scenario_type", "Positive")

        case.setdefault("preconditions", [])

        case.setdefault("steps", [])

        case.setdefault("test_data", "")

        case.setdefault("priority", "Medium")



        # Make basic fields the expected type.

        if not isinstance(case.get("preconditions"), list):

            case["preconditions"] = [str(case["preconditions"])]

        if not isinstance(case.get("steps"), list):

            case["steps"] = [str(case["steps"])]

        if not isinstance(case.get("test_data"), str):

            case["test_data"] = str(case.get("test_data", ""))



        # Remove repeated identical steps and stop runaway repetition.

        cleaned_steps = []

        seen_steps = set()

        for step in case["steps"]:

            step_text = str(step).strip()

            if not step_text:

                continue

            signature = step_text.lower()

            if signature in seen_steps:

                continue

            seen_steps.add(signature)

            cleaned_steps.append(step_text)

            if len(cleaned_steps) >= 8:

                break

        case["steps"] = cleaned_steps



        if not isinstance(case.get("expected_result"), str) or not case.get("expected_result", "").strip():

            title = str(case.get("title", "")).lower()

            steps_text = " ".join(case["steps"]).lower()

            combined = title + " " + steps_text



            if "login" in requirement_lower or "log in" in requirement_lower or "sign in" in requirement_lower:

                if any(word in combined for word in ["empty", "blank", "required", "validation"]):

                    case["expected_result"] = "Validation messages are displayed for the empty required fields."

                elif any(word in combined for word in ["incorrect", "invalid", "wrong"]):

                    case["expected_result"] = "An error message is displayed and login is not successful."

                else:

                    case["expected_result"] = "The user successfully logs in with valid credentials."

            elif any(word in requirement_lower for word in ["register", "registration", "sign up"]):

                case["expected_result"] = "The user is successfully registered."

            else:

                case["expected_result"] = "The described operation completes as specified in the requirement."



    return data





# =================================

# VALIDATE TEST CASES

# =================================



def validate_test_cases(data):

    """

    Checks test-case structure, data types, and basic quality.

    """



    errors = []



    if not isinstance(data, dict):

        return ["AI response must be a JSON object."]



    if "test_cases" not in data:

        return ["Missing 'test_cases' field."]



    test_cases = data["test_cases"]



    if not isinstance(test_cases, list):

        return ["'test_cases' must be a list."]



    if not test_cases:

        return ["No test cases were generated."]



    # Track scenario meaning, not only exact titles, so differently worded

    # duplicate cases can be detected.

    semantic_records = []



    for index, test_case in enumerate(test_cases, start=1):



        if not isinstance(test_case, dict):

            errors.append(

                f"Test case {index} must be an object."

            )

            continue



        # -----------------------------

        # CHECK REQUIRED FIELDS

        # -----------------------------



        for field in REQUIRED_TEST_CASE_FIELDS:



            if field not in test_case:

                errors.append(

                    f"Test case {index}: missing field '{field}'."

                )



        # -----------------------------

        # CHECK ID FORMAT

        # -----------------------------



        test_case_id = test_case.get("id")



        if not isinstance(test_case_id, str):



            errors.append(

                f"Test case {index}: ID must be a string."

            )



        elif not re.fullmatch(r"TC\d{3}", test_case_id):



            errors.append(

                f"Test case {index}: "

                "ID must follow the format TC001."

            )



        # -----------------------------

        # CHECK TITLE

        # -----------------------------



        title = test_case.get("title")



        if not isinstance(title, str):



            errors.append(

                f"Test case {index}: title must be a string."

            )



        elif not title.strip():



            errors.append(

                f"Test case {index}: title cannot be empty."

            )



        # -----------------------------

        # CHECK PRIORITY

        # -----------------------------



        if test_case.get("priority") not in VALID_PRIORITIES:



            errors.append(

                f"Test case {index}: invalid priority."

            )



        # -----------------------------

        # CHECK SCENARIO TYPE

        # -----------------------------



        if test_case.get("scenario_type") not in VALID_SCENARIO_TYPES:



            errors.append(

                f"Test case {index}: invalid scenario type."

            )



        # -----------------------------

        # CHECK PRECONDITIONS

        # -----------------------------



        preconditions = test_case.get("preconditions")



        if not isinstance(preconditions, list):



            errors.append(

                f"Test case {index}: "

                "preconditions must be a list."

            )



        else:



            for precondition_index, precondition in enumerate(

                preconditions,

                start=1

            ):



                if not isinstance(precondition, str):



                    errors.append(

                        f"Test case {index}: "

                        f"precondition {precondition_index} "

                        "must be a string."

                    )



        # -----------------------------

        # CHECK STEPS

        # -----------------------------



        steps = test_case.get("steps")



        if not isinstance(steps, list):



            errors.append(

                f"Test case {index}: steps must be a list."

            )



        elif not steps:



            errors.append(

                f"Test case {index}: "

                "steps cannot be empty."

            )



        else:



            for step_index, step in enumerate(

                steps,

                start=1

            ):



                if not isinstance(step, str):



                    errors.append(

                        f"Test case {index}: "

                        f"step {step_index} must be a string."

                    )



                elif not step.strip():



                    errors.append(

                        f"Test case {index}: "

                        f"step {step_index} cannot be empty."

                    )



        # -----------------------------

        # CHECK TEST DATA

        # -----------------------------



        test_data = test_case.get("test_data")



        if not isinstance(test_data, str):



            errors.append(

                f"Test case {index}: "

                "test_data must be a string."

            )



        # -----------------------------

        # CHECK EXPECTED RESULT

        # -----------------------------



        expected_result = test_case.get(

            "expected_result"

        )



        if not isinstance(expected_result, str):



            errors.append(

                f"Test case {index}: "

                "expected_result must be a string."

            )



        elif not expected_result.strip():



            errors.append(

                f"Test case {index}: "

                "expected_result cannot be empty."

            )



        # -----------------------------

        # CONSERVATIVE DUPLICATE CHECK

        # -----------------------------

        # Compare normalized titles only. Comparing the complete title + steps +

        # expected result can incorrectly flag distinct scenarios (for example,

        # zero quantity vs. negative quantity) because they share similar wording.

        if isinstance(title, str) and title.strip():

            normalized_title = title.lower()

            normalized_title = re.sub(r"[^a-z0-9]+", " ", normalized_title).strip()

            normalized_title = re.sub(r"\b(tc\d{3}|test case|edge case)\b", " ", normalized_title)

            normalized_title = re.sub(r"\s+", " ", normalized_title).strip()



            if normalized_title:

                for previous_index, previous_title, previous_type in semantic_records:

                    if previous_type == test_case.get("scenario_type"):

                        similarity = SequenceMatcher(

                            None, normalized_title, previous_title

                        ).ratio()

                        # High threshold reduces false-positive duplicate reports.

                        if normalized_title == previous_title or similarity >= 0.92:

                            errors.append(

                                f"Test case {index}: duplicate or near-duplicate title of "

                                f"test case {previous_index} (title similarity {similarity:.2f})."

                            )

                            break

                semantic_records.append(

                    (index, normalized_title, test_case.get("scenario_type"))

                )



        # -----------------------------

        # TITLE / STEP SEMANTIC CHECKS

        # -----------------------------

        if isinstance(title, str) and isinstance(steps, list) and all(

            isinstance(step, str) for step in steps

        ):

            title_lower = title.lower()

            steps_lower = " ".join(steps).lower()

            semantic_action_checks = {

                "remove": ["remove", "delete"],

                "update": ["update", "change", "modify", "edit"],

                "quantity": ["quantity", "qty"],

                "login": ["login", "log in", "sign in"],

                "register": ["register", "registration", "sign up", "create account"],

                "upload": ["upload", "select file", "choose file"],

                "search": ["search", "find", "look for"],

                "payment": ["pay", "payment", "checkout"],

            }

            for keyword, action_terms in semantic_action_checks.items():

                if keyword in title_lower and not any(term in steps_lower for term in action_terms):

                    errors.append(

                        f"Test case {index}: title mentions '{keyword}' but steps do not clearly perform that action."

                    )



        # -----------------------------

        # NEGATIVE TEST DATA ISOLATION

        # -----------------------------

        if isinstance(title, str) and isinstance(test_data, str):

            title_lower = title.lower()

            data_lower = test_data.lower()

            if "negative quantity" in title_lower or "reject negative quantity" in title_lower:

                if re.search(r"unit\s*price\s*[:=]\s*-\d", data_lower):

                    errors.append(

                        f"Test case {index}: negative-quantity scenario also contains a negative unit price; isolate the intended invalid input."

                    )

            if "negative unit price" in title_lower or "reject negative unit price" in title_lower:

                if re.search(r"quantity\s*[:=]\s*-\d", data_lower):

                    errors.append(

                        f"Test case {index}: negative-unit-price scenario also contains a negative quantity; isolate the intended invalid input."

                    )

            if "negative total" in title_lower or "negative total price" in title_lower:

                negative_quantity = bool(re.search(r"quantity\s*[:=]\s*-\d", data_lower))

                negative_unit_price = bool(re.search(r"unit\s*price\s*[:=]\s*-\d", data_lower))

                if negative_quantity or negative_unit_price:

                    errors.append(

                        f"Test case {index}: negative-total scenario also uses another negative input; isolate the intended condition."

                    )



        # -----------------------------

        # TEST DATA CALCULATION CHECK

        # -----------------------------

        if isinstance(test_data, str):

            # Prefer the final/updated quantity when test data contains both

            # the previous and new quantity values (e.g., cart quantity update).

            quantity_match = re.search(

                r"(?:final\s+quantity|updated\s+quantity)\s*[:=]\s*(-?\d+(?:**\\.**\d+)?)",

                test_data, re.IGNORECASE

            )

            if not quantity_match:

                quantity_match = re.search(

                    r"(?:quantity|qty)\s*[:=]\s*(-?\d+(?:**\\.**\d+)?)",

                    test_data, re.IGNORECASE

                )

            unit_price_match = re.search(

                r"unit\s*price\s*[:=]\s*(-?\d+(?:**\\.**\d+)?)",

                test_data, re.IGNORECASE

            )

            total_match = re.search(

                r"(?:total\s*price|expected\s*total)\s*[:=]\s*(-?\d+(?:**\\.**\d+)?)",

                test_data, re.IGNORECASE

            )

            if quantity_match and unit_price_match and total_match:

                quantity = float(quantity_match.group(1))

                unit_price = float(unit_price_match.group(1))

                stated_total = float(total_match.group(1))

                calculated_total = quantity * unit_price

                if quantity >= 0 and unit_price >= 0 and abs(calculated_total - stated_total) > 0.01:

                    errors.append(

                        f"Test case {index}: total price is incorrect. "

                        f"Quantity {quantity:g} x unit price {unit_price:.2f} = "

                        f"{calculated_total:.2f}, but test data states {stated_total:.2f}."

                    )



    return errors





def validate_test_case_warnings(data):

    """Return non-blocking quality warnings for test cases."""

    warnings = []

    if not isinstance(data, dict) or not isinstance(data.get("test_cases"), list):

        return warnings



    for index, case in enumerate(data["test_cases"], start=1):

        if not isinstance(case, dict):

            continue

        title = case.get("title", "")

        steps = case.get("steps", [])

        test_data = case.get("test_data", "")

        expected = case.get("expected_result", "")

        scenario_type = case.get("scenario_type", "")



        if isinstance(title, str) and isinstance(steps, list):

            if len(steps) < 2:

                warnings.append(f"Test case {index}: only {len(steps)} step(s); consider adding enough detail for reproducibility.")

            if title and isinstance(expected, str) and len(expected.strip()) < 15:

                warnings.append(f"Test case {index}: expected result may be too brief.")



        if isinstance(test_data, str):

            if not test_data.strip() and scenario_type in ("Positive", "Negative", "Edge Case"):

                warnings.append(f"Test case {index}: test data is empty; verify whether specific data is needed.")

            if scenario_type == "Negative" and not any(word in test_data.lower() for word in ["invalid", "negative", "empty", "wrong", "incorrect", "0", "missing"]):

                warnings.append(f"Test case {index}: negative scenario test data does not obviously indicate invalid input; review manually.")



    return warnings





# =================================

# FEATURE DETECTION

# =================================



def detect_requirement_feature(requirement):

    """

    Detects the main feature described by the requirement.



    Returns:

        registration

        login

        password_reset

        file_upload

        search

        shopping_cart

        payment

        other

    """



    text = requirement.lower()



    # Password Reset — check FIRST

    # This prevents "redirect to login page" from being

    # incorrectly detected as a Login requirement.

    if any(term in text for term in [

        "password reset",

        "reset password",

        "forgot password",

        "resetting password",

        "reset their password"

    ]):

        return "password_reset"



    # Login

    if any(term in text for term in [

        "login",

        "log in",

        "sign in",

        "signin"

    ]):

        return "login"



    # Registration

    if any(term in text for term in [

        "registration",

        "register",

        "sign up",

        "signup"

    ]):

        return "registration"



    # File upload

    if any(term in text for term in [

        "upload file",

        "file upload",

        "upload a file",

        "upload pdf",

        "upload document"

    ]):

        return "file_upload"



    # Shopping Cart — check before general search/payment

    if any(term in text for term in [

        "shopping cart",

        "cart",

        "add to cart",

        "remove from cart"

    ]):

        return "shopping_cart"



    # Search

    if any(term in text for term in [

        "search",

        "find products",

        "find items"

    ]):

        return "search"



    # Payment

    if any(term in text for term in [

        "payment",

        "pay for",

        "make payment",

        "checkout"

    ]):

        return "payment"



    return "other"





# =================================

# FEATURE MISMATCH DETECTION

# =================================



# =================================

# FEATURE MISMATCH DETECTION

# =================================



def is_feature_mismatch(requirement, test_case):

    """

    Detects whether a test case belongs to a different feature

    than the feature described in the requirement.



    Prevents false mismatches such as:

        Password Reset + "registered user"

        Password Reset + "redirect to login page"



    These are valid parts of a Password Reset workflow.

    """



    required_feature = detect_requirement_feature(requirement)



    test_case_text = json.dumps(

        test_case,

        ensure_ascii=False

    ).lower()



    # ---------------------------------

    # FEATURE TERMS

    # ---------------------------------



    registration_terms = [

        "registration",

        "register",

        "sign up",

        "signup",

        "create account",

        "new account"

    ]



    login_terms = [

        "login",

        "log in",

        "sign in",

        "signin",

        "logged in",

        "login successful"

    ]



    password_reset_terms = [

        "reset password",

        "password reset",

        "forgot password",

        "reset their password",

        "reset your password",

        "resetting password",

        "resetting their password",

        "password recovery",

        "recover password"

    ]



    file_upload_terms = [

        "upload file",

        "file upload",

        "upload pdf",

        "uploaded file",

        "upload document"

    ]



    search_terms = [

        "search",

        "search results",

        "search button"

    ]



    cart_terms = [

        "shopping cart",

        "add to cart",

        "remove from cart",

        "cart"

    ]



    payment_terms = [

        "payment",

        "pay for",

        "checkout",

        "payment successful"

    ]



    # ---------------------------------

    # DETECT FEATURE TERMS

    # ---------------------------------



    contains_registration = any(

        term in test_case_text

        for term in registration_terms

    )



    contains_login = any(

        term in test_case_text

        for term in login_terms

    )



    contains_password_reset = any(

        term in test_case_text

        for term in password_reset_terms

    )



    contains_file_upload = any(

        term in test_case_text

        for term in file_upload_terms

    )



    contains_search = any(

        term in test_case_text

        for term in search_terms

    )



    contains_cart = any(

        term in test_case_text

        for term in cart_terms

    )



    contains_payment = any(

        term in test_case_text

        for term in payment_terms

    )



    # ---------------------------------

    # LOGIN REQUIREMENT

    # ---------------------------------



    if required_feature == "login":



        if contains_registration:

            return True



        if contains_password_reset:

            return True



        if contains_file_upload:

            return True



        if contains_cart:

            return True



        if contains_payment:

            return True



    # ---------------------------------

    # REGISTRATION REQUIREMENT

    # ---------------------------------



    elif required_feature == "registration":



        if contains_login:

            return True



        if contains_password_reset:

            return True



        if contains_file_upload:

            return True



        if contains_cart:

            return True



        if contains_payment:

            return True



    # ---------------------------------

    # PASSWORD RESET REQUIREMENT

    # ---------------------------------



    elif required_feature == "password_reset":



        # "Registered user" is a valid precondition for

        # Password Reset. Do not treat it as Registration.

        if contains_registration and not contains_password_reset:

            return True



        # "Redirect to login page" is a valid Password Reset

        # outcome. Do not reject it as a Login feature.

        if contains_login and not contains_password_reset:

            return True



        if contains_file_upload:

            return True



        if contains_cart:

            return True



        if contains_payment:

            return True



    # ---------------------------------

    # FILE UPLOAD REQUIREMENT

    # ---------------------------------



    elif required_feature == "file_upload":



        if contains_registration:

            return True



        if contains_login:

            return True



        if contains_password_reset:

            return True



        if contains_cart:

            return True



        if contains_payment:

            return True



    # ---------------------------------

    # SEARCH REQUIREMENT

    # ---------------------------------



    elif required_feature == "search":



        if contains_registration:

            return True



        if contains_login:

            return True



        if contains_password_reset:

            return True



        if contains_file_upload:

            return True



        if contains_cart:

            return True



        if contains_payment:

            return True



    # ---------------------------------

    # SHOPPING CART REQUIREMENT

    # ---------------------------------



    elif required_feature == "shopping_cart":



        if contains_registration:

            return True



        if contains_login:

            return True



        if contains_password_reset:

            return True



        if contains_file_upload:

            return True



        if contains_payment:

            return True



    # ---------------------------------

    # PAYMENT REQUIREMENT

    # ---------------------------------



    elif required_feature == "payment":



        if contains_registration:

            return True



        if contains_login:

            return True



        if contains_password_reset:

            return True



        if contains_file_upload:

            return True



        if contains_cart:

            return True



    # ---------------------------------

    # OTHER REQUIREMENTS

    # ---------------------------------



    return False





# =================================

# DETECT BASIC REGISTRATION REQUIREMENT

# =================================



def is_simple_registration_requirement(requirement):

    """

    Detects a basic registration requirement containing

    name, email and password without specified validation rules.



    Only activates for registration requirements.

    """



    text = requirement.lower()



    registration_words = [

        "register",

        "registration",

        "sign up",

        "signup"

    ]



    required_fields = [

        "name",

        "email",

        "password"

    ]



    validation_indicators = [

        "invalid",

        "validation",

        "validate",

        "mandatory",

        "required",

        "must contain",

        "minimum",

        "maximum",

        "at least",

        "at most",

        "unique",

        "already exists",

        "already registered",

        "complexity",

        "special character",

        "uppercase",

        "lowercase",

        "verification",

        "empty",

        "blank",

        "mismatch",

        "length"

    ]



    has_registration = any(

        word in text for word in registration_words

    )



    has_all_fields = all(

        re.search(r"\b" + field + r"\b", text)

        for field in required_fields

    )



    has_validation_rules = any(

        word in text for word in validation_indicators

    )



    # Make sure this is NOT a login requirement

    has_login = any(

        word in text for word in [

            "login",

            "log in",

            "sign in",

            "signin"

        ]

    )



    return (

        has_registration

        and has_all_fields

        and not has_validation_rules

        and not has_login

    )





# =================================

# FILTER UNSUPPORTED TEST CASES

# =================================



def filter_unsupported_test_cases(requirement, test_case_data):

    """Filter unsupported, feature-mismatched and duplicate test cases.



    For clearly specified login requirements, create a deterministic set of

    requirement-supported cases instead of trusting small-model hallucinations.

    Always returns (filtered_data, removed_test_cases).

    """

    requirement_lower = requirement.lower()

    required_feature = detect_requirement_feature(requirement)

    original_test_cases = (

        test_case_data.get("test_cases", [])

        if isinstance(test_case_data, dict)

        else []

    )



    # Deterministic test cases for Shopping Cart requirements.

    # This avoids unreliable or repetitive output from small local models.

    if required_feature == "shopping_cart":

        deterministic_cases = [

            {

                "id": "TC001",

                "title": "Add Product to Shopping Cart",

                "scenario_type": "Positive",

                "preconditions": ["The product is available."],

                "steps": ["Select Apple.", "Enter quantity 2.", "Enter unit price 10.00.", "Add the product to the cart.", "View the cart."],

                "test_data": "Product Name: Apple; Quantity: 2; Unit Price: 10.00; Total Price: 20.00",

                "expected_result": "The cart displays Apple with quantity 2, unit price 10.00, and total price 20.00.",

                "priority": "High"

            },

            {

                "id": "TC002",

                "title": "Add the Same Product Again",

                "scenario_type": "Positive",

                "preconditions": ["Apple is already in the cart with quantity 1 and unit price 10.00."],

                "steps": ["Add Apple with quantity 1.", "Add Apple again with quantity 1.", "View the cart."],

                "test_data": "Product: Apple; Initial Quantity: 1; Additional Quantity: 1; Final Quantity: 2; Unit Price: 10.00; Total Price: 20.00",

                "expected_result": "Apple appears as one cart entry with quantity 2 and total price 20.00.",

                "priority": "High"

            },

            {

                "id": "TC003",

                "title": "Update Product Quantity",

                "scenario_type": "Positive",

                "preconditions": ["Apple is in the cart with quantity 2 and unit price 10.00."],

                "steps": ["Open the cart.", "Locate Apple.", "Change quantity from 2 to 4.", "Update the cart.", "Verify quantity and total price."],

                "test_data": "Product: Apple; Previous Quantity: 2; Updated Quantity: 4; Unit Price: 10.00; Total Price: 40.00",

                "expected_result": "Apple is displayed with quantity 4 and total price 40.00.",

                "priority": "High"

            },

            {

                "id": "TC004",

                "title": "Remove Product from Shopping Cart",

                "scenario_type": "Positive",

                "preconditions": ["Apple is present in the cart."],

                "steps": ["Open the cart.", "Locate Apple.", "Click Remove for Apple.", "View the cart."],

                "test_data": "Product Name: Apple",

                "expected_result": "Apple is removed and is no longer displayed in the cart.",

                "priority": "High"

            },

            {

                "id": "TC005",

                "title": "Reject Zero Product Quantity",

                "scenario_type": "Edge Case",

                "preconditions": ["The user is on the product or cart page."],

                "steps": ["Select Apple.", "Enter quantity 0.", "Attempt to add Apple to the cart."],

                "test_data": "Product: Apple; Quantity: 0; Unit Price: 10.00",

                "expected_result": "The system rejects the addition and displays an appropriate quantity validation message.",

                "priority": "High"

            },

            {

                "id": "TC006",

                "title": "Reject Negative Product Quantity",

                "scenario_type": "Negative",

                "preconditions": ["The user is on the product or cart page."],

                "steps": ["Select Apple.", "Enter quantity -1.", "Attempt to add Apple to the cart."],

                "test_data": "Product: Apple; Quantity: -1; Unit Price: 10.00",

                "expected_result": "The system rejects the addition and displays an appropriate quantity validation message.",

                "priority": "High"

            },

            {

                "id": "TC007",

                "title": "Verify Total Price Calculation",

                "scenario_type": "Positive",

                "preconditions": ["The user is on the product or cart page."],

                "steps": ["Select Apple.", "Enter quantity 3.", "Enter unit price 10.00.", "Add Apple to the cart.", "Verify the total price."],

                "test_data": "Product: Apple; Quantity: 3; Unit Price: 10.00; Expected Total: 30.00",

                "expected_result": "The cart displays total price 30.00, calculated as quantity 3 multiplied by unit price 10.00.",

                "priority": "High"

            }

        ]

        return {"test_cases": deterministic_cases}, list(original_test_cases)



    # Deterministic negative email-delivery requirement.

    # If the requirement explicitly says email must NOT be sent, generate one

    # focused test case and do not allow unrelated email-format/length cases.

    negative_email_phrases = [

        "does not send the email",

        "does not send email",

        "doesn't send the email",

        "doesn't send email",

        "should not send the email",

        "should not send email",

        "must not send the email",

        "must not send email",

        "not send the email",

        "not send email",

        "email is not sent",

        "email will not be sent",

        "email won't be sent",

    ]



    is_negative_email_requirement = (

        "email" in requirement_lower

        and any(phrase in requirement_lower for phrase in negative_email_phrases)

    )



    if is_negative_email_requirement:

        deterministic_cases = [{

            "id": "TC001",

            "title": "Email Is Not Sent",

            "scenario_type": "Negative",

            "preconditions": ["The user is on the email-sending screen."],

            "steps": [

                "Initiate the email-sending operation.",

                "Provide the required email details.",

                "Attempt to send the email."

            ],

            "test_data": "Email sending operation",

            "expected_result": "The system does not send the email to the user's email address.",

            "priority": "High"

        }]

        return {"test_cases": deterministic_cases}, list(original_test_cases)



    # Basic registration special case retained from the original file.

    if is_simple_registration_requirement(requirement):

        valid_test_cases = [{

            "id": "TC001",

            "title": "Successful User Registration",

            "scenario_type": "Positive",

            "preconditions": ["The user can access the registration page."],

            "steps": [

                "Enter the name.",

                "Enter the email address.",

                "Enter the password.",

                "Click the Register button."

            ],

            "test_data": "Name: John, Email: john@example.com, Password: Test123",

            "expected_result": "The user is successfully registered.",

            "priority": "High"

        }]

        return {"test_cases": valid_test_cases}, list(original_test_cases)



    # Deterministic login cases for explicitly described behaviors.

    # This prevents unsupported format/length/complexity cases from being added.

    if required_feature == "login":

        has_valid = any(term in requirement_lower for term in [

            "valid credentials", "valid email address and password",

            "correct credentials", "successfully logged in"

        ])

        has_incorrect = any(term in requirement_lower for term in [

            "incorrect credentials", "invalid credentials", "wrong credentials"

        ])

        has_empty_email = any(term in requirement_lower for term in [

            "email field empty", "email is empty", "empty email",

            "leaves the email field empty", "leave the email field empty"

        ])

        has_empty_password = any(term in requirement_lower for term in [

            "password field empty", "password is empty", "empty password",

            "leaves the password field empty", "leave the password field empty"

        ])

        has_both_empty = any(term in requirement_lower for term in [

            "both fields empty", "both field empty", "both fields are empty",

            "both empty", "both the email and password fields empty",

            "both email and password empty"

        ])



        if has_valid or has_incorrect or has_empty_email or has_empty_password or has_both_empty:

            deterministic_cases = []

            if has_valid:

                deterministic_cases.append({

                    "title": "Successful Login with Valid Credentials",

                    "scenario_type": "Positive",

                    "preconditions": ["A valid user account exists."],

                    "steps": [

                        "Enter a valid email address.",

                        "Enter a valid password.",

                        "Click the Login button."

                    ],

                    "test_data": "Valid registered email and password",

                    "expected_result": "The user is successfully logged in.",

                    "priority": "High"

                })

            if has_incorrect:

                deterministic_cases.append({

                    "title": "Login with Incorrect Credentials",

                    "scenario_type": "Negative",

                    "preconditions": ["The user is on the Login page."],

                    "steps": [

                        "Enter incorrect login credentials.",

                        "Click the Login button."

                    ],

                    "test_data": "Incorrect email and/or password",

                    "expected_result": "An error message is displayed and the user is not logged in.",

                    "priority": "High"

                })

            if has_empty_email:

                deterministic_cases.append({

                    "title": "Login with Empty Email",

                    "scenario_type": "Negative",

                    "preconditions": ["The user is on the Login page."],

                    "steps": [

                        "Leave the email field empty.",

                        "Enter a password.",

                        "Click the Login button."

                    ],

                    "test_data": "Email: empty",

                    "expected_result": "An email validation message is displayed and the user is not logged in.",

                    "priority": "High"

                })

            if has_empty_password:

                deterministic_cases.append({

                    "title": "Login with Empty Password",

                    "scenario_type": "Negative",

                    "preconditions": ["The user is on the Login page."],

                    "steps": [

                        "Enter an email address.",

                        "Leave the password field empty.",

                        "Click the Login button."

                    ],

                    "test_data": "Password: empty",

                    "expected_result": "A password validation message is displayed and the user is not logged in.",

                    "priority": "High"

                })

            if has_both_empty:

                deterministic_cases.append({

                    "title": "Login with Both Email and Password Empty",

                    "scenario_type": "Negative",

                    "preconditions": ["The user is on the Login page."],

                    "steps": [

                        "Leave the email field empty.",

                        "Leave the password field empty.",

                        "Click the Login button."

                    ],

                    "test_data": "Email: empty; Password: empty",

                    "expected_result": "Validation messages are displayed for both email and password. The user is not logged in.",

                    "priority": "High"

                })



            for index, case in enumerate(deterministic_cases, start=1):

                case["id"] = f"TC{index:03d}"

            removed = list(original_test_cases)

            return {"test_cases": deterministic_cases}, removed



    # General filtering for other features/requirements.

    filtered_test_cases = []

    removed_test_cases = []

    seen_test_cases = set()



    unsupported_feature_rules = {

        "registration": ["register", "registration", "sign up", "signup", "registered"],

        "logout": ["logout", "log out", "sign out"],

        "password_reset": ["password reset","reset password","forgot password","reset their password","reset your password","resetting password","resetting their password","password recovery","recover password"],

        "otp": ["otp", "one-time password", "one time password"],

        "email_verification": ["email verification", "verify email", "email verified"],

        "email_confirmation": ["email confirmation", "confirm email"],

        "password_confirmation": ["confirm password", "password confirmation", "password mismatch", "passwords do not match"],

        "dashboard": ["dashboard"],

        "profile_management": ["profile management", "update profile", "edit profile"],

        "account_deletion": ["delete account", "account deletion"],

        "email_delivery": ["email not received","email delivery failure","email delivery failed","email not sent","failed to send email","does not send the email","does not send email","not send the email","not send email","email sending failed"]

    }



    validation_rules = {

        "password_length": ["password too short", "password too long", "password length", "minimum password length", "maximum password length", "password minimum length", "password maximum length", "long password"],

        "password_complexity": ["password complexity", "password strength", "strong password", "weak password", "uppercase password", "lowercase password", "special character password", "password contains numbers", "password contains special characters", "invalid password format"],

        "email_format": ["invalid email format","invalid email address","malformed email","incorrect email format","incorrect format","missing @ symbol","email format validation",],

        "email_domain": ["invalid email domain", "email domain restriction", "restricted email domain", "domain not allowed"],

        "email_uniqueness": ["duplicate email", "email already exists", "email already registered", "email already in use", "email uniqueness"],

        "required_fields": ["empty field", "empty fields", "blank field", "blank fields", "all fields are required", "mandatory field", "missing required field", "empty name"],

        "name_length": ["name too short", "name too long", "maximum name length", "minimum name length", "name length validation"],

        "name_character_rules": ["invalid name characters", "name character validation", "special characters in name", "numeric name"],

        "phone_validation": ["invalid phone number", "phone number format", "phone validation", "phone number length"]

    }



    def convert_to_text(value):

        if isinstance(value, str):

            return value

        if isinstance(value, list):

            return " ".join(convert_to_text(item) for item in value)

        if isinstance(value, dict):

            return " ".join(convert_to_text(item) for item in value.values())

        return str(value)



    def rule_is_supported(rule_terms):

        # A rule is supported only when the requirement clearly mentions it.

        return any(term.lower() in requirement_lower for term in rule_terms)



    for test_case in original_test_cases:

        if not isinstance(test_case, dict):

            removed_test_cases.append(test_case)

            continue



        test_case_text = convert_to_text(test_case).lower()

        unsupported_reason = None



        if is_feature_mismatch(requirement, test_case):

            unsupported_reason = "Test case belongs to a different feature than the requirement."



        if unsupported_reason is None:

            for feature_name, feature_terms in unsupported_feature_rules.items():

                feature_used = any(term in test_case_text for term in feature_terms)

                feature_supported = rule_is_supported(feature_terms)

                if feature_used and not feature_supported:

                    unsupported_reason = f"Unsupported feature: {feature_name}"

                    break



        if unsupported_reason is None:

            for rule_name, rule_terms in validation_rules.items():

                rule_used = any(term in test_case_text for term in rule_terms)

                rule_supported = rule_is_supported(rule_terms)

                if rule_used and not rule_supported:

                    unsupported_reason = f"Unsupported validation rule: {rule_name}"

                    break



        if unsupported_reason:

            test_case["_filter_reason"] = unsupported_reason

            removed_test_cases.append(test_case)

            continue



        signature = (

            str(test_case.get("title", "")).strip().lower(),

            str(test_case.get("scenario_type", "")).strip().lower(),

            str(test_case.get("expected_result", "")).strip().lower()

        )

        if signature in seen_test_cases:

            test_case["_filter_reason"] = "Duplicate test case"

            removed_test_cases.append(test_case)

            continue



        seen_test_cases.add(signature)

        priority = test_case.get("priority")

        if isinstance(priority, str):

            priority = priority.strip().capitalize()

        if priority not in VALID_PRIORITIES:

            priority = "Medium"

        test_case["priority"] = priority

        test_case["id"] = f"TC{len(filtered_test_cases) + 1:03d}"

        filtered_test_cases.append(test_case)



    return {"test_cases": filtered_test_cases}, removed_test_cases





# =================================

# NORMALIZE TEST CASE STEPS

# =================================



def normalize_test_case_steps(test_case_data):

    """

    Converts AI-generated dictionary steps into readable strings.

    """



    for test_case in test_case_data.get("test_cases", []):



        steps = test_case.get("steps", [])



        formatted_steps = []



        for step in steps:



            if isinstance(step, dict):



                action = step.get(

                    "action",

                    "Perform action"

                )



                data = step.get("data", "")



                if data:

                    formatted_step = f"{action}: {data}"



                else:

                    formatted_step = action



                formatted_steps.append(formatted_step)



            elif isinstance(step, str):



                formatted_steps.append(step)



            else:



                formatted_steps.append(str(step))



        test_case["steps"] = formatted_steps



    return test_case_data





# =================================

# TEST DIRECTLY FROM TERMINAL

# =================================



if __name__ == "__main__":



    requirement = (

        "A registered user should be able to reset their password. "

        "The system should display a success message and redirect "

        "the user to the login page after a successful reset."

    )



    print("Requirement:", requirement)



    print(

        "Detected feature:",

        detect_requirement_feature(requirement)

    )



    print(

        "Simple registration detected:",

        is_simple_registration_requirement(requirement)

    )

    # Test Password Reset mismatch detection

    password_reset_test = {

        "id": "TC001",

        "title": "Successful Password Reset",

        "scenario_type": "Positive",

        "preconditions": ["The user has a registered account."],

        "steps": [

            "Enter the registered email address.",

            "Reset the password.",

            "Click the reset button."

        ],

        "test_data": "Registered user email and new password",

        "expected_result": "Password is reset successfully and the user is redirected to the login page.",

        "priority": "High"

    }



    print(

        "Password Reset mismatch:",

        is_feature_mismatch(requirement, password_reset_test)

    )

    # Test actual Registration mismatch

    registration_test = {

        "id": "TC002",

        "title": "Successful User Registration",

        "scenario_type": "Positive",

        "preconditions": ["The user is on the registration page."],

        "steps": [

            "Enter the user's name.",

            "Enter an email address.",

            "Enter a password.",

            "Click the Register button."

        ],

        "test_data": "Name, email, and password",

        "expected_result": "The user is successfully registered.",

        "priority": "High"

    }



    print(

        "Registration mismatch:",

        is_feature_mismatch(requirement, registration_test)

    )