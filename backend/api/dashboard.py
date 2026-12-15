import logging
import os

from flask import Blueprint, current_app, g, jsonify, render_template, request, send_from_directory

from config import SHEET_DATOS, SHEET_LEADERBOARD, SHEET_LEADERBOARD_TOTAL
from .common import cached, get_sheet, unavailable

logger = logging.getLogger(__name__)
bp = Blueprint("dashboard", __name__)


@bp.route('/', defaults={'path': ''})
@bp.route('/<path:path>')
def serve_react(path):
    """Serve React SPA from static/dist/; fall back to index.html for client-side routing."""
    if path and os.path.exists(os.path.join(current_app.config["REACT_BUILD"], path)):
        return send_from_directory(current_app.config["REACT_BUILD"], path)
    if os.path.exists(os.path.join(current_app.config["REACT_BUILD"], 'index.html')):
        resp = send_from_directory(current_app.config["REACT_BUILD"], 'index.html')
        resp.headers['Cache-Control'] = 'no-store'
        return resp
    return render_template('dashboard.html')


@bp.route('/ping')
def ping():
    return {"status": "ok", "message": "pong"}, 200


@bp.route('/api/clear-cache')
def clear_cache():
    """Limpia el caché para forzar recarga de datos."""
    current_app.extensions["response_cache"].clear()
    logger.info("Cache limpiado")
    return {"status": "ok", "message": "Cache limpiado"}, 200


@bp.route('/api/users')
@cached(60)
def api_users():
    sheet = get_sheet('Metas')
    metas = sheet.get_all_records()
    users = sorted({m['Usuario'] for m in metas if m.get('Usuario')})
    return jsonify(users)

@bp.route('/api/latest')
@cached(10)
def api_latest():
    limit = int(request.args.get('limit', 50))
    sheet = get_sheet(SHEET_DATOS)
    data = sheet.get_all_records()
    user = request.args.get("user", "").strip()
    if user:
        data = [row for row in data if row.get("Usuario") == user]
    # Assume sheet append order is chronological; return most recent
    recent = data[-limit:][::-1]
    return jsonify(recent)

@bp.route('/api/ranking')
@cached(30)
def api_ranking():
    tipo = request.args.get('type', 'semanal')
    top = int(request.args.get('top', 10))
    try:
        sheet_name = SHEET_LEADERBOARD if tipo == 'semanal' else SHEET_LEADERBOARD_TOTAL
        sheet = get_sheet(sheet_name)
        rows = sheet.get_all_values()
        if len(rows) <= 1:
            return jsonify([])
        result = []
        for row in rows[1:top+1]:
            usuario = row[0].strip() if len(row) > 0 else ''
            if not usuario:
                continue
            try:
                puntos = round(float(str(row[1]).replace(',', '').strip())) if len(row) > 1 and row[1].strip() else 0
            except (ValueError, TypeError):
                puntos = 0
            result.append({'usuario': usuario, 'puntos': puntos})
        return jsonify(result)
    except Exception as e:
        logger.warning(f'api_ranking: {e}')
        return unavailable()


@bp.route('/api/points')
@cached(120)
def api_points():
    # Returns aggregated points per user per day
    users_param = request.args.get('user', '')
    start = request.args.get('start')
    end = request.args.get('end')


    sheet = get_sheet(SHEET_DATOS)
    data = sheet.get_all_records()

    def in_range(fecha_str):
        if not fecha_str:
            return True
        if start and fecha_str < start:
            return False
        if end and fecha_str > end:
            return False
        return True

    users = [u.strip() for u in users_param.split(',')] if users_param else None

    agg = {}
    for r in data:
        usuario = r.get('Usuario')
        fecha = str(r.get('Fecha'))
        hab = r.get('Hábito') or r.get('Habito') or ''
        try:
            puntos = float(r.get('Puntos') or 0)
        except Exception:
            puntos = 0

        if users and usuario not in users:
            continue
        if not in_range(fecha):
            continue

        key = (usuario, hab, fecha)
        agg[key] = agg.get(key, 0) + puntos

    # Build nested series per user -> habit -> list
    series = {}
    for (usuario, hab, fecha), pts in agg.items():
        series.setdefault(usuario, {}).setdefault(hab, []).append({'date': fecha, 'puntos': pts})

    result = jsonify({'series': series})
    return result


