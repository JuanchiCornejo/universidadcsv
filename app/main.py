from __future__ import annotations

import csv
import io
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.responses import Response

from .scraper import scrape_universidades, universidades_to_csv_rows


app = FastAPI()


@app.get("/universidades.csv")
def universidades_csv() -> Response:
    rows = universidades_to_csv_rows(scrape_universidades())

    buf = io.StringIO(newline="")
    fieldnames = [
        "universidad",
        "domicilio",
        "telefono",
        "fax",
        "email",
        "sitio_web",
        "contacto_raw",
    ]
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows([{k: v for k, v in row.items() if k != "rector"} for row in rows])

    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"universidades_cin_{ts}.csv"

    return Response(
        content=buf.getvalue().encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
