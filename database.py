"""
database.py
Configuración de la base de datos SQLite y del ORM (SQLAlchemy).

Aquí se define:
  - La ruta del archivo de base de datos (inventario.db).
  - La clase Base de la que heredan todos los modelos ORM.
  - La función configurar_bd(), que crea las tablas y devuelve
    una "fábrica de sesiones" para hablar con la base de datos.
"""

from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# El archivo .db se guarda en la misma carpeta del proyecto.
RUTA_BD = Path(__file__).resolve().parent / "inventario.db"
URL_BD = f"sqlite:///{RUTA_BD}"


class Base(DeclarativeBase):
    """Clase base del ORM. Cada clase que herede de ella será una tabla."""


@event.listens_for(Engine, "connect")
def _activar_claves_foraneas(conexion_dbapi, _registro):
    """SQLite no valida las claves foráneas por defecto; aquí se activan."""
    cursor = conexion_dbapi.cursor()
    cursor.execute("PRAGMA foreign_keys = ON")
    cursor.close()


def configurar_bd(url: str = URL_BD):
    """Crea el motor, genera las tablas (si no existen) y devuelve la fábrica de sesiones.

    Se puede pasar otra URL, por ejemplo "sqlite:///:memory:" para las pruebas.
    """
    import models  # noqa: F401  (importarlo registra los modelos en Base.metadata)

    motor = create_engine(url, echo=False)
    Base.metadata.create_all(motor)
    return sessionmaker(bind=motor, expire_on_commit=False)
