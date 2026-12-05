# Sistema de Control de Inventario – Tienda / Supermercado

Proyecto TCC del curso **Programación en Python** – Universidad de Cartagena, Facultad de Ingeniería.
Estudiantes: Camilo Andres Castellar Mercado, Alan Brito.

Aplicación de consola en Python 3 que registra productos, controla entradas y salidas,
genera alertas de stock bajo, calcula el valor del inventario y guarda todo en SQLite
mediante el ORM SQLAlchemy.

## Requisitos

- Python 3.10 o superior
- SQLAlchemy 2.x

```powershell
python -m pip install -r requirements.txt
```

## Ejecución

```powershell
python main.py
```

La primera vez se crea el archivo `inventario.db`. Use la opción **12** del menú para cargar
datos de prueba (10 productos en 5 categorías).

## Pruebas automáticas

```powershell
python -m unittest discover -s tests -v
```

Las pruebas usan una base de datos en memoria y no modifican `inventario.db`.

## Estructura

| Archivo | Contenido |
|---|---|
| `main.py` | Menú de consola y opciones del usuario |
| `inventario.py` | Clase `Inventario` (lógica de negocio) |
| `models.py` | Modelos ORM: `Categoria`, `Producto`, `Movimiento` |
| `database.py` | Conexión SQLite y creación de tablas |
| `utils.py` | Lectura validada de datos y tablas de texto |
| `tests/test_inventario.py` | Pruebas unitarias |
| `docs/` | Documentación del proyecto (Word) |
