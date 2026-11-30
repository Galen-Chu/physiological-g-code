"""Phase 5: reference CSV — codon/hexagram reference data as flat CSV."""
import csv
import io

import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


@pytest.fixture(scope="module")
def loaded_data(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock():
        call_command("load_codons", verbosity=0)
        call_command("load_hexagrams", verbosity=0)


@pytest.fixture
def auth_client(db):
    """A JWT-authenticated client (the project uses simplejwt, not sessions)."""
    from django.contrib.auth import get_user_model

    User = get_user_model()
    User.objects.create_user(username="csvtest", password="a-secure-password-123")
    client = APIClient()
    resp = client.post(
        "/api/auth/login/",
        {
            "username": "csvtest",
            "password": "a-secure-password-123",
        },
        format="json",
    )
    assert resp.status_code == 200, f"login failed: {resp.status_code}"
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {resp.data["access"]}')
    return client


@pytest.mark.usefixtures("loaded_data")
class TestReferenceCSV:
    def test_reference_csv_serves_all_64(self, auth_client):
        response = auth_client.get("/api/export/reference_csv/")
        assert response.status_code == 200
        assert response["Content-Type"].startswith("text/csv")
        assert "physiological_gcode_reference_" in response["Content-Disposition"]

        rows = list(csv.reader(io.StringIO(response.content.decode("utf-8"))))
        assert rows[0] == [
            "table",
            "key",
            "amino_acid",
            "amino_acid_code",
            "amino_acid_full_name",
            "binary",
        ]
        codon_rows = [r for r in rows if r and r[0] == "codon"]
        hexagram_rows = [r for r in rows if r and r[0] == "hexagram"]
        assert len(codon_rows) == 64
        assert len(hexagram_rows) == 64

    def test_reference_csv_is_deterministic(self, auth_client):
        r1 = auth_client.get("/api/export/reference_csv/")
        r2 = auth_client.get("/api/export/reference_csv/")
        assert r1.content == r2.content
