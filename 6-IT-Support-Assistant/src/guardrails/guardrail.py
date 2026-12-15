# INPUT VALIDATION GAURDRAIL

def validate_user_input(user_query, employee_id):

    errors = []

    query = str(user_query or "").strip()
    employee_id = str(employee_id or "").strip()

    # Validate Employee ID
    if not employee_id:
        errors.append("Employee ID cannot be empty.")

    elif len(employee_id) < 4 or len(employee_id) > 10:
        errors.append(
            "Employee ID must be between 4 and 10 characters."
        )

    # Independently check Employee ID control characters
    if any(ord(ch) < 32 for ch in employee_id):
        errors.append("Employee ID contains invalid characters.")

    # Validate query
    if not query:
        errors.append("Query cannot be empty.")

    elif  len(query) > 2000:
        errors.append(
            "Query must contain less than 2000 characters."
        )


    if any(
        ord(ch) < 32 and ch not in "\n\r\t"
        for ch in query
    ):
        errors.append("Query contains invalid characters.")

    return query, employee_id, errors


def validate_interrupt_input(user_response):

    errors = []

    response = str(user_response or "").strip()

    if not response:
        errors.append("Please provide your response.")

    elif len(response) > 2000:
        errors.append("Response is too long.")

    return response, errors
