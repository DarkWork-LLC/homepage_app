"""Flask routes for the SNES emulator web app.

The emulation itself runs client-side in the browser (Snes9x compiled to
WebAssembly).  These routes are responsible for:
  * serving the single-page UI,
  * listing the ROMs registered in the app,
  * streaming a ROM's bytes to the browser so they can be handed to the
    WebAssembly engine (which expects the raw cartridge image).
"""

import logging
import os

from flask import Blueprint, render_template, jsonify, send_file, abort

from app import db
from snes.models import Rom

logger = logging.getLogger('snes')

snes_bp = Blueprint('snes', __name__, template_folder='templates')


def _seed_roms_if_needed():
    """Automatically seed SNES ROMs from the roms/ directory if missing."""
    roms_dir = os.path.abspath(
        os.path.join(os.path.dirname(__file__), '..', '..', 'roms')
    )
    if not os.path.exists(roms_dir):
        return
    changed = False
    for filename in os.listdir(roms_dir):
        if filename.startswith('.'):
            continue
        rom_path = os.path.join(roms_dir, filename)
        if os.path.isfile(rom_path):
            file_size = os.path.getsize(rom_path)
            existing = Rom.query.filter_by(filename=filename).first()
            if not existing:
                name = os.path.splitext(filename)[0]
                rom = Rom(name=name, filename=filename, file_size=file_size)
                db.session.add(rom)
                changed = True
            elif existing.file_size != file_size:
                existing.file_size = file_size
                changed = True
    if changed:
        db.session.commit()


@snes_bp.route('/')
@snes_bp.route('/play')
@snes_bp.route('/play/')
def index():
    """Render the emulator dashboard page."""
    _seed_roms_if_needed()
    roms = Rom.query.order_by(Rom.name).all()
    logger.info('Served SNES emulator dashboard (%d ROMs available).', len(roms))
    return render_template('snes/index.html', roms=roms)


@snes_bp.route('/api/roms/')
def api_roms():
    """Return the registered ROMs as JSON."""
    _seed_roms_if_needed()
    roms = Rom.query.order_by(Rom.name).all()
    logger.info('Listed %d SNES ROMs via API.', len(roms))
    return jsonify({'roms': [
        {
            'id': rom.id,
            'name': rom.name,
            'filename': rom.filename,
            'size': rom.file_size,
            'file_size': rom.file_size,
        } for rom in roms
    ]})


@snes_bp.route('/api/roms/<int:rom_id>/stream/')
def api_rom_stream(rom_id):
    """Stream the raw ROM bytes (application/octet-stream) to the caller."""
    rom = db.session.get(Rom, rom_id)
    if rom is None:
        logger.warning('Requested missing SNES ROM id=%s.', rom_id)
        abort(404)
    logger.info('Streaming SNES ROM id=%s (%s).', rom_id, rom.filename)
    return send_file(
        rom.rom_path,
        mimetype='application/octet-stream',
        download_name=rom.filename,
        as_attachment=True,
    )
