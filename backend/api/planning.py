import logging
from flask import Blueprint, jsonify, request
from config import SHEET_DATOS
from .common import cached, get_sheet, unavailable

logger = logging.getLogger(__name__)
bp = Blueprint("planning", __name__)


@bp.route('/api/checkpoints')
@cached(300)
def api_checkpoints():
    """
    Returns challenge timeline checkpoints from the 'Checkpoints' sheet,
    optionally filtered by user.
    Expected columns: Usuario (optional), Semana, Fecha, Título, Corto, Ícono, PesoMeta
    """
    usuario = request.args.get('user', '').strip()
    try:
        sheet = get_sheet('Checkpoints')
        rows  = sheet.get_all_records()
        result = []
        for r in rows:
            row_user = r.get('Usuario', '')
            if usuario and row_user and row_user != usuario:
                continue
            peso_meta_raw = r.get('PesoMeta') or r.get('Peso Meta') or r.get('peso_meta') or ''
            try:
                peso_meta = float(peso_meta_raw) if peso_meta_raw not in ('', None) else None
            except (ValueError, TypeError):
                peso_meta = None
            result.append({
                'semana':    int(r.get('Semana') or 0),
                'fecha':     str(r.get('Fecha') or ''),
                'titulo':    r.get('Título') or r.get('Titulo') or '',
                'corto':     r.get('Corto') or '',
                'icono':     r.get('Ícono') or r.get('Icono') or r.get('Emoji') or 'flag',
                'peso_meta': peso_meta,
            })
        resp = jsonify(result)
        return resp
    except Exception as e:
        logger.warning(f'api_checkpoints: {e}')
        return unavailable()


@bp.route('/api/vision')
@cached(300)
def api_vision():
    """
    Returns vision board tiles for a user from the 'Visión' sheet.
    Expected columns: Usuario, Tipo, Titulo, Texto, Autor, Color, URL
    """
    usuario = request.args.get('user', '').strip()
    try:
        sheet = get_sheet('Visión')
        rows  = sheet.get_all_records()
        result = []
        for r in rows:
            u = r.get('Usuario', '')
            if usuario and u != usuario:
                continue
            result.append({
                'tipo':   (r.get('Tipo') or 'meta').lower(),
                'titulo': r.get('Título') or r.get('Titulo') or '',
                'texto':  r.get('Texto') or '',
                'autor':  r.get('Autor') or '',
                'color':  r.get('Color') or '',
                'url':    r.get('URL') or '',
            })
        resp = jsonify(result)
        return resp
    except Exception as e:
        logger.warning(f'api_vision: {e}')
        return unavailable()


@bp.route('/api/plan')
@cached(300)
def api_plan():
    """
    Returns training plan from the 'Plan' sheet, optionally filtered by user.
    Expected columns: Usuario (optional), Fase, TituloFase, Semana, Dia, Titulo, Tipo, Duracion, Tags, Descripcion
    """
    usuario = request.args.get('user', '').strip()
    try:
        sheet = get_sheet('Plan')
        rows  = sheet.get_all_records()
        result = []
        for r in rows:
            row_user = r.get('Usuario', '')
            # Include row if no user filter, or if row has no usuario, or if matches
            if usuario and row_user and row_user != usuario:
                continue
            result.append({
                'Fase':        r.get('Fase') or '',
                'TituloFase':  r.get('TituloFase') or r.get('Titulo Fase') or '',
                'Semana':      r.get('Semana') or '',
                'Dia':         r.get('Dia') or r.get('Día') or '',
                'Titulo':      r.get('Titulo') or r.get('Título') or '',
                'Tipo':        r.get('Tipo') or '',
                'Duracion':    r.get('Duracion') or r.get('Duración') or '',
                'Tags':        r.get('Tags') or '',
                'Descripcion': r.get('Descripcion') or r.get('Descripción') or '',
            })
        resp = jsonify(result)
        return resp
    except Exception as e:
        logger.warning(f'api_plan: {e}')
        return unavailable()


