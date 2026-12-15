import logging
from flask import Blueprint, jsonify, request
from config import SHEET_DATOS
from .common import cached, get_sheet, unavailable
from backend.services.scoring import record_habit, record_measurement
from .challenges import schedule_check

logger = logging.getLogger(__name__)
bp = Blueprint("records", __name__)


@bp.route('/api/historia')
@cached(120)
def api_historia():
    """
    Returns full time series for a habit and user.
    Query: user, habito (e.g. 'peso', 'pasos')
    Returns: [{fecha, valor}] sorted by date
    """
    usuario = request.args.get('user', '').strip()
    habito  = request.args.get('habito', '').strip().lower()
    if not usuario or not habito:
        return jsonify({'error': 'user and habito params required'}), 400

    try:
        sheet = get_sheet(SHEET_DATOS)
        data  = sheet.get_all_records()
        rows  = [r for r in data if r.get('Usuario') == usuario]

        entries = []
        for r in rows:
            hab = (r.get('Hábito') or r.get('Habito') or '').lower()
            if hab != habito:
                continue
            val = r.get('Valor (L)') or r.get('Valor')
            try:
                val = float(val) if val not in (None, '') else None
            except (ValueError, TypeError):
                val = None
            if val is not None:
                entries.append({'fecha': str(r.get('Fecha', '')), 'valor': val})

        entries.sort(key=lambda x: x['fecha'])
        resp = jsonify(entries)
        return resp
    except Exception as e:
        logger.warning(f'api_historia: {e}')
        return unavailable()


@bp.route('/api/registro', methods=['POST'])
def api_registro():
    """
    Registra hábitos desde el dashboard web.
    Body: {user, fecha, entries: [{habito, valor}]}
    Reutiliza la misma lógica de puntos que el bot de Discord.
    """
    body = request.get_json(silent=True) or {}
    usuario = body.get('user', '').strip()
    fecha   = body.get('fecha', '').strip()
    entries = body.get('entries', [])

    if not usuario or not fecha or not entries:
        return jsonify({'error': 'Faltan campos: user, fecha, entries'}), 400

    sheet_datos = get_sheet(SHEET_DATOS)
    sheet_metas = get_sheet('Metas')
    metas = sheet_metas.get_all_records()
    metas_usuario = [m for m in metas if m.get('Usuario') == usuario]

    if not metas_usuario:
        return jsonify({'error': f'No se encontraron metas para {usuario}'}), 404

    results = []
    for entry in entries:
        habito_raw = str(entry.get('habito', '')).strip().lower()
        valor_raw  = str(entry.get('valor', '')).strip()
        try:
            valor = float(valor_raw)
            valor_is_numeric = True
        except (ValueError, TypeError):
            valor = valor_raw
            valor_is_numeric = False

        if not valor_raw:
            continue

        # Find matching meta (case-insensitive)
        meta = next((m for m in metas_usuario if m.get('Hábito', '').lower() == habito_raw), None)

        if meta is None or not valor_is_numeric:
            # No meta configured or string value — log as measurement without points
            record_measurement(sheet_datos, usuario, fecha, habito_raw, valor)
            results.append({'habito': habito_raw, 'valor': valor, 'cumplido': None, 'puntos': 0})
            continue

        score = record_habit(sheet_datos, usuario, fecha, habito_raw, valor, meta)
        results.append({"habito": habito_raw, "valor": valor,
                        "cumplido": score.met, "puntos": score.points})

    habit_results = [r for r in results if r.get('cumplido') is not None]
    cumplidos = sum(1 for r in habit_results if r.get('cumplido'))
    total     = len(habit_results)
    message   = f'{cumplidos}/{total} hábitos cumplidos registrados para {usuario} ({fecha})'

    # Check logros asynchronously so we don't delay the response
    schedule_check(usuario)

    return jsonify({'message': message, 'results': results})
