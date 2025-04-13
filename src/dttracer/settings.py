"""
Configuration settings management for dttracer.
"""

import os
from typing import Any, Dict, Optional

try:
    import toml
except ImportError:
    toml = None

from .exporters import BaseExporter, ConsoleExporter, ApiExporter, OTLPExporter


class Settings:
    """Manages configuration for dttracer."""

    DEFAULT_CONFIG: Dict[str, Any] = {
        'trace': {
            'enabled': True,
        },
        'exporters': {
            'console': {
                'enabled': True,
            },
            'api': {
                'enabled': True,
                'endpoint': 'http://localhost:8000/api/traces',
            },
            'performance': {
                'enabled': False,
            },
            'otlp': {
                'enabled': False,
                'endpoint': None,  # Will be read from env or config
                'service_name': 'dttracer',
                'service_version': '1.0.0',
            },
        },
        'log': {
            'level': 'INFO',
            'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        }
    }

    def __init__(self, config_file: Optional[str] = None):
        """Initializes settings.

        Args:
            config_file: Path to a TOML configuration file.
        """
        self._config: Dict[str, Any] = self._deepcopy(self.DEFAULT_CONFIG)
        if config_file and toml:
            self._load_from_file(config_file)
        self._load_from_env()
        self._exporters: Dict[str, BaseExporter] = {}

    def _deepcopy(self, d: Dict[str, Any]) -> Dict[str, Any]:
        """Creates a deep copy of a dictionary."""
        if isinstance(d, dict):
            return {k: self._deepcopy(v) for k, v in d.items()}
        return d

    def _load_from_file(self, config_file: str):
        """Loads configuration from a TOML file."""
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                file_config = toml.load(f)
            self._merge_config(self._config, file_config)
        except FileNotFoundError:
            # It's okay if the file doesn't exist, we just use defaults.
            pass
        except toml.TomlDecodeError as e:
            print(f"Error decoding TOML config file '{config_file}': {e}")
        except Exception as e:
            print(f"An unexpected error occurred while loading config: {e}")

    def _load_from_env(self):
        """Overrides configuration with environment variables."""
        if 'DTTRACER_TRACE_ENABLED' in os.environ:
            self._config['trace']['enabled'] = os.getenv('DTTRACER_TRACE_ENABLED').lower() in ('true', '1')

        # Console Exporter
        if 'DTTRACER_CONSOLE_EXPORTER_ENABLED' in os.environ:
            self._config['exporters']['console']['enabled'] = os.getenv('DTTRACER_CONSOLE_EXPORTER_ENABLED').lower() in ('true', '1')

        # API Exporter
        if 'DTTRACER_API_EXPORTER_ENABLED' in os.environ:
            self._config['exporters']['api']['enabled'] = os.getenv('DTTRACER_API_EXPORTER_ENABLED').lower() in ('true', '1')
        if 'DTTRACER_API_ENDPOINT' in os.environ:
            self._config['exporters']['api']['endpoint'] = os.getenv('DTTRACER_API_ENDPOINT')

        # Performance Exporter
        if 'DTTRACER_PERFORMANCE_EXPORTER_ENABLED' in os.environ:
            self._config['exporters']['performance']['enabled'] = os.getenv('DTTRACER_PERFORMANCE_EXPORTER_ENABLED').lower() in ('true', '1')
        
        # OTLP Exporter
        if 'DTTRACER_OTLP_EXPORTER_ENABLED' in os.environ:
            self._config['exporters']['otlp']['enabled'] = os.getenv('DTTRACER_OTLP_EXPORTER_ENABLED').lower() in ('true', '1')
        # OTLP specific env vars are handled inside the exporter class itself

        # Logging
        if 'DTTRACER_LOG_LEVEL' in os.environ:
            self._config['log']['level'] = os.getenv('DTTRACER_LOG_LEVEL')

    def _merge_config(self, base: Dict[str, Any], override: Dict[str, Any]):
        """Recursively merges an override dictionary into a base dictionary."""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge_config(base[key], value)
            else:
                base[key] = value

    @property
    def trace_enabled(self) -> bool:
        """Returns True if tracing is enabled."""
        return self._config.get('trace', {}).get('enabled', False)

    @property
    def log_config(self) -> Dict[str, str]:
        """Returns logging configuration."""
        return self._config.get('log', {})

    def _create_exporter(self, name: str, exporter_config: Dict[str, Any]) -> Optional[BaseExporter]:
        """Instantiates an exporter based on its name and configuration."""
        if not exporter_config.get('enabled', False):
            return None

        exporter_map = {
            'console': lambda: ConsoleExporter(),
            'api': lambda: ApiExporter(exporter_config.get('endpoint')),
            'otlp': lambda: OTLPExporter(
                endpoint=exporter_config.get('endpoint'),
                service_name=exporter_config.get('service_name'),
                service_version=exporter_config.get('service_version')
            ),
            # Performance exporter is a special case and is instantiated by the tracer
            'performance': lambda: None, 
        }

        if name in exporter_map:
            try:
                return exporter_map[name]()
            except Exception as e:
                print(f"Could not initialize exporter '{name}': {e}")
                return None
        
        return None

    @property
    def active_exporters(self) -> Dict[str, BaseExporter]:
        """A dictionary of enabled and instantiated exporters."""
        # Create exporters lazily and cache them
        if not self._exporters:
            for name, exporter_config in self._config.get('exporters', {}).items():
                exporter = self._create_exporter(name, exporter_config)
                if exporter:
                    self._exporters[name] = exporter
        return self._exporters

    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value using dot notation (e.g., 'exporters.api.enabled')."""
        keys = key.split('.')
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

