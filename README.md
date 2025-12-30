# universidadcsv

## Requisitos

- Python 3.11+ (recomendado)

## Instalación

1) Crear un entorno virtual

```powershell
python -m venv .venv
```

2) Activarlo

```powershell
.\.venv\Scripts\Activate.ps1
```

3) Instalar dependencias

```powershell
pip install -r requirements.txt
```

## Script (export desde PDF)

Genera un CSV con:

- `universidad_original`
- `abreviado` (si está presente en el PDF, por ejemplo "... - UBA")

El nombre sale sin texto entre paréntesis.

```powershell
python -m app.export export --out data\universidades.csv
```

Si el PDF cambia de ruta:

```powershell
python -m app.export export --out data\universidades.csv --pdf "C:\ruta\al\archivo.pdf"