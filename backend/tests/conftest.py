import os

# Settings requires a password at import time. Tests mock the database,
# so any value works when none is set.
os.environ.setdefault("POSTGRES_PASSWORD", "test")
