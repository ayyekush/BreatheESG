from rest_framework.permissions import BasePermission


class IsTenantUser(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and hasattr(request.user, "profile")
        )


class IsTenantAdmin(BasePermission):
    def has_permission(self, request, view):
        return (
            IsTenantUser().has_permission(request, view)
            and request.user.profile.role == "admin"
        )
