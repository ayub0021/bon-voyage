from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        response.data = {
            "error": {
                "code": "validation_error" if response.status_code == 400 else "api_error",
                "message": "Request could not be processed.",
                "details": response.data,
            }
        }
    return response
