from rest_framework import status
from rest_framework.exceptions import APIException


class BookingError(APIException):
    """A booking rule was broken. The message is shown to the patient."""

    status_code = status.HTTP_409_CONFLICT
    default_code = "booking_error"
