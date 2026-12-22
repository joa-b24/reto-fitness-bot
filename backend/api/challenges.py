import logging

from flask import Blueprint, current_app, g, jsonify, request

from config import SHEET_DATOS
from .common import cached, get_sheet, unavailable
from backend.services.achievements import check_logros, _get_hab, _get_fecha, _get_valor_num

logger = logging.getLogger(__name__)
bp = Blueprint("challenges", __name__)


@bp.route('/api/retos-debug')
def api_retos_debug():
    """Muestra filas raw de RetosHistóricos para diagnóstico."""
    from datetime import datetime
    try:
        sheet = get_sheet('RetosHistóricos')
        rows  = sheet.get_all_records()
        today = datetime.now().strftime('%Y-%m-%d')
        out   = []
        for idx, r in enumerate(rows):
            tipo      = (r.get('Tipo de reto') or r.get('Tipo') or '').strip()
            fecha_raw = r.get('Fecha fin válida') or ''
            fecha_str = str(fecha_raw).lstrip("'").strip()
            try:
                parsed = datetime.strptime(fecha_str[:10], '%Y-%m-%d').strftime('%Y-%m-%d')
                activo = parsed >= today
            except Exception as e:
                parsed = f'ERROR: {e}'
                activo = False
            out.append({'idx': idx, 'tipo': tipo, 'fecha_raw': fecha_raw,
                        'fecha_str': fecha_str, 'parsed': parsed, 'activo': activo})
        return jsonify({'today': today, 'rows': out})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@bp.route('/api/retos')
@cached(60)
def api_retos():
    """Retorna retos activos (fecha_fin >= hoy), ordenados por caducidad próxima, sin bingo.
    Si se pasa ?user=X, incluye campo 'completado' por usuario en la ventana activa."""
    from datetime import datetime, timedelta
    usuario  = request.args.get('user', '').strip()
    try:
        sheet = get_sheet('RetosHistóricos')
        rows = sheet.get_all_records()

        # Completions lookup: {(tipo_lower, reto_id_lower) → set of fechas}
        completions = {}
        if usuario:
            sheet_datos = get_sheet(SHEET_DATOS)
            datos = sheet_datos.get_all_records()
            for d in datos:
                if d.get('Usuario') != usuario:
                    continue
                hab   = str(d.get('Hábito') or d.get('Habito') or '').strip().lower()
                fecha = str(d.get('Fecha') or '').strip()[:10]
                if not fecha:
                    continue
                # hab tiene formato "semanal (r001)" o "mini (r001)"
                completions.setdefault(hab, set()).add(fecha)

        retos = []

        for idx, r in enumerate(rows):
            tipo = (r.get('Tipo de reto') or r.get('Tipo') or r.get('tipo') or '').strip()
            if 'bingo' in tipo.lower():
                continue

            fecha_fin_raw = (
                r.get('Fecha fin válida') or
                r.get('Fecha Fin Válida') or
                r.get('Fecha fin') or
                r.get('Fecha Fin') or
                r.get('fecha_fin') or ''
            )
            fecha_fin = str(fecha_fin_raw).lstrip("'").strip()

            if not fecha_fin or fecha_fin in ('None', '') or len(fecha_fin) < 10:
                continue

            try:
                fecha_fin_date = datetime.strptime(fecha_fin, '%Y-%m-%d %H:%M:%S')
                ahora = datetime.now()

                diferencia = fecha_fin_date - ahora

                if diferencia.total_seconds() <= 0:
                    continue

                total_segundos = int(diferencia.total_seconds())

                if total_segundos < 24 * 60 * 60:
                    horas = total_segundos // 3600
                    minutos = (total_segundos % 3600) // 60

                    if horas > 0:
                        dias_restantes = f'{horas}h'
                    else:
                        dias_restantes = f'{minutos}m'
                else:
                    dias_restantes = f'{total_segundos // (24 * 60 * 60)}d'

            except ValueError as ve:
                logger.info(f'  Fila {idx}: fecha inválida "{fecha_fin}": {ve}')
                continue

            descripcion = (
                r.get('Descripción') or r.get('Descripcion') or
                r.get('Reto') or r.get('reto') or ''
            )
            puntos   = r.get('Puntos asignables') or r.get('Puntos') or 0
            reto_id  = r.get('ID reto') or r.get('ID') or r.get('id') or ''

            # Detectar si el usuario completó este reto en la ventana activa
            completado = False
            if usuario and reto_id:
                window_days   = 7 if 'semanal' in tipo.lower() else 2
                fecha_inicio  = (fecha_fin_date - timedelta(days=window_days)).strftime('%Y-%m-%d')
                pattern       = f"{tipo.lower()} ({reto_id.lower()})"
                fechas_comp   = completions.get(pattern, set())
                completado    = any(fecha_inicio <= f <= fecha_fin[:10] for f in fechas_comp)

            retos.append({
                'id':             reto_id,
                'tipo':           tipo,
                'descripcion':    descripcion,
                'fecha_fin':      fecha_fin[:10],
                'puntos':         puntos,
                'dias_restantes': dias_restantes,
                'icono':          r.get('Ícono') or r.get('Icono') or r.get('Emoji') or 'target',
                'completado':     completado,
            })

        retos.sort(key=lambda x: (x['completado'], x.get('dias_restantes', 999)))
        logger.info(f'api_retos: retornando {len(retos)} retos activos')
        resp = jsonify(retos)
        return resp
    except Exception as e:
        logger.error(f'api_retos: {e}', exc_info=True)
        return unavailable()


