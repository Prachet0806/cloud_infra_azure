from pathlib import Path
from typing import Dict, Any

from azure.storage.blob import BlobServiceClient

from src.utils.config_loader import load_config
from src.utils.logger import get_logger
from src.utils.exception import StorageError


logger = get_logger(__name__)


def _get_blob_service_client(config: Dict[str, Any] | None = None) -> BlobServiceClient:
    config = config or load_config()
    storage_cfg = config.get("storage", {})
    conn_str = storage_cfg.get("connection_string")
    if not conn_str:
        raise StorageError("storage.connection_string missing in config/settings.yaml")
    return BlobServiceClient.from_connection_string(conn_str)


def upload_log_file(
    file_path: str | Path,
    config: Dict[str, Any] | None = None,
) -> None:
    """
    Upload a metrics/log file to Azure Blob Storage.
    """
    config = config or load_config()
    storage_cfg = config.get("storage", {})
    container_name = storage_cfg.get("container_name", "infra-logs")
    blob_name = storage_cfg.get("blob_name", "metrics.log")

    file_path = Path(file_path)
    if not file_path.exists():
        raise StorageError(f"File to upload not found: {file_path}")

    try:
        service_client = _get_blob_service_client(config)
        container_client = service_client.get_container_client(container_name)

        if not container_client.exists():
            logger.info("Creating blob container '%s'", container_name)
            container_client.create_container()

        blob_client = container_client.get_blob_client(blob_name)
        logger.info("Uploading %s to container '%s' as blob '%s'", file_path, container_name, blob_name)

        with file_path.open("rb") as data:
            blob_client.upload_blob(data, overwrite=True)

        logger.info("Upload complete.")
    except Exception as exc:
        logger.exception("Failed to upload file to blob: %s", exc)
        raise StorageError(str(exc)) from exc
