from backend.tests.helpers import OUTBOX, PASSWORD, code_for


def test_wrong_expired_and_reused_codes(client):
    email = "otp@example.com"
    client.post("/api/auth/send-signup-otp", json={"email": email, "full_name": "Otp"})
    code = code_for(email)
    body = {"email": email, "full_name": "Otp", "password": PASSWORD}
    wrong = "000000" if code != "000000" else "111111"
    assert client.post("/api/auth/verify-signup-otp", json={**body, "otp": wrong}).status_code == 400
    assert client.post("/api/auth/verify-signup-otp", json={**body, "otp": code}).status_code == 201
    assert client.post("/api/auth/verify-signup-otp", json={**body, "otp": code}).status_code in (400, 409)


def test_password_reset_signs_out_old_sessions(client, signup):
    u = signup("reset@example.com", "Rita Reset")
    u.get("/auth/me")
    assert client.post("/api/auth/forgot-password", json={"email": "reset@example.com"}).status_code == 200
    body = {"email": "reset@example.com", "otp": code_for("reset@example.com"), "new_password": "Another-pass-7"}
    r = client.post("/api/auth/reset-password", json=body)
    assert r.status_code == 200
    u.get("/auth/me", 401)
    assert client.post("/api/auth/reset-password", json=body).status_code == 400  # single use
    assert client.post("/api/auth/login", json={"email": "reset@example.com", "password": PASSWORD}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "reset@example.com", "password": "Another-pass-7"}).status_code == 200


def test_reset_does_not_reveal_accounts_and_locks_after_guesses(client, signup):
    signup("guess@example.com", "Gus")
    before = len(OUTBOX)
    unknown = client.post("/api/auth/forgot-password", json={"email": "nobody@example.com"})
    assert len(OUTBOX) == before
    known = client.post("/api/auth/forgot-password", json={"email": "guess@example.com"})
    assert unknown.json() == known.json() and unknown.status_code == known.status_code == 200
    code = code_for("guess@example.com")
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        client.post("/api/auth/reset-password", json={"email": "guess@example.com", "otp": wrong, "new_password": "Whatever-123"})
    assert client.post("/api/auth/reset-password", json={"email": "guess@example.com", "otp": code, "new_password": "Whatever-123"}).status_code == 400


def test_login_is_rate_limited(client, signup):
    signup("limited@example.com", "Lim")
    codes = [client.post("/api/auth/login", json={"email": "limited@example.com", "password": "nope-nope"}).status_code for _ in range(12)]
    assert codes[0] == 401 and codes[-1] == 429


def test_change_password_and_profile(signup, client):
    u = signup("change@example.com", "Chan")
    u.post("/auth/change-password", 400, json={"current_password": "wrong", "new_password": "New-password-1"})
    new = u.post("/auth/change-password", json={"current_password": PASSWORD, "new_password": "New-password-1"})
    u.get("/auth/me", 401)
    h = {"Authorization": f"Bearer {new['access_token']}"}
    assert client.patch("/api/auth/me", headers=h, json={"full_name": "Chan Ge", "role": "admin"}).json()["full_name"] == "Chan Ge"
    assert client.get("/api/auth/me", headers=h).json()["role"] == "builder"


def test_every_route_needs_a_session(client):
    open_paths = {"/api/auth/send-signup-otp", "/api/auth/resend-signup-otp", "/api/auth/verify-signup-otp", "/api/auth/register", "/api/auth/login",
                  "/api/auth/forgot-password", "/api/auth/reset-password", "/api/media/{token}", "/", "/health", "/health/ready",
                  "/api/org-invites/{token}", "/api/auth/join", "/api/auth/email-status",  # opened before signing in, by whoever holds the single-use link
                  # links are their own proof; they answer 404 while AUTH_PROVIDER is local
                  "/api/auth/signup-link", "/api/auth/resend-link", "/api/auth/check-link", "/api/auth/confirm-link", "/api/auth/reset-link",
                  "/api/auth/check-back", "/api/auth/finish-link"}
    checked = 0
    for path, methods in client.get("/openapi.json").json()["paths"].items():
        if path in open_paths:
            continue
        for method in methods:
            url = path
            for name in ("project_id", "user_id", "invite_id", "camera_id", "violation_id", "inspection_id", "doc_id", "job_id"):
                url = url.replace("{%s}" % name, "1")
            assert client.request(method, url).status_code == 401, f"{method} {path} is open"
            checked += 1
    assert checked > 45


def test_signup_creates_the_organisation_in_one_step(client):
    email = "founder@example.com"
    client.post("/api/auth/send-signup-otp", json={"email": email, "full_name": "Fay Founder"})
    body = {"email": email, "otp": code_for(email), "full_name": "Fay Founder", "password": PASSWORD, "title": "Director", "focus": "finance",
            "organisation": {"name": "Founder Builders", "kind": "General contractor", "preferences": {"currency": "EUR", "modules": ["finance", "tasks"]}}}
    bad = client.post("/api/auth/verify-signup-otp", json=body | {"organisation": {"name": "F"}})
    assert bad.status_code == 422  # and the code still works
    r = client.post("/api/auth/verify-signup-otp", json=body)
    assert r.status_code == 201, r.text
    org = client.get("/api/orgs", headers={"Authorization": f"Bearer {r.json()['access_token']}"}).json()[0]
    assert (org["name"], org["role"], org["title"], org["preferences"]["currency"]) == ("Founder Builders", "owner", "Director", "EUR")


def test_invited_person_signs_up_with_the_link(client, signup):
    from backend.tests.test_roles import link_for
    owner = signup("inviter@example.com", "Ina Viter")
    org = owner.post("/orgs", 201, json={"name": "Invite Co"})["id"]
    owner.post(f"/orgs/{org}/invites", 201, json={"email": "new-hire@example.com", "role": "sales_manager"})
    token = link_for("new-hire@example.com")
    assert client.get(f"/api/org-invites/{token}").json()["has_account"] is False
    r = client.post("/api/auth/join", json={"token": token, "full_name": "Nia Hire", "password": PASSWORD})
    assert r.status_code == 201 and r.json()["user"]["email"] == "new-hire@example.com"
    assert client.get("/api/orgs", headers={"Authorization": f"Bearer {r.json()['access_token']}"}).json()[0]["role"] == "sales_manager"
    assert client.post("/api/auth/join", json={"token": token, "full_name": "Again", "password": PASSWORD}).status_code == 404
