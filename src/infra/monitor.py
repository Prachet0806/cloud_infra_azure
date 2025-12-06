from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any

from azure.mgmt.monitor import MonitorManagementClient

from src.utils.config_loader import load_config, get_subscription_id, get_credential
from src.utils.logger import get_logger
from src.utils.exception import MonitorError


logger = get_logger(__name__)


def get_monitor_client(config: Dict[str, Any] | None = None) -> MonitorManagementClient:
    config = config or load_config()
    subscription_id = get_subscription_id(config)
    credential = get_credential()
    return MonitorManagementClient(credential, subscription_id)


def collect_vm_metrics(
    vm_id: str,
    config: Dict[str, Any] | None = None,
) -> Path:
    """
    Collect metrics for a VM and write to a local log file.
    Returns the path to the log file.
    """
    config = config or load_config()
    monitoring_cfg = config.get("monitoring", {})
    metrics = monitoring_cfg.get(
        "metrics", ["Percentage CPU", "Network In Total", "Network Out Total"]
    )
    interval_minutes = int(monitoring_cfg.get("interval_minutes", 5))
    duration_hours = int(monitoring_cfg.get("duration_hours", 1))
    output_file = monitoring_cfg.get("output_file", "logs/metrics.log")

    client = get_monitor_client(config)

    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=duration_hours)
    interval = timedelta(minutes=interval_minutes)

    log_path = Path(output_file)
    log_path.parent.mkdir(exist_ok=True)

    try:
        with log_path.open("a", encoding="utf-8") as f:
            for metric_name in metrics:
                logger.info("Fetching metric '%s' for VM %s", metric_name, vm_id)

                response = client.metrics.list(
                    resource_uri=vm_id,
                    timespan=f"{start_time.isoformat()}/{end_time.isoformat()}",
                    interval=interval,
                    metricnames=metric_name,
                    aggregation="Average",
                )

                # response may be a wrapper with .value or an iterable itself;
                # use getattr to be safe and keep Pylance happy.
                metrics_list = getattr(response, "value", response) or []

                for item in metrics_list:
                    timeseries_list = getattr(item, "timeseries", None) or []
                    for ts in timeseries_list:
                        data_points = getattr(ts, "data", None) or []
                        for data in data_points:
                            if getattr(data, "average", None) is None:
                                continue
                            line = (
                                f"{datetime.utcnow().isoformat()} "
                                f"metric={metric_name} "
                                f"time={data.time_stamp.isoformat()} "
                                f"average={data.average}\n"
                            )
                            f.write(line)

        logger.info("Metrics written to %s", log_path)
        return log_path
    except Exception as exc:
        logger.exception("Failed to collect metrics: %s", exc)
        raise MonitorError(str(exc)) from exc
