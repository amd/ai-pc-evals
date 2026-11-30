"""The errors of the store. A missing key is a plain KeyError."""


class KVError(Exception):
    """Base of the store's own errors."""


class UnknownBackendError(KVError):
    """No backend is registered under the name asked for."""


class TransferError(KVError):
    """An export file that cannot be read or is not an export."""
