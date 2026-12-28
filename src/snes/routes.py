"""Flask routes for the SNES emulator web app.

The emulation itself runs client-side in the browser (Snes9x compiled to
WebAssembly).  These routes are responsible for:
  * serving the single-page UI,
  * listing the ROMs registered in the app,
  * streaming a ROM's bytes to the browser so they can be handed to the
    WebAssembly engine (which expects the raw cartridge image).
"""

import logging

from flask import Blueprint, render_template, jsonify, send_file, abort

from app import db
from snes.models import Rom

logger = logging.getLogger('snes')

snes_bp = Blueprint('snes', __name__, template_folder='templates')


@snes_bp.route('/')
def index():
    """Render the emulator dashboard page."""
    roms = Rom.query.order_by(Rom.name).all()
    logger.info('Served SNES emulator dashboard (%d ROMs available).', len(roms))
    return render_template('snes/index.html', roms=roms)


@snes_bp.route('/api/roms/')
def api_roms():
    """Return the registered ROMs as JSON."""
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