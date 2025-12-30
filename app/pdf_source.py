from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader


@dataclass(frozen=True)
class InstitutoRow:
    institucion: str
    abreviado: str | None


def _clean(s: str | None) -> str | None:
    if s is None:
        return None
    s2 = re.sub(r"\s+", " ", s).strip()
    return s2 or None


def _strip_parentheses(s: str) -> str:
    # Quita cualquier texto entre paréntesis (incluyendo los paréntesis)
    # Repite para cubrir múltiples grupos.
    prev = None
    cur = s
    while prev != cur:
        prev = cur
        cur = re.sub(r"\s*\([^()]*\)", "", cur)
    return re.sub(r"\s+", " ", cur).strip().rstrip(",")


def _extract_abbrev(name: str) -> tuple[str, str | None]:
    """Separa abreviado/sigla si viene como 'NOMBRE - SIGLA' o 'NOMBRE – SIGLA'."""
    s = name.strip()
    for sep in (" - ", " – ", " — "):
        if sep in s:
            left, right = s.rsplit(sep, 1)
            left = left.strip().rstrip(",")
            right = right.strip().rstrip(",")
            # Siglas típicas: letras/números y guiones, 2..12 chars aprox
            if re.fullmatch(r"[A-Za-zÁÉÍÓÚÜÑ0-9-]{2,15}", right):
                return left, right
            return s, None
    return s, None


def _extract_contact_fields(contacto_raw: str) -> tuple[str | None, str | None, str | None, str | None, str | None]:
    domicilio = None
    telefono = None
    fax = None
    email = None
    sitio_web = None

    for line in [l.strip() for l in contacto_raw.split("\n") if l.strip()]:
        ll = line.lower()
        if ll.startswith("domicilio:"):
            domicilio = _clean(line.split(":", 1)[1])
        elif ll.startswith("teléfono:") or ll.startswith("teléfonos:") or ll.startswith("telefonos:"):
            telefono = _clean(line.split(":", 1)[1])
        elif ll.startswith("fax:"):
            fax = _clean(line.split(":", 1)[1])
        elif ll.startswith("e-mail:") or ll.startswith("email:"):
            email = _clean(line.split(":", 1)[1])
        elif ll.startswith("sitio web:"):
            sitio_web = _clean(line.split(":", 1)[1])

    return domicilio, telefono, fax, email, sitio_web


def _pdf_text(path: Path) -> str:
    reader = PdfReader(str(path))
    parts: list[str] = []
    for page in reader.pages:
        txt = page.extract_text() or ""
        parts.append(txt)
    return "\n".join(parts)


def parse_institutos_from_pdf(pdf_path: Path) -> list[InstitutoRow]:
    """Parser inicial.

    El PDF suele venir como listado con bloques por institución.
    Este parser intenta:
    - detectar inicio de bloque por líneas que parecen nombres largos (sin prefijos de campo)
    - juntar líneas de contacto hasta el próximo nombre.

    Si el formato del PDF cambia, ajustamos esta función mirando un extracto del texto.
    """

    text = _pdf_text(pdf_path)
    lines = [l.strip() for l in text.splitlines()]
    lines = [l for l in lines if l]

    def is_field_line(l: str) -> bool:
        ll = l.lower()
        return (
            ll.startswith("domicilio:")
            or ll.startswith("teléfono:")
            or ll.startswith("teléfonos:")
            or ll.startswith("telefonos:")
            or ll.startswith("fax:")
            or ll.startswith("e-mail:")
            or ll.startswith("email:")
            or ll.startswith("sitio web:")
        )

    numbered_name_re = re.compile(r"^\s*(\d+)\s*[\.)]\s*(.+?)\s*$")

    def name_from_line(l: str) -> str | None:
        """Devuelve el nombre si la línea inicia un registro (ej: '1. UNIVERSIDAD ...')."""
        if is_field_line(l):
            return None

        m = numbered_name_re.match(l)
        if not m:
            return None

        name = m.group(2).strip()
        name = _strip_parentheses(name)
        return name or None

    def is_noise_line(l: str) -> bool:
        ll = l.lower()
        if "página" in ll or "pagina" in ll:
            return True
        if "abril" in ll and "2025" in ll:
            return True
        if "listado" in ll and "instituciones" in ll:
            return True
        if "del sistema universitario" in ll:
            return True
        if ll.startswith("subsecretaría") or ll.startswith("direccion") or ll.startswith("dirección"):
            return True
        if ll.endswith("/ estatales"):
            return True
        return False

    blocks: list[tuple[str, list[str]]] = []
    current_name: str | None = None
    current_contact_lines: list[str] = []
    started_contact = False

    for l in lines:
        if is_noise_line(l):
            continue

        maybe_name = name_from_line(l)
        if maybe_name is not None:
            if current_name is not None:
                blocks.append((current_name, current_contact_lines))
            current_name = maybe_name
            current_contact_lines = []
            started_contact = False
            continue

        if current_name is None:
            continue

        # Continuación del nombre (algunas entradas se cortan en varias líneas)
        if not started_contact and not is_field_line(l):
            # Evitar agregar títulos sueltos
            if len(l) >= 3 and not is_noise_line(l):
                current_name = _strip_parentheses(f"{current_name} {l}")
            continue

        if is_field_line(l):
            started_contact = True
            current_contact_lines.append(l)
            continue

        # Si ya empezó el contacto, a veces sigue en líneas siguientes
        if started_contact:
            current_contact_lines.append(l)

    if current_name is not None:
        blocks.append((current_name, current_contact_lines))

    out: list[InstitutoRow] = []
    for name, contact_lines in blocks:
        cleaned_name = _strip_parentheses(_clean(name) or name)
        cleaned_name, abbr = _extract_abbrev(cleaned_name)

        out.append(
            InstitutoRow(
                institucion=cleaned_name,
                abreviado=abbr,
            )
        )

    return out
