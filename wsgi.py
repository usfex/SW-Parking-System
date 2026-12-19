"""Entry point for web hosts such as PythonAnywhere, which serve the site over HTTPS."""

import os
import time

from campus_parking.settings import data_folder, default_database
from campus_parking.web.server import create_website, load_secret_key

# Hosts usually run on UTC. Permits start and end at midnight in Cairo.
os.environ["TZ"] = "Africa/Cairo"
if hasattr(time, "tzset"):
    time.tzset()

application = create_website(
    default_database(), load_secret_key(data_folder() / "website.key"), https_only=True
)
