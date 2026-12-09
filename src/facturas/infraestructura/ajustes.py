"""Configuracion por variables de entorno (pydantic-settings)."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Ajustes(BaseSettings):
    """Ajustes de la aplicacion; ver .env.example."""

    model_config = SettingsConfigDict(env_prefix="FACTURAS_", env_file=".env")

    database_url: str = "sqlite:///./facturas.db"
    puerto: int = 8000
    reglas: str = "config/reglas.json"


def cargar_ajustes() -> Ajustes:
    """Crea los ajustes leyendo el entorno y el fichero .env si existe."""
    return Ajustes()
