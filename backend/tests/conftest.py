from backend.tests.helpers import PASSWORD, Api, app, code_for, project_payload  # first: sets the environment

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def signup(client):
    def make(email, name):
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