@bp.route('/api/metas')
@cached(300)
def api_metas():
    """
    Returns goal configuration for a user from the 'Metas' sheet,
    enriched with approximate progress percentage from Datos.
    """
    usuario = request.args.get('user', '').strip()
    if not usuario:
        return jsonify({'error': 'user param required'}), 400

    try:
        sheet_metas = get_sheet('Metas')
        metas = [m for m in sheet_metas.get_all_records() if m.get('Usuario') == usuario]

        sheet_datos = get_sheet(SHEET_DATOS)
        datos = sheet_datos.get_all_records()
        user_datos = [r for r in datos if r.get('Usuario') == usuario]

        result = []
        for m in metas:
            hab = (m.get('Hábito') or '').lower()
            meta_val = float(m.get('Meta') or 0)
            tipo = m.get('Tipo', '+')

            vals = [
                float(r.get('Valor (L)') or r.get('Valor') or 0)
                for r in user_datos
                if (r.get('Hábito') or r.get('Habito') or '').lower() == hab
            ]
            last_val  = vals[-1] if vals else 0
            promedio  = round(sum(vals) / len(vals), 2) if vals else 0
            ref_val   = promedio  # usar promedio como referencia de progreso

            if meta_val:
                if tipo == '+':
                    progreso = min(100, round(ref_val / meta_val * 100))
                else:
                    progreso = min(100, round((1 - max(0, ref_val - meta_val) / meta_val) * 100)) if ref_val <= meta_val * 2 else 0
            else:
                progreso = 0

            result.append({
                'habito':   hab,
                'meta':     meta_val,
                'unidad':   m.get('Unidad') or '',
                'puntos':   float(m.get('Puntos') or 0),
                'carril':   m.get('Carril') or m.get('Lane') or '',
                'progreso': progreso,
                'promedio': promedio,
                'ultimo':   last_val,
                'n':        len(vals),
            })
        resp = jsonify(result)
        return resp
    except Exception as e:
        logger.warning(f'api_metas: {e}')
        return unavailable()


@bp.route('/api/fotos', methods=['GET'])
@cached(60)
def api_fotos_get():
    """Returns photos for a user from the 'Fotos' sheet."""
    usuario = request.args.get('user', '').strip()
    tipo    = request.args.get('tipo', '')
    if not usuario:
        return jsonify({'error': 'user param required'}), 400

    try:
        sheet = get_sheet('Fotos')
        rows  = sheet.get_all_records()
        result = []
        for r in rows:
            if r.get('Usuario') != usuario:
                continue
            if tipo and r.get('Tipo', '') != tipo:
                continue
            result.append({
                'fecha':  str(r.get('Fecha') or ''),
                'semana': r.get('Semana') or '',
                'url':    r.get('URL') or '',
                'nota':   r.get('Nota') or '',
                'tipo':   r.get('Tipo') or 'progreso',
            })
        result.sort(key=lambda x: x['fecha'], reverse=True)
        resp = jsonify(result)
        return resp
    except Exception as e:
        logger.warning(f'api_fotos_get: {e}')
        return unavailable()


@bp.route('/api/fotos', methods=['POST'])
def api_fotos_post():
    """Saves a photo URL to the 'Fotos' sheet."""
    body    = request.get_json(silent=True) or {}
    usuario = body.get('user', '').strip()
    fecha   = body.get('fecha', '').strip()
    url     = body.get('url', '').strip()
    semana  = body.get('semana', '')
    nota    = body.get('nota', '')
    tipo    = body.get('tipo', 'progreso')

    if not usuario or not url:
        return jsonify({'error': 'user and url required'}), 400

    try:
        sheet = get_sheet('Fotos')
        sheet.append_row([usuario, fecha, semana, url, nota, tipo])
        return jsonify({'status': 'ok'})
    except Exception as e:
        logger.error(f'api_fotos_post: {e}', exc_info=True)
        return jsonify({'error': str(e)}), 500


@bp.route('/api/vision', methods=['POST'])
def api_vision_post():
    """Appends any tile type to the 'Visión' sheet."""
    body    = request.get_json(silent=True) or {}
    usuario = body.get('user', '').strip()
    tipo    = body.get('tipo', 'imagen').strip()
    titulo  = body.get('titulo', '').strip()
    texto   = body.get('texto', '').strip()
    autor   = body.get('autor', '').strip()
    color   = body.get('color', '').strip()
    url     = body.get('url', '').strip()

    if not usuario:
        return jsonify({'error': 'user required'}), 400

    try:
        sheet = get_sheet('Visión')
        # Columns: Usuario, Tipo, Título, Texto, Autor, Color, URL
        sheet.append_row([usuario, tipo, titulo, texto, autor, color, url])
        return jsonify({'status': 'ok'})
    except Exception as e:
        logger.error(f'api_vision_post: {e}', exc_info=True)
        return jsonify({'error': str(e)}), 500
