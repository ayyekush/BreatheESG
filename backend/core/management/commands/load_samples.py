from pathlib import Path

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from core.models import DataSource, Organization
from core.services.ingestion import process_upload

SAMPLE_FILES = {
    "sap_fuel_procurement.csv": "sap_fuel",
    "utility_electricity.csv": "utility_electricity",
    "travel_expenses.csv": "travel_expense",
}


class Command(BaseCommand):
    help = "Load sample CSV files into the demo tenant"

    def handle(self, *args, **options):
        org = Organization.objects.get(slug="acme-manufacturing")
        user = User.objects.filter(username="admin").first() or User.objects.first()
        if not user:
            self.stderr.write("Run seed_demo first")
            return

        samples_dir = Path(__file__).resolve().parents[4] / "samples"
        if not samples_dir.is_dir():
            samples_dir = Path(__file__).resolve().parents[5] / "samples"

        for filename, source_type in SAMPLE_FILES.items():
            path = samples_dir / filename
            if not path.exists():
                self.stdout.write(self.style.WARNING(f"Missing {path}"))
                continue
            ds = DataSource.objects.get(tenant=org, source_type=source_type)
            run = process_upload(org, ds, path.read_bytes(), filename, user)
            self.stdout.write(self.style.SUCCESS(f"{filename} → run {run.id} ({run.status})"))
