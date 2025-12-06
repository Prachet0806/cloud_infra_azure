# Cloud Infrastructure Azure (Python)

Lightweight CLI to deploy a minimal Azure environment (RG → VNet/Subnet → NSG → NIC → VM), collect VM metrics, upload logs to Blob Storage, and tear it all down.

## Prerequisites
- Python 3.10+ and `pip`
- Azure CLI logged in (`az login`) or another credential supported by `DefaultAzureCredential`
- Azure subscription ID and a Storage account connection string

Install dependencies:
```bash
pip install -r requirements.txt
```

## Configure
You can use `.env` (recommended for secrets) and/or `config/settings.yaml`. Env vars override YAML.

`.env` keys supported:
- `AZURE_SUBSCRIPTION_ID`
- `AZURE_LOCATION`
- `AZURE_RESOURCE_GROUP`
- `AZURE_VNET_NAME`, `AZURE_VNET_CIDR`
- `AZURE_SUBNET_NAME`, `AZURE_SUBNET_CIDR`
- `AZURE_NSG_NAME`
- `AZURE_VM_NAME`, `AZURE_VM_SIZE`, `AZURE_VM_ADMIN_USERNAME`, `AZURE_VM_ADMIN_PASSWORD`
- `AZURE_VM_IMAGE_PUBLISHER`, `AZURE_VM_IMAGE_OFFER`, `AZURE_VM_IMAGE_SKU`, `AZURE_VM_IMAGE_VERSION`
- `AZURE_MONITOR_METRICS` (comma-separated), `AZURE_MONITOR_INTERVAL_MINUTES`, `AZURE_MONITOR_DURATION_HOURS`, `AZURE_MONITOR_OUTPUT_FILE`
- `AZURE_STORAGE_CONNECTION_STRING`, `AZURE_STORAGE_CONTAINER`, `AZURE_STORAGE_BLOB`

Update `config/settings.yaml` for defaults/structure; any env var above will override matching fields.

## Usage
Run from repo root:
```bash
# Deploy full stack; prints VM ID if requested
python -m src.main deploy --print-vm-id

# Collect metrics for an existing VM (resource ID)
python -m src.main monitor --vm-id "<vm-resource-id>"

# Upload a metrics log to Blob Storage
python -m src.main upload --log-path logs/metrics.log

# Tear down all resources (deletes the resource group)
python -m src.main destroy
```

Logs are written to `logs/cloud_infra.log`; metrics default to `logs/metrics.log`.

Notes
- VM NIC is private-only (no public IP). Reach it via VPN/ExpressRoute/Bastion or add your own public IP flow.
- Config now validates required fields and numeric ranges at startup; missing/invalid values raise clear errors.
