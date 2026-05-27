from core.models import Organization, TenantProfile


def get_tenant_for_user(user) -> Organization | None:
    profile = TenantProfile.objects.filter(user=user).select_related("organization").first()
    return profile.organization if profile else None


def get_profile(user) -> TenantProfile | None:
    return TenantProfile.objects.filter(user=user).select_related("organization").first()
