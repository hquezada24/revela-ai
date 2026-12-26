import os

# Set before app modules load .env (load_dotenv does not override), so test
# runs never report to the real Sentry project.
os.environ["SENTRY_DSN"] = ""
