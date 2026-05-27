from pathlib import Path

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from core.models import DataSource, Organization, UserProfile
from core.services.ingestion import process_upload

def _samples_dir() -> Path:
    candidates = [
        Path(__file__).resolve().parents[4] / "samples",
        Path("/samples"),
        Path.cwd().parent / "samples",
    ]
    for path in candidates:
        if path.is_dir():
            return path
    return candidates[0]

SAMPLE_FILES = {
    DataSource.SOURCE_SAP_FUEL: "sap_fuel_procurement.csv",
    DataSource.SOURCE_UTILITY: "utility_electricity.csv",
    DataSource.SOURCE_TRAVEL: "corporate_travel.csv",
}

SOURCE_NAMES = {
    DataSource.SOURCE_SAP_FUEL: "SAP fuel & procurement export",
    DataSource.SOURCE_UTILITY: "Utility electricity portal",
    DataSource.SOURCE_TRAVEL: "Corporate travel (Concur-style)",
}


class Command(BaseCommand):
    help = "Seed demo tenant, users, data sources, and load sample CSVs."

    def handle(self, *args, **options):
        org, _ = Organization.objects.get_or_create(
            slug="demo-manufacturing",
            defaults={"name": "Demo Manufacturing GmbH"},
        )
        self.stdout.write(f"Tenant: {org.name}")

        users = [
            ("analyst", "analyst", "analyst", "Analyst"),
            ("admin", "admin", "admin", "Admin"),
        ]
        for username, password, role, first in users:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"first_name": first, "is_staff": role == "admin"},
            )
            if created:
                user.set_password(password)
                user.save()
            UserProfile.objects.update_or_create(
                user=user,
                defaults={"tenant": org, "role": role},
            )
            self.stdout.write(f"  User {username} / {password} ({role})")

        for source_type, label in SOURCE_NAMES.items():
            DataSource.objects.get_or_create(
                tenant=org,
                source_type=source_type,
                defaults={"name": label, "description": f"Demo {label}"},
            )

        admin = User.objects.get(username="admin")
        for source_type, filename in SAMPLE_FILES.items():
            path = _samples_dir() / filename
            if not path.exists():
                self.stderr.write(f"Missing sample: {path}")
                continue
            ds = DataSource.objects.get(tenant=org, source_type=source_type)
            content = path.read_bytes()
            run = process_upload(
                tenant=org,
                data_source=ds,
                file_name=filename,
                content=content,
                user=admin,
            )
            self.stdout.write(
                f"  Loaded {filename}: {run.status} "
                f"({run.success_count} ok, {run.failed_count} failed)"
            )

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
