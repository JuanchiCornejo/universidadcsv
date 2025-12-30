from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

import requests
from bs4 import BeautifulSoup


CIN_URL = "https://www.cin.edu.ar/instituciones-universitarias/"


@dataclass(frozen=True)
class UniversidadRow:
    universidad: str
    rector: str | None
    domicilio: str | None
    telefono: str | None
    fax: str | None
    email: str | None
    sitio_web: str | None
    contacto_raw: str | None


def _clean(s: str | None) -> str | None:
    if s is None:
        return None
    s2 = re.sub(r"\s+", " ", s).strip()
    return s2 or None


def _extract_contact_fields(contacto_raw: str) -> tuple[str | None, str | None, str | None, str | None, str | None]:
    domicilio = None
    telefono = None
    fax = None
    email = None
    sitio_web = None

    for line in [l.strip() for l in contacto_raw.split("\n") if l.strip()]:
        if line.lower().startswith("domicilio:"):
            domicilio = _clean(line.split(":", 1)[1])
        elif line.lower().startswith("teléfono:") or line.lower().startswith("telefonos:") or line.lower().startswith("teléfonos:"):
            telefono = _clean(line.split(":", 1)[1])
        elif line.lower().startswith("fax:"):
            fax = _clean(line.split(":", 1)[1])
        elif line.lower().startswith("e-mail:") or line.lower().startswith("email:"):
            email = _clean(line.split(":", 1)[1])
        elif line.lower().startswith("sitio web:"):
            sitio_web = _clean(line.split(":", 1)[1])

    return domicilio, telefono, fax, email, sitio_web


def _node_text_with_breaks(node) -> str:
    for br in node.find_all("br"):
        br.replace_with("\n")
    return node.get_text("\n", strip=True)


def scrape_universidades(session: requests.Session | None = None) -> list[UniversidadRow]:
    sess = session or requests.Session()
    resp = sess.get(CIN_URL, timeout=45)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")

    rows: list[UniversidadRow] = []
    for holder in soup.select("div.toggle-holder"):
        header = holder.select_one("div.toggle-header")
        box = holder.select_one("div.togglebox")
        if header is None or box is None:
            continue

        universidad = _clean(header.get_text(" ", strip=True))
        if not universidad:
            continue

        rector = None
        contacto_raw = None

        strongs = box.find_all("strong")
        for st in strongs:
            label = _clean(st.get_text(" ", strip=True))
            if not label:
                continue

            label_l = label.lower()
            if label_l.startswith("rector"):
                p = st.find_parent("p")
                if p is not None:
                    next_p = p.find_next_sibling("p")
                    if next_p is not None:
                        rector = _clean(next_p.get_text(" ", strip=True))

            if label_l == "contacto":
                p = st.find_parent("p")
                if p is not None:
                    next_p = p.find_next_sibling("p")
                    if next_p is not None:
                        contacto_raw = _clean(_node_text_with_breaks(next_p))

        domicilio = telefono = fax = email = sitio_web = None
        if contacto_raw:
            domicilio, telefono, fax, email, sitio_web = _extract_contact_fields(contacto_raw)

        rows.append(
            UniversidadRow(
                universidad=universidad,
                rector=rector,
                domicilio=domicilio,
                telefono=telefono,
                fax=fax,
                email=email,
                sitio_web=sitio_web,
                contacto_raw=contacto_raw,
            )
        )

    return rows


def universidades_to_csv_rows(rows: Iterable[UniversidadRow]) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    for r in rows:
        out.append(
            {
                "universidad": r.universidad,
                "rector": r.rector or "",
                "domicilio": r.domicilio or "",
                "telefono": r.telefono or "",
                "fax": r.fax or "",
                "email": r.email or "",
                "sitio_web": r.sitio_web or "",
                "contacto_raw": r.contacto_raw or "",
            }
        )
    return out
