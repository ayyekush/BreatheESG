from django.contrib.auth import login, logout
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import generics, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.permissions import IsTenantAdmin, IsTenantUser
from api.serializers import (
    ActivityRecordSerializer,
    ActivityReviewSerializer,
    AuditEventSerializer,
    DashboardStatsSerializer,
    DataSourceSerializer,
    IngestionRunSerializer,
    LoginSerializer,
    UserSerializer,
)
from core.models import ActivityRecord, AuditEvent, DataSource, IngestionRun
from core.rules import apply_suspicious_flags
from core.services.ingestion import process_upload


def tenant_for(request):
    return request.user.profile.tenant


class CsrfView(APIView):
    permission_classes = []

    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        return Response({"detail": "CSRF cookie set"})


class LoginView(APIView):
    permission_classes = []

    def post(self, request):
        ser = LoginSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = authenticate(
            request,
            username=ser.validated_data["username"],
            password=ser.validated_data["password"],
        )
        if not user or not hasattr(user, "profile"):
            return Response({"detail": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)
        login(request, user)
        return Response(UserSerializer(user).data)


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response({"detail": "Logged out"})


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class DataSourceListView(generics.ListAPIView):
    serializer_class = DataSourceSerializer

    def get_queryset(self):
        return DataSource.objects.filter(tenant=tenant_for(self.request), is_active=True)


class IngestionRunListView(generics.ListAPIView):
    serializer_class = IngestionRunSerializer

    def get_queryset(self):
        qs = IngestionRun.objects.filter(tenant=tenant_for(self.request)).select_related(
            "data_source"
        )
        source = self.request.query_params.get("source_type")
        if source:
            qs = qs.filter(data_source__source_type=source)
        return qs


class UploadCSVView(APIView):
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        data_source_id = request.data.get("data_source_id")
        file = request.FILES.get("file")
        if not data_source_id or not file:
            return Response(
                {"detail": "data_source_id and file are required"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        tenant = tenant_for(request)
        try:
            ds = DataSource.objects.get(pk=data_source_id, tenant=tenant)
        except DataSource.DoesNotExist:
            return Response({"detail": "Data source not found"}, status=status.HTTP_404_NOT_FOUND)

        content = file.read()
        run = process_upload(
            tenant=tenant,
            data_source=ds,
            file_name=file.name,
            content=content,
            user=request.user,
        )
        return Response(IngestionRunSerializer(run).data, status=status.HTTP_201_CREATED)


class DashboardView(APIView):
    def get(self, request):
        tenant = tenant_for(request)
        activities = ActivityRecord.objects.filter(tenant=tenant)
        failed_runs = IngestionRun.objects.filter(
            tenant=tenant, status=IngestionRun.STATUS_FAILED
        ).count()
        runs = (
            IngestionRun.objects.filter(tenant=tenant)
            .values("data_source__source_type")
            .annotate(count=Count("id"))
        )
        runs_by_source = {r["data_source__source_type"]: r["count"] for r in runs}
        data = {
            "pending_count": activities.filter(review_status=ActivityRecord.REVIEW_PENDING).count(),
            "failed_count": failed_runs
            + activities.filter(suspicious_flags__contains=["parse_failure"]).count(),
            "suspicious_count": activities.filter(is_suspicious=True).count(),
            "approved_count": activities.filter(
                review_status=ActivityRecord.REVIEW_APPROVED
            ).count(),
            "runs_by_source": runs_by_source,
        }
        return Response(DashboardStatsSerializer(data).data)


class ActivityListView(generics.ListAPIView):
    serializer_class = ActivityRecordSerializer

    def get_queryset(self):
        tenant = tenant_for(self.request)
        qs = ActivityRecord.objects.filter(tenant=tenant).select_related(
            "raw_record", "ingestion_run"
        )
        queue = self.request.query_params.get("queue")
        if queue == "pending":
            qs = qs.filter(review_status=ActivityRecord.REVIEW_PENDING, is_suspicious=False)
        elif queue == "suspicious":
            qs = qs.filter(is_suspicious=True).exclude(
                review_status=ActivityRecord.REVIEW_LOCKED
            )
        elif queue == "failed":
            qs = qs.filter(
                Q(review_status=ActivityRecord.REVIEW_REJECTED)
                | Q(raw_record__parse_status="failed")
            )
        elif queue == "approved":
            qs = qs.filter(review_status=ActivityRecord.REVIEW_APPROVED)
        status_filter = self.request.query_params.get("review_status")
        if status_filter:
            qs = qs.filter(review_status=status_filter)
        scope = self.request.query_params.get("scope")
        if scope:
            qs = qs.filter(scope=scope)
        return qs.distinct()


class ActivityDetailView(generics.RetrieveAPIView):
    serializer_class = ActivityRecordSerializer

    def get_queryset(self):
        return ActivityRecord.objects.filter(tenant=tenant_for(self.request)).select_related(
            "raw_record"
        )


class ActivityReviewView(APIView):
    def post(self, request, pk):
        tenant = tenant_for(request)
        try:
            activity = ActivityRecord.objects.select_related("raw_record").get(
                pk=pk, tenant=tenant
            )
        except ActivityRecord.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)

        if activity.review_status == ActivityRecord.REVIEW_LOCKED:
            return Response(
                {"detail": "Record is locked for audit"},
                status=status.HTTP_409_CONFLICT,
            )

        ser = ActivityReviewSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        action = ser.validated_data["action"]
        notes = ser.validated_data.get("notes", "")
        before = ActivityRecordSerializer(activity).data

        audit_action = AuditEvent.ACTION_APPROVE
        if action == "approve":
            activity.review_status = ActivityRecord.REVIEW_APPROVED
        elif action == "reject":
            activity.review_status = ActivityRecord.REVIEW_REJECTED
            audit_action = AuditEvent.ACTION_REJECT
        elif action == "lock":
            if request.user.profile.role != "admin":
                return Response(
                    {"detail": "Only admins can lock records"},
                    status=status.HTTP_403_FORBIDDEN,
                )
            activity.review_status = ActivityRecord.REVIEW_LOCKED
            audit_action = AuditEvent.ACTION_LOCK
        elif action == "unlock":
            if request.user.profile.role != "admin":
                return Response(status=status.HTTP_403_FORBIDDEN)
            activity.review_status = ActivityRecord.REVIEW_APPROVED
            audit_action = AuditEvent.ACTION_UNLOCK

        apply_suspicious_flags(activity)
        activity.save()
        after = ActivityRecordSerializer(activity).data
        AuditEvent.objects.create(
            tenant=tenant,
            activity=activity,
            user=request.user,
            action=audit_action,
            notes=notes,
            before_state=before,
            after_state=after,
        )
        return Response(after)


class ActivityAuditTrailView(generics.ListAPIView):
    serializer_class = AuditEventSerializer

    def get_queryset(self):
        tenant = tenant_for(self.request)
        activity_id = self.kwargs["pk"]
        return AuditEvent.objects.filter(tenant=tenant, activity_id=activity_id)