@bp.route('/api/logros')
@cached(300)
def api_logros():
    """
    Returns the logros catalog from the 'Logros' sheet.
    Supports both old schema (Título/Descripción) and new schema (ID/Nombre/Tipo/Criterio).
    """
    try:
        sheet = get_sheet('Logros')
        rows  = sheet.get_all_records()
        result = []
        for r in rows:
            result.append({
                'id':          r.get('ID') or '',
                'titulo':      r.get('Nombre') or r.get('Título') or r.get('Titulo') or '',
                'descripcion': r.get('Descripción') or r.get('Descripcion') or '',
                'icono':       r.get('Ícono') or r.get('Icono') or 'award',
                'color':       r.get('Color') or '',
                'categoria':   r.get('Categoría') or r.get('Categoria') or '',
                'tipo':        r.get('Tipo') or '',
                'criterio':    r.get('Criterio') or '',
                'valor_req':   r.get('Valor requerido') or 0,
                'puntos':      r.get('Puntos extra') or r.get('Puntos') or '',
            })
        resp = jsonify(result)
        return resp
    except Exception as e:
        logger.warning(f'api_logros: {e}')
        return unavailable()


def schedule_check(usuario):
    app = current_app._get_current_object()

    def run():
        with app.app_context():
            _run_check_logros_bg(usuario)

    app.extensions["worker"](target=run, args=(), daemon=True).start()


def _run_check_logros_bg(usuario):
    """Run logro check in a background thread and write new completions to LogrosUsuario."""
    from datetime import datetime
    try:
        sheet_datos = get_sheet(SHEET_DATOS)
        datos = sheet_datos.get_all_records()

        sheet_logros = get_sheet('Logros')
        catalog_rows = sheet_logros.get_all_records()
        catalog = [{
            'id':        r.get('ID') or '',
            'tipo':      r.get('Tipo') or '',
            'criterio':  r.get('Criterio') or '',
            'valor_req': r.get('Valor requerido') or 0,
        } for r in catalog_rows]

        sheet_lu = get_sheet('LogrosUsuario')
        try:
            lu_rows    = sheet_lu.get_all_records()
            earned_ids = {row.get('LogroID') for row in lu_rows if row.get('Usuario') == usuario}
        except Exception:
            earned_ids = set()

        all_earned = check_logros(usuario, datos, catalog)
        new_earned = [lid for lid in all_earned if lid not in earned_ids]

        today = datetime.now().strftime('%Y-%m-%d')
        for lid in new_earned:
            sheet_lu.append_row([usuario, lid, today])

        current_app.extensions["response_cache"].clear()
    except Exception as e:
        logger.error(f'_run_check_logros_bg: {e}', exc_info=True)


@bp.route('/api/check-logros', methods=['POST'])
def api_check_logros():
    """Manually trigger logro detection for a user."""
    usuario = (request.args.get('user') or (request.get_json(silent=True) or {}).get('user', '')).strip()
    if not usuario:
        return jsonify({'error': 'user param required'}), 400
    schedule_check(usuario)
    return jsonify({'status': 'checking', 'user': usuario})


