"""The normalisation stage as the rest of the model calls it."""
from .rmsnorm import rmsnorm_rows
from .source import ListSource


def normalize(rows, gain):
    """Normalise a whole tensor held in memory: a new list of output rows."""
    return list(rmsnorm_rows(ListSource(rows, width=len(gain)), gain))
