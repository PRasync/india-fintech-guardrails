def increase_credit_limit(borrower, customer_request):
    if not customer_request.explicit_consent:
        raise PermissionError("Limit increase needs an explicit borrower request")
    return assess_and_record(borrower, customer_request)
