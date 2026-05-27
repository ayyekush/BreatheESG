from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db.models import Q
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.models import ActivityRecord, AnalystAction, AuditEvent, DataSource, IngestionRun
from core.permissions import IsTenantMember
from core.serializers import (
    ActivityRecordSerializer,
    ActivityUpdateSerializer,
    AnalystActionSerializer,
    AuditEventSerializer,
    DashboardStatsSerializer,
    DataSourceSerializer,
    IngestionRunSerializer,
    UserSerializer,
)
from core.services.ingestion import process_upload, record_analyst_action
from core.tenant import get_profile, get_tenant_for_user


@api_view(["GET"])
@permission_classes([AllowAny])
@ensure_csrf_cookie
def csrf(request):
    return Response({"detail": "CSRF cookie set"})


class AuthLoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get("username", "")
        password = request.data.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is None:
            return Response({"detail": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)
        login(request, user)
        return Response(UserSerializer(user).data)


class AuthLogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response({"detail": "Logged out"})


class AuthMeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class DataSourceListView(APIView):
    permission_classes = [IsAuthenticated, IsTenantMember]

    def get(self, request):
        tenant = get_tenant_for_user(request.user)
        sources = DataSource.objects.filter(tenant=tenant, is_active=True)
        return Response(DataSourceSerializer(sources, many=True).data)


class IngestionUploadView(APIView):
    permission_classes = [IsAuthenticated, IsTenantMember]

    def post(self, request):
        tenant = get_tenant_for_user(request.user)
        source_id = request.data.get("data_source_id")
        file = request.FILES.get("file")
        if not file:
            return Response({"detail": "file is required"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            data_source = DataSource.objects.get(id=source_id, tenant=tenant)
        except DataSource.DoesNotExist:
            return Response({"detail": "Invalid data source"}, status=status.HTTP_400_BAD_REQUEST)

        content = file.read()
        run = process_upload(tenant, data_source, content, file.name, request.user)
        return Response(IngestionRunSerializer(run).data, status=status.HTTP_201_CREATED)


class IngestionRunListView(APIView):
    permission_classes = [IsAuthenticated, IsTenantMember]

    def get(self, request):
        tenant = get_tenant_for_user(request.user)
        runs = IngestionRun.objects.filter(tenant=tenant).select_related("data_source")[:50]
        return Response(IngestionRunSerializer(runs, many=True).data)


class DashboardView(APIView):
    permission_classes = [IsAuthenticated, IsTenantMember]

    def get(self, request):
        tenant = get_tenant_for_user(request.user)
        activities = ActivityRecord.objects.filter(tenant=tenant)
        pending = activities.filter(
            review_status=ActivityRecord.ReviewStatus.PENDING, is_suspicious=False
        ).exclude(suspicion_reasons__icontains="parse_failure").count()
        failed = activities.filter(suspicion_reasons__icontains="parse_failure").count()
        suspicious = activities.filter(is_suspicious=True, review_status=ActivityRecord.ReviewStatus.PENDING).count()
        locked = activities.filter(review_status=ActivityRecord.ReviewStatus.LOCKED).count()
        runs = IngestionRun.objects.filter(tenant=tenant).select_related("data_source")[:10]
        data = {
            "pending_review": pending,
            "failed_parse": failed,
            "suspicious": suspicious,
            "locked": locked,
            "ingestion_runs": runs,
        }
        return Response(DashboardStatsSerializer(data).data)


class ActivityListView(APIView):
    permission_classes = [IsAuthenticated, IsTenantMember]

    def get(self, request):
        tenant = get_tenant_for_user(request.user)
        queue = request.query_params.get("queue", "pending")
        qs = ActivityRecord.objects.filter(tenant=tenant).select_related("raw_record", "data_source")

        if queue == "failed":
            qs = qs.filter(suspicion_reasons__icontains="parse_failure")
        elif queue == "suspicious":
            qs = qs.filter(is_suspicious=True).exclude(suspicion_reasons__icontains="parse_failure")
        elif queue == "locked":
            qs = qs.filter(review_status=ActivityRecord.ReviewStatus.LOCKED)
        else:
            qs = qs.filter(
                review_status=ActivityRecord.ReviewStatus.PENDING,
                is_suspicious=False,
            ).exclude(suspicion_reasons__icontains="parse_failure")

        scope = request.query_params.get("scope")
        if scope:
            qs = qs.filter(scope=scope)

        source_type = request.query_params.get("source_type")
        if source_type:
            qs = qs.filter(source_type=source_type)

        search = request.query_params.get("q")
        if search:
            qs = qs.filter(
                Q(facility__icontains=search)
                | Q(description__icontains=search)
                | Q(external_reference__icontains=search)
            )

        page_size = min(int(request.query_params.get("page_size", 25)), 100)
        page = int(request.query_params.get("page", 1))
        start = (page - 1) * page_size
        total = qs.count()
        items = qs[start : start + page_size]
        return Response(
            {
                "count": total,
                "page": page,
                "results": ActivityRecordSerializer(items, many=True).data,
            }
        )


class ActivityDetailView(APIView):
    permission_classes = [IsAuthenticated, IsTenantMember]

    def get(self, request, pk):
        tenant = get_tenant_for_user(request.user)
        try:
            activity = ActivityRecord.objects.select_related("raw_record").get(pk=pk, tenant=tenant)
        except ActivityRecord.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
        actions = AnalystAction.objects.filter(activity=activity)[:20]
        audits = AuditEvent.objects.filter(
            tenant=tenant, entity_type="ActivityRecord", entity_id=activity.id
        )[:20]
        return Response(
            {
                "activity": ActivityRecordSerializer(activity).data,
                "actions": AnalystActionSerializer(actions, many=True).data,
                "audit_trail": AuditEventSerializer(audits, many=True).data,
            }
        )

    def patch(self, request, pk):
        tenant = get_tenant_for_user(request.user)
        profile = get_profile(request.user)
        try:
            activity = ActivityRecord.objects.get(pk=pk, tenant=tenant)
        except ActivityRecord.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)

        if activity.review_status == ActivityRecord.ReviewStatus.LOCKED:
            return Response({"detail": "Record is locked"}, status=status.HTTP_403_FORBIDDEN)

        ser = ActivityUpdateSerializer(activity, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        changes = {k: {"old": getattr(activity, k), "new": v} for k, v in ser.validated_data.items()}
        ser.save()
        record_analyst_action(activity, request.user, "edit", request.data.get("note", ""), changes)
        return Response(ActivityRecordSerializer(activity).data)


class ActivityReviewView(APIView):
    permission_classes = [IsAuthenticated, IsTenantMember]

    def post(self, request, pk):
        tenant = get_tenant_for_user(request.user)
        profile = get_profile(request.user)
        action = request.data.get("action")
        note = request.data.get("note", "")

        try:
            activity = ActivityRecord.objects.get(pk=pk, tenant=tenant)
        except ActivityRecord.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)

        if activity.review_status == ActivityRecord.ReviewStatus.LOCKED and action != "lock":
            return Response({"detail": "Record is locked"}, status=status.HTTP_403_FORBIDDEN)

        if action == "approve":
            activity.review_status = ActivityRecord.ReviewStatus.APPROVED
            activity.save(update_fields=["review_status", "updated_at"])
            record_analyst_action(activity, request.user, "approve", note)
        elif action == "reject":
            activity.review_status = ActivityRecord.ReviewStatus.REJECTED
            activity.save(update_fields=["review_status", "updated_at"])
            record_analyst_action(activity, request.user, "reject", note)
        elif action == "lock":
            if profile and profile.role != "admin":
                return Response({"detail": "Admin only"}, status=status.HTTP_403_FORBIDDEN)
            activity.review_status = ActivityRecord.ReviewStatus.LOCKED
            activity.save(update_fields=["review_status", "updated_at"])
            record_analyst_action(activity, request.user, "lock", note)
        else:
            return Response({"detail": "action must be approve, reject, or lock"}, status=400)

        return Response(ActivityRecordSerializer(activity).data)
