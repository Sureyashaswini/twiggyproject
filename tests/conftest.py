import os
import tempfile
import pytest

_TMP_DB = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_TMP_DB.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP_DB.name}"

from fastapi.testclient import TestClient  # noqa: E402
from pathlib import Path  # noqa: E402
from app.db import init_db, Session  # noqa: E402
from app.importer import import_zip  # noqa: E402
from app.main import app  # noqa: E402

DATASET_ZIP = Path(__file__).resolve().parent.parent / "data" / "twiggy_genie_v1.zip"


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    init_db()
    db = Session()
    try:
        import_zip(db, str(DATASET_ZIP), clear_existing=True, seed_offers=True)
    finally:
        db.close()
    yield
    try:
        os.unlink(_TMP_DB.name)
    except OSError:
        pass


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


def make_token(client: TestClient, **profile) -> tuple[str, dict]:
    """Use the exact official automated-test contract: {diet, allergens, city, budget}."""
    defaults = {
        "diet": "veg",
        "allergens": ["peanut"],
        "city": "Bengaluru",
        "budget": 500,
    }
    defaults.update(profile)
    r = client.post("/api/eval/token", json=defaults)
    assert r.status_code == 200
    data = r.json()
    return data["token"], {"Authorization": f"Bearer {data['token']}"}
