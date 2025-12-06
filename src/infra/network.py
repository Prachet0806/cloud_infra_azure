from typing import Dict, Any

from azure.mgmt.network import NetworkManagementClient

from src.utils.config_loader import load_config, get_subscription_id, get_credential
from src.utils.logger import get_logger
from src.utils.exception import NetworkError


logger = get_logger(__name__)


def get_network_client(config: Dict[str, Any] | None = None) -> NetworkManagementClient:
    config = config or load_config()
    subscription_id = get_subscription_id(config)
    credential = get_credential()
    return NetworkManagementClient(credential, subscription_id)


def create_vnet_and_subnet(config: Dict[str, Any] | None = None) -> Dict[str, str]:
    """
    Create a VNet and Subnet. Returns dict with 'vnet_name' and 'subnet_name'.
    """
    config = config or load_config()
    rg_name = config.get("resource_group", {}).get("name")
    location = config.get("location")

    vnet_cfg = config.get("vnet", {})
    subnet_cfg = config.get("subnet", {})

    vnet_name = vnet_cfg.get("name")
    vnet_cidr = vnet_cfg.get("address_space")
    subnet_name = subnet_cfg.get("name")
    subnet_cidr = subnet_cfg.get("address_prefix")

    if not all([rg_name, location, vnet_name, vnet_cidr, subnet_name, subnet_cidr]):
        raise NetworkError("Missing VNet or subnet fields in config")

    client = get_network_client(config)

    try:
        logger.info("Creating VNet %s", vnet_name)
        vnet_poller = client.virtual_networks.begin_create_or_update(
            rg_name,
            vnet_name,
            {
                "location": location,
                "address_space": {"address_prefixes": [vnet_cidr]},
            },
        )
        vnet = vnet_poller.result()
        logger.info("VNet created: %s", vnet.name)

        logger.info("Creating subnet %s", subnet_name)
        subnet_poller = client.subnets.begin_create_or_update(
            rg_name,
            vnet_name,
            subnet_name,
            {"address_prefix": subnet_cidr},
        )
        subnet = subnet_poller.result()
        logger.info("Subnet created: %s", subnet.name)

        return {"vnet_name": vnet_name, "subnet_name": subnet_name, "subnet_id": subnet.id}
    except Exception as exc:
        logger.exception("Failed to create VNet/subnet: %s", exc)
        raise NetworkError(str(exc)) from exc
