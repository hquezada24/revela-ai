# app/core/retention.py
"""
How long images stay in R2. The Privacy Policy quotes these numbers
(frontend/lib/legal.ts): change both together, then re-run
scripts/configure_r2_lifecycle.py so the bucket rules match.
"""

# Uploaded photos are deleted by the worker as soon as the job finishes.
# This lifecycle rule is the backstop for uploads that never became a job,
# failed validation, or whose deletion message was lost.
UPLOAD_RETENTION_DAYS = 1

# Generated results, so the user has time to download them
GENERATED_RETENTION_DAYS = 30

# R2 key prefixes (see R2StorageService)
UPLOAD_PREFIX = "uploads/"
GENERATED_PREFIX = "generated/"
