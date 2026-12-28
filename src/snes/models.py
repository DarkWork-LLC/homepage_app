"""SQLAlchemy data model for the SNES ROM library served by this app."""

import os

from app import db


class Rom(db.Model):
    """Metadata + file for one Super Nintendo cartridge image (.smc / .sfc)."""

    __tablename__ = 'snes_rom'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    filename = db.Column(db.String(255), unique=True, nullable=False)
    file_size = db.Column(db.BigInteger, nullable=False)
    uploaded_at = db.Column(db.DateTime, server_default=db.func.now())

    @property
    def rom_path(self):
        """Absolute path to the ROM file on disk."""
        return os.path.abspath(
            os.path.join(os.path.dirname(__file__), '..', '..', 'roms', self.filename)
        )

    def __str__(self):
        return self.name

    def __repr__(self):
        return f'<Rom {self.name!r}>'
