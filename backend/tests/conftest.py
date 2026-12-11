from backend.tests.helpers import PASSWORD, WITH_FIREBASE, Api, app, code_for, project_payload  # first: sets the environment

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def _current_method(request):
    """With TEST_AUTH=firebase the whole suite runs on Firebase accounts; tests about codes keep using codes."""
    if WITH_FIREBASE and request.module.__name__.rsplit(".", 1)[-1] in ("test_auth", "test_access", "test_resend", "test_brevo"):
        pytest.skip("about emailed codes")


@pytest.fixture(scope="session")
def signup(client):
    def make(email, name):
        if WITH_FIREBASE:
            from backend.tests.fake_firebase import sign_up
            return sign_up(client, email, name)
        assert client.post("/api/auth/send-signup-otp", json={"email": email, "full_name": name}).status_code == 200
        r = client.post("/api/auth/verify-signup-otp", json={"email": email, "otp": code_for(email), "full_name": name, "password": PASSWORD})
        assert r.status_code == 201, r.text
        return Api(client, r.json()["access_token"], r.json()["user"])
    return make


@pytest.fixture(scope="session")
def team(client, signup):
    """A project whose members hold every role used in the tests, plus an outsider."""
    owner = signup("owner@example.com", "Olga Owner")
    project = owner.post("/projects", 201, json=project_payload())
    people = {"owner": owner, "outsider": signup("outsider@example.com", "Otto Outsider")}
    for role in ("site_engineer", "safety_officer", "contractor", "viewer"):
        email = f"{role}@example.com"
        owner.post(f"/projects/{project['id']}/invites", 201, json={"email": email, "role": role})
        person = signup(email, role.replace("_", " ").title())
        person.post(f"/invites/{person.get('/invites')[0]['id']}/accept")
        people[role] = person
    return {"id": project["id"], **people}
