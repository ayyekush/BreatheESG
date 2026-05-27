from rest_framework.permissions import BasePermission

from core.models import TenantProfile


class IsTenantMember(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return TenantProfile.objects.filter(user=request.user).exists()