@bp.route('/api/habits')
@cached(300)
def api_habits():
    # Return unique habits from Metas sheet
    try:
        sheet = get_sheet('Metas')
        metas = sheet.get_all_records()
        habits = sorted({m['Hábito'] for m in metas if m.get('Hábito')})
    except Exception:
        g.partial_read = True
        # Fallback: extract from Datos
        sheet = get_sheet(SHEET_DATOS)
        data = sheet.get_all_records()
        habits = sorted({r.get('Hábito') or r.get('Habito') for r in data if (r.get('Hábito') or r.get('Habito'))})
    return jsonify(habits)


@bp.route('/api/heatmap')
@cached(120)
def api_heatmap():
    """Retorna datos de cumplimiento para heatmap por usuario."""
    usuario = request.args.get('user', '')
    start = request.args.get('start', '')
    end = request.args.get('end', '')


    sheet = get_sheet(SHEET_DATOS)
    data = sheet.get_all_records()

    result = {}
    for r in data:
        u = r.get('Usuario', '')
        if usuario and u != usuario:
            continue

        fecha = str(r.get('Fecha', ''))
        if start and fecha < start:
            continue
        if end and fecha > end:
            continue

        hab = r.get('Hábito') or r.get('Habito') or ''
        cumplido = r.get('Cumplido', 0)

        if hab not in result:
            result[hab] = {}
        result[hab][fecha] = cumplido

    resp = jsonify(result)
    return resp


@bp.route('/api/kpi')
@cached(120)
def api_kpi():
    """
    Returns key metrics for a user: last peso, last pasos, all-time total points.
    Query params: user (required)
    """
    usuario = request.args.get('user', '').strip()
    if not usuario:
        return jsonify({'error': 'user param required'}), 400


    sheet = get_sheet(SHEET_DATOS)
    data  = sheet.get_all_records()
    rows  = [r for r in data if r.get('Usuario') == usuario]


    def get_hab(r):
        return (r.get('Hábito') or r.get('Habito') or '').lower()

    def get_valor(r):
        return r.get('Valor (L)') or r.get('Valor')

    from datetime import date as _date
    today_str = _date.today().strftime('%Y-%m-%d')

    peso_entries  = [(r.get('Fecha'), get_valor(r)) for r in rows if get_hab(r) == 'peso']
    pasos_entries = [(r.get('Fecha'), get_valor(r)) for r in rows if get_hab(r) == 'pasos']
    pasos_hoy     = [(f, v) for f, v in pasos_entries if str(f)[:10] == today_str]

    last_peso  = sorted(peso_entries,  key=lambda x: x[0])[-1][1] if peso_entries  else None
    last_pasos = sorted(pasos_hoy,     key=lambda x: x[0])[-1][1] if pasos_hoy     else None

    peso_hist = []
    for _, v in sorted(peso_entries, key=lambda x: x[0])[-14:]:
        try:
            if v not in ('', None): peso_hist.append(float(v))
        except (ValueError, TypeError):
            pass

    total_points = 0
    for r in rows:
        try:
            p = r.get('Puntos')
            if p not in ('', None): total_points += float(p)
        except (ValueError, TypeError):
            pass

    resp = jsonify({
        'usuario':       usuario,
        'peso':          float(last_peso)  if last_peso  not in (None, '') else None,
        'peso_historia': peso_hist,
        'pasos':         int(float(last_pasos)) if last_pasos not in (None, '') else None,
        'puntos_total':  round(total_points),
    })
    return resp
