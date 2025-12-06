from typing import Dict, Any

from azure.mgmt.resource import ResourceManagementClient
from azure.mgmt.resource.resources.models import ResourceGroup  # ✅ add this

from src.utils.config_loader import load_config, get_subscription_id, get_credential
from src.utils.logger import get_logger
from src.utils.exception import ResourceGroupError


logger = get_logger(__name__)


def get_resource_client(config: Dict[str, Any] | None = None) -> ResourceManagementClient:
    config = config or load_config()
    subscription_id = get_subscription_id(config)
    credential = get_credential()
    return ResourceManagementClient(credential, subscription_id)


def create_resource_group(config: Dict[str, Any] | None = None) -> str:
    config = config or load_config()
    rg_cfg = config.get("resource_group", {})
    rg_name = rg_cfg.get("name")
    location = config.get("location")

    if not rg_name or not location:
        raise ResourceGroupError("resource_group.name or location missing in config")

    client = get_resource_client(config)
    logger.info("Creating resource group %s in %s", rg_name, location)

    # ✅ use ResourceGroup model instead of raw dict
    rg_params = ResourceGroup(location=location)

    try:
        rg = client.resource_groups.create_or_update(
            rg_name,
            rg_params,
        )
        created_name = rg.name or rg_name
        logger.info("Resource group created: %s", created_name)
        return created_name
    except Exception as exc:
        logger.exception("Failed to create resource group: %s", exc)
        raise ResourceGroupError(str(exc)) from exc


def delete_resource_group(config: Dict[str, Any] | None = None) -> None:
    config = config or load_config()
    rg_cfg = config.get("resource_group", {})
    rg_name = rg_cfg.get("name")

    if not rg_name:
        raise ResourceGroupError("resource_group.name missing in config")

    client = get_resource_client(config)
    logger.info("Deleting resource group %s", rg_name)

    try:
        poller = client.resource_groups.begin_delete(rg_name)
        poller.wait()
        logger.info("Resource group deleted: %s", rg_name)
    except Exception as exc:
        logger.exception("Failed to delete resource group: %s", exc)
        raise ResourceGroupError(str(exc)) from exc
