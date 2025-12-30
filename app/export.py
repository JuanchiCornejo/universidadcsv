from __future__ import annotations

import argparse
import csv
from pathlib import Path

from .pdf_source import parse_institutos_from_pdf


def export_csv(out_path: Path, pdf_path: Path) -> None:
    rows = parse_institutos_from_pdf(pdf_path)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "universidad_original",
                "abreviado",
            ],
        )
        writer.writeheader()
        for r in rows:
            writer.writerow(
                {
                    "universidad_original": r.institucion,
                    "abreviado": r.abreviado or "",
                }
            )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="universidadcsv")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_exp = sub.add_parser(
        "export",
        help="Genera un CSV desde el PDF con universidad_original y datos de contacto.",
    )
    p_exp.add_argument(
        "--out",
        required=True,
        help="Ruta del CSV final a generar (ej: data/universidades.csv)",
    )

    p_exp.add_argument(
        "--pdf",
        required=False,
        help="Ruta del PDF fuente. Por defecto, usa el PDF dentro de la carpeta data/.",
    )

    return p


def main() -> None:
    p = build_parser()
    args = p.parse_args()

    default_pdf = Path(__file__).resolve().parents[1] / "data" / "institutos_universitarios_-_listado_web_-_abril_2025 (1).pdf"

    if args.cmd == "export":
        export_csv(Path(args.out), Path(args.pdf) if args.pdf else default_pdf)
        return

    raise SystemExit(2)


if __name__ == "__main__":
    main()
