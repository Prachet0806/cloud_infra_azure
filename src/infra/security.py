from typing import Dict, Any, List

from azure.mgmt.network import NetworkManagementClient

from src.utils.config_loader import load_config, get_subscription_id, get_credential
from src.utils.logger import get_logger
from src.utils.exception import SecurityError


logger = get_logger(__name__)


def get_network_client(config: Dict[str, Any] | None = None) -> NetworkManagementClient:
    config = config or load_config()
    subscription_id = get_subscription_id(config)
    credential = get_credential()
    return NetworkManagementClient(credential, subscription_id)


def create_nsg(config: Dict[str, Any] | None = None) -> str:
    """
    Create an NSG and rules as defined in config.
    Returns NSG ID.
    """
    config = config or load_config()
    rg_name = config.get("resource_group", {}).get("name")
    location = config.get("location")
    nsg_cfg = config.get("nsg", {})

    nsg_name = nsg_cfg.get("name")
    rules: List[Dict[str, Any]] = nsg_cfg.get("rules", [])

    if not all([rg_name, location, nsg_name]):
        raise SecurityError("NSG name, resource group, or location missing in config")

    client = get_network_client(config)

    security_rules = []
    for rule in rules:
        security_rules.append(
            {
                "name": rule["name"],
                "protocol": rule.get("protocol", "*"),
                "source_port_range": "*",
                "destination_port_range": str(rule["port"]),
                "source_address_prefix": "*",
                "destination_address_prefix": "*",
                "access": rule.get("access", "Allow"),
                "priority": rule["priority"],
                "direction": rule.get("direction", "Inbound"),
            }
        )

    try:
        logger.info("Creating NSG %s", nsg_name)
        nsg_poller = client.network_security_groups.begin_create_or_update(
            rg_name,
            nsg_name,
            {
                "location": location,
                "security_rules": security_rules,
            },
        )
        nsg = nsg_poller.result()
        logger.info("NSG created: %s", nsg.name)
        return nsg.id
    except Exception as exc:
        logger.exception("Failed to create NSG: %s", exc)
        raise SecurityError(str(exc)) from exc
