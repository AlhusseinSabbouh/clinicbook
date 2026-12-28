from rest_framework.permissions import BasePermission


class IsPatient(BasePermission):
    """Allow only signed-in users who have a patient profile."""

    message = "Only patients can do this."

    def has_permission(self, request, view):
        return bool(request.user.is_authenticated and hasattr(request.user, "patient"))
