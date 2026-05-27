from pathlib import Path

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from core.models import DataSource, Organization, TenantProfile
from core.services.ingestion import process_upload


class Command(BaseCommand):
    help = "Seed demo organization, users, data sources, and optional sample uploads"

    def add_arguments(self, parser):
        parser.add_argument(
            "--load-samples",
            action="store_true",
            help="Upload sample CSV files from /samples or ../samples",
        )

    def handle(self, *args, **options):
        org, _ = Organization.objects.get_or_create(
            slug="acme-manufacturing",
            defaults={"name": "ACME Manufacturing GmbH"},
        )

        sources_config = [
            ("SAP Fuel & Procurement", DataSource.SourceType.SAP_FUEL),
            ("Grid Electricity Portal", DataSource.SourceType.UTILITY_ELECTRICITY),
            ("Corporate Travel (Concur)", DataSource.SourceType.TRAVEL_EXPENSE),
        ]
        for name, stype in sources_config:
            DataSource.objects.get_or_create(
                tenant=org,
                source_type=stype,
                defaults={"name": name},
            )

        users = [
            ("analyst", "analyst@demo.local", "demo-analyst-2024", "analyst"),
            ("admin", "admin@demo.local", "demo-admin-2024", "admin"),
        ]
        admin_user = None
        for username, email, password, role in users:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"email": email, "is_staff": role == "admin"},
            )
            if created:
                user.set_password(password)
                user.save()
            TenantProfile.objects.get_or_create(
                user=user,
                organization=org,
                defaults={"role": role},
            )
            if role == "admin":
                admin_user = user
            self.stdout.write(self.style.SUCCESS(f"User {username} / {password} ({role})"))

        if options["load_samples"] and admin_user:
            samples_dir = self._find_samples_dir()
            if samples_dir:
                mapping = {
                    "sap_fuel_procurement.csv": DataSource.SourceType.SAP_FUEL,
                    "utility_electricity.csv": DataSource.SourceType.UTILITY_ELECTRICITY,
                    "travel_expenses.csv": DataSource.SourceType.TRAVEL_EXPENSE,
                }
                for filename, stype in mapping.items():
                    path = samples_dir / filename
                    if path.exists():
                        ds = DataSource.objects.get(tenant=org, source_type=stype)
                        content = path.read_bytes()
                        run = process_upload(org, ds, content, filename, admin_user)
                        self.stdout.write(f"Loaded {filename}: run #{run.id} ({run.status})")
            else:
                self.stdout.write(self.style.WARNING("samples/ directory not found"))

        self.stdout.write(self.style.SUCCESS("Demo seed complete."))

    def _find_samples_dir(self) -> Path | None:
        candidates = [
            Path("/samples"),
            Path(__file__).resolve().parents[4] / "samples",
            Path(__file__).resolve().parents[5] / "samples",
        ]
        for p in candidates:
            if p.is_dir():
                return p
        return None
