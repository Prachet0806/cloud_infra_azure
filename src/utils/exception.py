"""
Centralized custom exception definitions for the
Cloud Infrastructure Automation project.
These help with clean error handling and clearer debugging.
"""


class CloudInfraError(Exception):
    """
    Base exception for all cloud infrastructure related errors.
    All project-specific exceptions inherit from this.
    """

    def __init__(self, message: str):
        super().__init__(message)


class ResourceGroupError(CloudInfraError):
    """
    Errors related to Azure Resource Group operations.
    """
    pass


class NetworkError(CloudInfraError):
    """
    Errors related to VNet, Subnet, and NIC configuration.
    """
    pass


class SecurityError(CloudInfraError):
    """
    Errors related to Network Security Group operations.
    """
    pass


class VMError(CloudInfraError):
    """
    Errors related to Virtual Machine operations.
    """
    pass


class MonitorError(CloudInfraError):
    """
    Errors related to Azure Monitor and metrics collection.
    """
    pass


class StorageError(CloudInfraError):
    """
    Errors related to Azure Blob Storage operations.
    """
    pass


class ConfigError(CloudInfraError):
    """
    Errors related to configuration loading or validation.
    """
    pass
