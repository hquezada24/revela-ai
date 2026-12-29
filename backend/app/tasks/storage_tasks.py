import dramatiq
import sentry_sdk

import app.tasks.broker  # noqa: F401
from app.services.r2_storage_service import DELETE_BATCH_SIZE, get_r2_storage


class R2DeleteError(Exception):
    pass


@dramatiq.actor(
    max_retries=8,
    min_backoff=10_000,  # ms
    max_backoff=30 * 60_000,
    on_retry_exhausted="report_r2_delete_failure",
)
def delete_r2_objects_task(object_keys: list[str]):
    failed = get_r2_storage().delete_objects(object_keys)
    if failed:
        # Dramatiq retries with the same keys; deleting a missing key is a no-op
        raise R2DeleteError(f"R2 failed to delete {len(failed)} of {len(object_keys)} objects")
    print(f"[Worker] 🗑️ Borrados {len(object_keys)} objeto(s) de R2")


@dramatiq.actor(max_retries=0)
def report_r2_delete_failure(message_data: dict, retry_info: dict):
    object_keys = message_data["args"][0]
    print(f"[Worker] 💥 No se pudieron borrar {len(object_keys)} objeto(s) de R2 tras {retry_info['retries']} reintentos")
    with sentry_sdk.new_scope() as scope:
        scope.set_context("r2_delete", {"object_keys": object_keys, **retry_info})
        sentry_sdk.capture_message("R2 object deletion exhausted its retries", level="error")


def discard_input_images(object_keys: list[str]) -> None:
    """
    Delete a job's uploaded photos once they are no longer needed.
    Never raises: a lost message is covered by the R2 lifecycle rule on
    uploads/ (app/core/retention.py), so it must not fail the job.
    """
    if not object_keys:
        return
    try:
        enqueue_r2_deletion(object_keys)
    except Exception as exc:
        print(f"[Worker] ⚠️ No se pudo encolar el borrado de {len(object_keys)} foto(s) subida(s)")
        sentry_sdk.capture_exception(exc)


def enqueue_r2_deletion(object_keys: list[str]) -> None:
    """One message per DeleteObjects batch, so a retry redoes a single request."""
    for start in range(0, len(object_keys), DELETE_BATCH_SIZE):
        delete_r2_objects_task.send(object_keys[start:start + DELETE_BATCH_SIZE])
