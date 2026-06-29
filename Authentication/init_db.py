"""Standalone schema bootstrap script.

Run directly (``python -m Authentication.init_db``) to create all database
tables declared on the shared declarative `Base`. Intended for initial setup or
local development; production schema changes should go through migrations.
"""

from Authentication.database import Base, engine
from Authentication.models import User

print("Creating database tables...")
Base.metadata.create_all(bind=engine)
print("Done.")
