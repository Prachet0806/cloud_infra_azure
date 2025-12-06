from typing import Dict, Any

from src.utils.config_loader import load_config
from src.utils.logger import get_logger
from src.utils.exception import ResourceGroupError
from src.infra.resource_group import delete_resource_group


logger = get_logger(__name__)


def teardown_infrastructure(config: Dict[str, Any] | None = None) -> None:
    """
    Delete the resource group and all resources inside it.
    """
    config = config or load_config()
    rg_name = config.get("resource_group", {}).get("name")
    if not rg_name:
        raise ResourceGroupError("resource_group.name missing in config")

    logger.info("Tearing down infrastructure for resource group %s", rg_name)
    delete_resource_group(config)
    logger.info("Teardown complete.")