@bp.route('/api/logros-usuario')
@cached(120)
def api_logros_usuario():
    """Returns full logros catalog with completion status for a user."""
    usuario = request.args.get('user', '').strip()
    if not usuario:
        return jsonify({'error': 'user param required'}), 400

    try:
        sheet_logros = get_sheet('Logros')
        catalog = sheet_logros.get_all_records()

        sheet_lu = get_sheet('LogrosUsuario')
        try:
            lu_rows = sheet_lu.get_all_records()
            user_completions = {
                row.get('LogroID'): row.get('Fecha', '')
                for row in lu_rows if row.get('Usuario') == usuario
            }
        except Exception:
            g.partial_read = True
            user_completions = {}

        result = []
        for r in catalog:
            lid = str(r.get('ID') or '').strip()
            result.append({
                'id':               lid,
                'titulo':           r.get('Nombre') or r.get('Título') or r.get('Titulo') or '',
                'descripcion':      r.get('Descripción') or r.get('Descripcion') or '',
                'categoria':        r.get('Categoría') or r.get('Categoria') or '',
                'tipo':             r.get('Tipo') or '',
                'criterio':         r.get('Criterio') or '',
                'valor_req':        r.get('Valor requerido') or 0,
                'puntos':           r.get('Puntos extra') or r.get('Puntos') or 0,
                'icono':            r.get('Ícono') or r.get('Icono') or 'award',
                'color':            r.get('Color') or '',
                'completado':       lid in user_completions,
                'fecha_completado': user_completions.get(lid, ''),
            })

        resp = jsonify(result)
        return resp
    except Exception as e:
        logger.warning(f'api_logros_usuario: {e}')
        return unavailable()


HARD75_HABITOS = {'sesiones', 'sesion_exterior', 'agua', 'calorias', 'proteina', 'sin_azucar', 'lectura', 'foto'}

@bp.route('/api/hard75')
@cached(60)
def api_hard75():
    """
    Returns raw daily values for the 75 Hard sub-challenge; rules and streak are
    evaluated in the frontend (lib/hard75.js).
    Query: user (required), start (YYYY-MM-DD, optional)
    Returns: {today, hour, days: {fecha: {habito: valor}}} — today/hour in Mexico time.
    When a habit has several rows for the same day, the highest value wins.
    """
    from datetime import datetime
    import pytz
    usuario = request.args.get('user', '').strip()
    start   = request.args.get('start', '').strip()
    if not usuario:
        return jsonify({'error': 'user param required'}), 400

    try:
        result = {}
        records = request.environ.get("fq.records")
        if records and current_app.config.get("DEV_FEATURES"):
            if records.db.execute("SELECT has_table_privilege('fitquest.hard75_settings','SELECT')").fetchone()[0]:
                row = records.db.execute("""SELECT active,starts_on,rules FROM fitquest.hard75_settings
                    WHERE profile_id=%s""", (records.uid,)).fetchone()
                if current_app.config.get("FQ_DIRECTORY") and (not row or not row[0]):
                    now = datetime.now(pytz.timezone('America/Mexico_City'))
                    cfg=dict(activo=False,inicio=row[1].isoformat() if row else None)
                    bounds=records.db.execute("""SELECT upper(energy),lower(protein) FROM fitquest.nutrition_targets
                        WHERE profile_id=%s AND validity @> %s::date LIMIT 1""",(records.uid,now.date())).fetchone()
                    for i,key in enumerate(("calorias","proteina")):
                        default=float(bounds[i]) if bounds and bounds[i] is not None else None
                        cfg[key]=row[2].get(key,default) if row else default
                    return jsonify(config=cfg,today=now.date().isoformat(),hour=now.hour,days={})
                if row:
                    start = row[1].isoformat()
                    allowed = ("aguaMin","lecturaMin","graciaHora","calorias","proteina")
                    result["config"] = dict(activo=row[0],inicio=start,
                        **{k:row[2][k] for k in allowed if k in row[2]})
        days = {}
        for r in get_sheet(SHEET_DATOS).get_all_records():
            if r.get('Usuario') != usuario:
                continue
            hab   = _get_hab(r)
            fecha = _get_fecha(r)
            if hab not in HARD75_HABITOS or len(fecha) != 10 or (start and fecha < start):
                continue
            day = days.setdefault(fecha, {})
            day[hab] = max(day.get(hab, 0), _get_valor_num(r))

        # An uploaded progress photo counts as the photo task for that day
        try:
            for r in get_sheet('Fotos').get_all_records():
                fecha = str(r.get('Fecha') or '')[:10]
                if r.get('Usuario') != usuario or (r.get('Tipo') or 'progreso') != 'progreso':
                    continue
                if len(fecha) != 10 or (start and fecha < start):
                    continue
                days.setdefault(fecha, {})['foto'] = 1
        except Exception:
            g.partial_read = True
            logger.warning('No se pudieron consultar fotos para 75 Hard')

        ahora = datetime.now(pytz.timezone('America/Mexico_City'))
        resp = jsonify({**result, 'today': ahora.strftime('%Y-%m-%d'), 'hour': ahora.hour, 'days': days})
        return resp
    except Exception as e:
        logger.error(f'api_hard75: {e}', exc_info=True)
        return jsonify({'error': str(e)}), 500
