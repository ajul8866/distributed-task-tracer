"""A registry for trace exporters."""

from typing import List, Dict, Type

from .base import Exporter

# A registry to hold all available exporter classes.
# Key: exporter name (str), Value: exporter class (Type[Exporter]).
EXPORTER_REGISTRY: Dict[str, Type[Exporter]] = {}


def register_exporter(exporter_class: Type[Exporter]) -> None:
    """Registers an exporter class in the global registry.

    Args:
        exporter_class: The class to register. It must be a subclass of
            ``dttracer.exporters.base.Exporter``.
    """
    if not issubclass(exporter_class, Exporter):
        raise TypeError("Registered exporter must be a subclass of Exporter.")
    exporter_name = exporter_class.get_name()
    EXPORTER_REGISTRY[exporter_name] = exporter_class


def get_exporter(exporter_name: str) -> Type[Exporter]:
    """Retrieves an exporter class from the registry by its name.

    Args:
        exporter_name: The name of the exporter to retrieve.

    Returns:
        The exporter class.

    Raises:
        KeyError: If the exporter name is not found in the registry.
    """
    if exporter_name not in EXPORTER_REGISTRY:
        available_exporters = ", ".join(EXPORTER_REGISTRY.keys())
        raise KeyError(
            f"Exporter '{exporter_name}' not found. "
            f"Available exporters: {available_exporters}"
        )
    return EXPORTER_REGISTRY[exporter_name]


def list_exporters() -> List[str]:
    """Returns a list of names of all registered exporters."""
    return list(EXPORTER_REGISTRY.keys())


# Import and register built-in exporters
from . import console
from . import performance
from . import api
from . import otlp
from . import prometheus

__all__ = [
    "Exporter",
    "EXPORTER_REGISTRY",
    "register_exporter",
    "get_exporter",
    "list_exporters",
]
