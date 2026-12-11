# Whatever imports a test module gets the temporary test environment first, never backend/.env and the real database.
from backend.tests import helpers  # noqa: F401
