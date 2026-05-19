import logging
from pathlib import Path

import pikepdf

logger = logging.getLogger(__name__)


def unlock_pdf(pdf_path: Path, password: str) -> Path:
    output_path = pdf_path.parent / f"unlocked_{pdf_path.name}"
    passwords_to_try = [password, ""] if password else [""]

    for pwd in passwords_to_try:
        try:
            with pikepdf.open(str(pdf_path), password=pwd) as pdf:
                pdf.save(str(output_path))
            logger.info(f"Unlocked PDF saved to {output_path}")
            return output_path
        except pikepdf.PasswordError:
            continue

    raise pikepdf.PasswordError(f"invalid password")
