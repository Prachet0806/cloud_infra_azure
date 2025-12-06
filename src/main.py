import argparse
from typing import Dict, Any

from src.utils.config_loader import load_config
from src.utils.logger import get_logger
from src.utils.exception import CloudInfraError

from src.infra.resource_group import create_resource_group
from src.infra.network import create_vnet_and_subnet
from src.infra.security import create_nsg
from src.infra.vm import create_nic, create_vm
from src.infra.monitor import collect_vm_metrics
from src.infra.storage import upload_log_file
from src.infra.teardown import teardown_infrastructure


logger = get_logger(__name__)


def deploy(config: Dict[str, Any]) -> str:
    """
    Full deployment: RG -> VNet+Subnet -> NSG -> NIC -> VM.

    Returns: VM resource ID.
    """
    logger.info("Starting deployment...")
    create_resource_group(config)
    net = create_vnet_and_subnet(config)
    nsg_id = create_nsg(config)
    nic_id = create_nic(net["subnet_id"], nsg_id, config)
    vm_id = create_vm(nic_id, config)
    logger.info("Deployment completed. VM ID: %s", vm_id)
    return vm_id


def monitor(config: Dict[str, Any], vm_id: str | None = None) -> str:
    """
    Collect metrics for a VM and return the local log file path.
    """
    if not vm_id:
        # In a more advanced version, you might look it up from config or state.
        raise ValueError("vm_id must be provided for monitoring")

    log_path = collect_vm_metrics(vm_id, config)
    return str(log_path)


def upload(config: Dict[str, Any], log_path: str) -> None:
    """
    Upload local metrics/log file to Azure Blob Storage.
    """
    upload_log_file(log_path, config)


def destroy(config: Dict[str, Any]) -> None:
    """
    Destroy all resources managed by this project (by deleting RG).
    """
    teardown_infrastructure(config)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Cloud Infrastructure Deployment & Monitoring System (Azure)"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    deploy_parser = subparsers.add_parser("deploy", help="Deploy infrastructure and VM")
    deploy_parser.add_argument(
        "--print-vm-id",
        action="store_true",
        help="Print the created VM ID to stdout",
    )

    monitor_parser = subparsers.add_parser("monitor", help="Collect VM metrics")
    monitor_parser.add_argument(
        "--vm-id", required=True, help="Azure resource ID of the VM"
    )

    upload_parser = subparsers.add_parser("upload", help="Upload metrics log to Blob")
    upload_parser.add_argument("--log-path", required=True, help="Path to metrics log file")

    destroy_parser = subparsers.add_parser("destroy", help="Tear down all resources")

    args = parser.parse_args()
    config = load_config()

    try:
        if args.command == "deploy":
            vm_id = deploy(config)
            if args.print_vm_id:
                print(vm_id)

        elif args.command == "monitor":
            log_path = monitor(config, vm_id=args.vm_id)
            print(log_path)

        elif args.command == "upload":
            upload(config, log_path=args.log_path)

        elif args.command == "destroy":
            destroy(config)

    except CloudInfraError as e:
        logger.error("CloudInfraError: %s", e)
    except Exception as e:
        logger.exception("Unhandled error: %s", e)


if __name__ == "__main__":
    main()
