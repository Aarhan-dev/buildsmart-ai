# Local setup

You need Python 3.12 and Node 20 or newer. No accounts or keys are required: the local setup uses its own SQLite database in
`.local/`, and prints verification codes in the terminal instead of sending email (real email: [EMAIL_SETUP.md](EMAIL_SETUP.md)).

Install once, from the repository root:

```bash
python3.12 -m venv venv && venv/bin/pip install -r requirements-dev.txt
```
```bash
npm --prefix frontend install
```

Start the API (port 8000) and the web app (port 3000) in two terminals:

```bash
sh scripts/dev-backend.sh
```
```bash
npm --prefix frontend run dev
```

Open http://localhost:3000, create an account, and copy the 6-digit code from the API terminal.

## Example data

```bash
venv/bin/python scripts/sample_data.py
```

Stop the API first. This fills the local database with an invented construction company: three projects and one account per role. The addresses and
the shared password are in the script. It refuses to touch any database other than `.local/dev.db`. To run it again, delete that file.

## Checks

```bash
venv/bin/python -m pytest
```
```bash
npm --prefix frontend run build
```
```bash
npm --prefix frontend run lint
```

To run the same backend tests on PostgreSQL, set `TEST_DATABASE_URL` to an **empty** database.

## Try a network camera without a camera

`scripts/test_camera.py` serves a picture as an MJPEG stream on 127.0.0.1:8899 (user `site`, password `camera`).
Add it under Cameras as an HTTP camera. It tests the connection, not a real device.

## Notes

- `scripts/dev-backend.sh` ignores `backend/.env` for the values it sets, so local work cannot touch production data.
- To start over, stop the API and delete `.local/`.
- Training needs `requirements-ml.txt` (PyTorch, about 2 GB).
