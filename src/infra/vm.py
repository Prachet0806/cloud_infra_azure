from typing import Dict, Any

from azure.mgmt.compute import ComputeManagementClient
from azure.mgmt.network import NetworkManagementClient

from src.utils.config_loader import load_config, get_subscription_id, get_credential
from src.utils.logger import get_logger
from src.utils.exception import VMError, NetworkError


logger = get_logger(__name__)


def get_compute_client(config: Dict[str, Any] | None = None) -> ComputeManagementClient:
    config = config or load_config()
    subscription_id = get_subscription_id(config)
    credential = get_credential()
    return ComputeManagementClient(credential, subscription_id)


def get_network_client(config: Dict[str, Any] | None = None) -> NetworkManagementClient:
    config = config or load_config()
    subscription_id = get_subscription_id(config)
    credential = get_credential()
    return NetworkManagementClient(credential, subscription_id)


def create_nic(
    subnet_id: str, nsg_id: str, config: Dict[str, Any] | None = None
) -> str:
    config = config or load_config()
    rg_name = config.get("resource_group", {}).get("name")
    location = config.get("location")
    nic_name = f"{config.get('vm', {}).get('name', 'CloudVM')}-nic"

    client = get_network_client(config)

    try:
        logger.info("Creating NIC %s", nic_name)
        nic_poller = client.network_interfaces.begin_create_or_update(
            rg_name,
            nic_name,
            {
                "location": location,
                "ip_configurations": [
                    {
                        "name": "ipconfig1",
                        "subnet": {"id": subnet_id},
                        "private_ip_allocation_method": "Dynamic",
                        "public_ip_address": None,
                    }
                ],
                "network_security_group": {"id": nsg_id},
            },
        )
        nic = nic_poller.result()
        logger.info("NIC created: %s", nic.name)
        return nic.id
    except Exception as exc:
        logger.exception("Failed to create NIC: %s", exc)
        raise NetworkError(str(exc)) from exc


def create_vm(
    nic_id: str,
    config: Dict[str, Any] | None = None,
) -> str:
    config = config or load_config()
    rg_name = config.get("resource_group", {}).get("name")
    location = config.get("location")
    vm_cfg = config.get("vm", {})

    vm_name = vm_cfg.get("name")
    vm_size = vm_cfg.get("size", "Standard_B1s")
    admin_username = vm_cfg.get("admin_username")
    admin_password = vm_cfg.get("admin_password")
    image = vm_cfg.get("image", {})

    if not all([rg_name, vm_name, admin_username, admin_password]):
        raise VMError("Missing VM config fields in settings.yaml")

    image_reference = {
        "publisher": image.get("publisher", "Canonical"),
        "offer": image.get("offer", "0001-com-ubuntu-server-focal"),
        "sku": image.get("sku", "20_04-lts-gen2"),
        "version": image.get("version", "latest"),
    }

    client = get_compute_client(config)

    vm_params = {
        "location": location,
        "hardware_profile": {"vm_size": vm_size},
        "storage_profile": {
            "image_reference": image_reference,
        },
        "os_profile": {
            "computer_name": vm_name,
            "admin_username": admin_username,
            "admin_password": admin_password,
        },
        "network_profile": {
            "network_interfaces": [{"id": nic_id, "primary": True}],
        },
    }

    try:
        logger.info("Creating VM %s", vm_name)
        poller = client.virtual_machines.begin_create_or_update(
            rg_name, vm_name, vm_params
        )
        vm = poller.result()
        logger.info("VM created: %s", vm.name)
        return vm.id
    except Exception as exc:
        logger.exception("Failed to create VM: %s", exc)
        raise VMError(str(exc)) from exc
