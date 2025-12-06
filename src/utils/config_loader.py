import os
from pathlib import Path
from typing import Any, Dict, List

import yaml
from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential, AzureCliCredential

from src.utils.exception import ConfigError

# Load environment variables from .env if present (once at import).
load_dotenv()

_CONFIG_CACHE: Dict[str, Any] | None = None


def _apply_env_overrides(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Overlay configuration values with environment variables (from .env or process).
    Only overrides when the env var is set.
    """
    config = dict(config)  # shallow copy

    def ensure_nested(key: str) -> Dict[str, Any]:
        config.setdefault(key, {})
        return config[key]

    # Top-level
    config["subscription_id"] = os.getenv("AZURE_SUBSCRIPTION_ID", config.get("subscription_id"))
    config["location"] = os.getenv("AZURE_LOCATION", config.get("location"))

    # Resource Group
    rg = ensure_nested("resource_group")
    rg["name"] = os.getenv("AZURE_RESOURCE_GROUP", rg.get("name"))

    # Networking
    vnet = ensure_nested("vnet")
    vnet["name"] = os.getenv("AZURE_VNET_NAME", vnet.get("name"))
    vnet["address_space"] = os.getenv("AZURE_VNET_CIDR", vnet.get("address_space"))

    subnet = ensure_nested("subnet")
    subnet["name"] = os.getenv("AZURE_SUBNET_NAME", subnet.get("name"))
    subnet["address_prefix"] = os.getenv("AZURE_SUBNET_CIDR", subnet.get("address_prefix"))

    nsg = ensure_nested("nsg")
    nsg["name"] = os.getenv("AZURE_NSG_NAME", nsg.get("name"))
    # NSG rules are kept in YAML for clarity; env override is not applied here.

    # VM
    vm = ensure_nested("vm")
    vm["name"] = os.getenv("AZURE_VM_NAME", vm.get("name"))
    vm["size"] = os.getenv("AZURE_VM_SIZE", vm.get("size"))
    vm["admin_username"] = os.getenv("AZURE_VM_ADMIN_USERNAME", vm.get("admin_username"))
    vm["admin_password"] = os.getenv("AZURE_VM_ADMIN_PASSWORD", vm.get("admin_password"))

    image = vm.setdefault("image", {})
    image["publisher"] = os.getenv("AZURE_VM_IMAGE_PUBLISHER", image.get("publisher"))
    image["offer"] = os.getenv("AZURE_VM_IMAGE_OFFER", image.get("offer"))
    image["sku"] = os.getenv("AZURE_VM_IMAGE_SKU", image.get("sku"))
    image["version"] = os.getenv("AZURE_VM_IMAGE_VERSION", image.get("version"))

    # Monitoring
    monitoring = ensure_nested("monitoring")
    metrics_env = os.getenv("AZURE_MONITOR_METRICS")
    if metrics_env:
        monitoring["metrics"] = [m.strip() for m in metrics_env.split(",") if m.strip()]
    interval_env = os.getenv("AZURE_MONITOR_INTERVAL_MINUTES")
    interval_val = _to_int(interval_env, "AZURE_MONITOR_INTERVAL_MINUTES")
    if interval_val is not None:
        monitoring["interval_minutes"] = interval_val

    duration_env = os.getenv("AZURE_MONITOR_DURATION_HOURS")
    duration_val = _to_int(duration_env, "AZURE_MONITOR_DURATION_HOURS")
    if duration_val is not None:
        monitoring["duration_hours"] = duration_val
    monitoring["output_file"] = os.getenv("AZURE_MONITOR_OUTPUT_FILE", monitoring.get("output_file"))

    # Storage
    storage = ensure_nested("storage")
    storage["connection_string"] = os.getenv(
        "AZURE_STORAGE_CONNECTION_STRING", storage.get("connection_string")
    )
    storage["container_name"] = os.getenv("AZURE_STORAGE_CONTAINER", storage.get("container_name"))
    storage["blob_name"] = os.getenv("AZURE_STORAGE_BLOB", storage.get("blob_name"))

    return config


def load_config(path: str | Path = "config/settings.yaml") -> Dict[str, Any]:
    """Load YAML config, overlay with .env/env vars, and cache."""
    global _CONFIG_CACHE
    if _CONFIG_CACHE is not None:
        return _CONFIG_CACHE

    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with path.open("r", encoding="utf-8") as f:
        yaml_config = yaml.safe_load(f) or {}

    merged = _apply_env_overrides(yaml_config)
    _CONFIG_CACHE = _validate_config(merged)
    return _CONFIG_CACHE


def get_subscription_id(config: Dict[str, Any] | None = None) -> str:
    """Get Azure subscription ID from config or env."""
    config = config or load_config()
    sub_id = config.get("subscription_id") or os.getenv("AZURE_SUBSCRIPTION_ID")
    if not sub_id:
        raise ValueError(
            "Azure subscription ID not found. "
            "Set 'subscription_id' in config/settings.yaml or AZURE_SUBSCRIPTION_ID env var."
        )
    return sub_id


def _to_int(value: str | None, name: str) -> int | None:
    """Convert env string to int, raising ConfigError on invalid input."""
    if value in (None, ""):
        return None
    try:
        return int(value)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer") from exc


def _require(value: Any, name: str) -> Any:
    if value in (None, "", []):
        raise ConfigError(f"Missing required config: {name}")
    return value


def _validate_positive_int(value: Any, name: str) -> int:
    try:
        ivalue = int(value)
    except Exception as exc:  # pragma: no cover - defensive
        raise ConfigError(f"{name} must be an integer") from exc
    if ivalue <= 0:
        raise ConfigError(f"{name} must be > 0")
    return ivalue


def _validate_config(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Basic validation of required fields and common pitfalls.
    Raises ConfigError with a helpful message when invalid.
    """
    _require(config.get("subscription_id"), "subscription_id")
    _require(config.get("location"), "location")

    rg = _require(config.get("resource_group"), "resource_group")
    _require(rg.get("name"), "resource_group.name")

    vnet = _require(config.get("vnet"), "vnet")
    _require(vnet.get("name"), "vnet.name")
    _require(vnet.get("address_space"), "vnet.address_space")

    subnet = _require(config.get("subnet"), "subnet")
    _require(subnet.get("name"), "subnet.name")
    _require(subnet.get("address_prefix"), "subnet.address_prefix")

    nsg = _require(config.get("nsg"), "nsg")
    _require(nsg.get("name"), "nsg.name")

    vm = _require(config.get("vm"), "vm")
    _require(vm.get("name"), "vm.name")
    _require(vm.get("admin_username"), "vm.admin_username")
    _require(vm.get("admin_password"), "vm.admin_password")

    storage = _require(config.get("storage"), "storage")
    _require(storage.get("connection_string"), "storage.connection_string")

    # NSG rules sanity check (optional but safer)
    rules = nsg.get("rules", [])
    if rules is not None:
        if not isinstance(rules, list):
            raise ConfigError("nsg.rules must be a list")
        for idx, rule in enumerate(rules):
            if not isinstance(rule, dict):
                raise ConfigError(f"nsg.rules[{idx}] must be a dict")
            _require(rule.get("name"), f"nsg.rules[{idx}].name")
            _validate_positive_int(rule.get("priority"), f"nsg.rules[{idx}].priority")
            _validate_positive_int(rule.get("port"), f"nsg.rules[{idx}].port")

    # Monitoring numeric fields
    monitoring = config.setdefault("monitoring", {})
    monitoring["interval_minutes"] = _validate_positive_int(
        monitoring.get("interval_minutes", 5), "monitoring.interval_minutes"
    )
    monitoring["duration_hours"] = _validate_positive_int(
        monitoring.get("duration_hours", 1), "monitoring.duration_hours"
    )

    return config


def get_credential():
    """
    Return an Azure credential.

    Tries DefaultAzureCredential first (for SP/managed identity),
    falls back to AzureCliCredential if needed.
    """
    try:
        cred = DefaultAzureCredential(exclude_interactive_browser_credential=False)
        # Lazy – we don't call get_token here, SDK clients will.
        return cred
    except Exception:
        return AzureCliCredential()
