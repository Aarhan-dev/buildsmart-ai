"""
Google's own Firebase test tool (the Authentication emulator), not an imitation written here:

    npx firebase-tools emulators:start --only auth --project demo-safesite

It runs on this computer, sends no email and hands out the links instead. It does not prove that an
email arrives, and its tokens are not signed, so signatures are tested separately.
"""
import json
import os
import urllib.parse
import urllib.request

HOST = os.getenv("TEST_FIREBASE_EMULATOR", "127.0.0.1:9099")
PROJECT = "demo-safesite"


def running() -> bool:
    try:
        return "authEmulator" in json.load(urllib.request.urlopen(f"http://{HOST}/", timeout=2))
    except (OSError, ValueError):
        return False


def service_account() -> str:
    """A key made for this run only. It opens nothing."""
    from cryptography.hazmat.primitives import serialization as s
    from cryptography.hazmat.primitives.asymmetric import rsa
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048).private_bytes(s.Encoding.PEM, s.PrivateFormat.PKCS8, s.NoEncryption())
    return json.dumps({"type": "service_account", "project_id": PROJECT, "private_key": key.decode(),
                       "client_email": f"test@{PROJECT}.iam.gserviceaccount.com", "token_uri": "https://oauth2.googleapis.com/token"})


def use_test_tool() -> None:
    assert running(), f"The Firebase test tool is not running at {HOST}, see fake_firebase.py"
    wipe()
    os.environ.update(AUTH_PROVIDER="firebase", FIREBASE_AUTH_EMULATOR_HOST=HOST, FIREBASE_WEB_API_KEY="test-key",
                      FIREBASE_SERVICE_ACCOUNT_JSON=service_account())


def call(path: str, body: dict | None = None, method: str | None = None, admin: bool = True) -> dict:
    request = urllib.request.Request(f"http://{HOST}{path}", None if body is None else json.dumps(body).encode(),
                                     {"Content-Type": "application/json", **({"Authorization": "Bearer owner"} if admin else {})}, method=method)
    return json.load(urllib.request.urlopen(request, timeout=5))


def wipe() -> None:
    call(f"/emulator/v1/projects/{PROJECT}/accounts", method="DELETE")


def links(email: str, kind: str) -> list[str]:
    """Codes from the links "sent" to this address, oldest first. kind: VERIFY_EMAIL or PASSWORD_RESET."""
    return [c["oobCode"] for c in call(f"/emulator/v1/projects/{PROJECT}/oobCodes")["oobCodes"] if c["email"] == email and c["requestType"] == kind]


def on_firebases_page(email: str, kind: str, new_password: str | None = None) -> str:
    """Does what Firebase's page does with the newest link, and returns the secret its Continue button would carry."""
    sent = [c for c in call(f"/emulator/v1/projects/{PROJECT}/oobCodes")["oobCodes"] if c["email"] == email and c["requestType"] == kind][-1]
    if kind == "VERIFY_EMAIL":
        call("/identitytoolkit.googleapis.com/v1/accounts:update?key=x", {"oobCode": sent["oobCode"]}, admin=False)
    elif new_password:
        call("/identitytoolkit.googleapis.com/v1/accounts:resetPassword?key=x", {"oobCode": sent["oobCode"], "newPassword": new_password}, admin=False)
    back = urllib.parse.parse_qs(urllib.parse.urlsplit(sent["oobLink"]).query)["continueUrl"][0]
    return urllib.parse.parse_qs(urllib.parse.urlsplit(back).query)["mail"][0]


def secrets_sent(email: str) -> list[str]:
    found = [c["oobLink"] for c in call(f"/emulator/v1/projects/{PROJECT}/oobCodes")["oobCodes"] if c["email"] == email]
    return [urllib.parse.parse_qs(urllib.parse.urlsplit(urllib.parse.parse_qs(urllib.parse.urlsplit(u).query)["continueUrl"][0]).query)["mail"][0] for u in found]


def sign_up(client, email, name):
    from backend.tests.helpers import PASSWORD, Api
    r = client.post("/api/auth/signup-link", json={"email": email, "full_name": name, "password": PASSWORD})
    assert r.status_code == 200, r.text
    r = client.post("/api/auth/confirm-link", json={"code": links(email, "VERIFY_EMAIL")[-1], "password": PASSWORD})
    assert r.status_code == 201, r.text
    return Api(client, r.json()["access_token"], r.json()["user"])
