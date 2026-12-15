"""Criterios del catálogo web de logros de FitQuest 1.0."""

def _get_hab(r):
    return (r.get('Hábito') or r.get('Habito') or '').lower().strip()

def _get_cumplido(r):
    c = r.get('Cumplido', 0)
    try:
        return int(float(str(c))) == 1
    except Exception:
        return False

def _get_fecha(r):
    return str(r.get('Fecha', ''))[:10]

def _get_valor_num(r):
    v = r.get('Valor (L)') or r.get('Valor') or 0
    try:
        return float(v)
    except Exception:
        return 0.0

def _max_racha(rows, habito):
    """Max consecutive-day streak where habit was cumplido (habito='cualquiera' = any habit)."""
    from datetime import datetime, timedelta
    if habito == 'cualquiera':
        # Streak across ALL habits: count each date where at least one hab was cumplido
        cumplido_dates = sorted({
            _get_fecha(r) for r in rows if _get_cumplido(r) and len(_get_fecha(r)) == 10
        })
    else:
        cumplido_dates = sorted({
            _get_fecha(r) for r in rows
            if _get_hab(r) == habito and _get_cumplido(r) and len(_get_fecha(r)) == 10
        })

    if not cumplido_dates:
        return 0

    max_streak = current = 1
    for i in range(1, len(cumplido_dates)):
        d_prev = datetime.strptime(cumplido_dates[i - 1], '%Y-%m-%d')
        d_curr = datetime.strptime(cumplido_dates[i], '%Y-%m-%d')
        if (d_curr - d_prev).days == 1:
            current += 1
            max_streak = max(max_streak, current)
        else:
            current = 1
    return max_streak


def check_logros(usuario, datos_rows, logros_catalog):
    """
    Evaluate logros catalog against user data.
    Returns list of logro IDs that the user has earned (regardless of prior state).
    """
    from datetime import datetime
    user_rows = [r for r in datos_rows if r.get('Usuario') == usuario]

    # date → {hab: cumplido_bool}
    date_habs = {}
    for r in user_rows:
        fecha = _get_fecha(r)
        hab   = _get_hab(r)
        if not fecha or not hab:
            continue
        date_habs.setdefault(fecha, {})[hab] = _get_cumplido(r)

    all_habs = sorted({_get_hab(r) for r in user_rows if _get_hab(r)})
    MIN_COVERAGE = max(1, int(len(all_habs) * 0.8))  # at least 80 % of habits logged that day

    earned_ids = []

    for logro in logros_catalog:
        lid       = str(logro.get('id') or logro.get('ID') or '').strip()
        tipo      = (logro.get('tipo') or logro.get('Tipo') or '').lower().strip()
        criterio  = (logro.get('criterio') or logro.get('Criterio') or '').lower().strip()
        try:
            valor_req = float(logro.get('valor_req') or logro.get('valor_requerido') or
                              logro.get('Valor requerido') or 0)
        except Exception:
            valor_req = 0

        if not lid or not tipo:
            continue

        met = False

        # ── Racha ────────────────────────────────────────────────────────
        if tipo == 'racha':
            met = _max_racha(user_rows, criterio) >= valor_req

        # ── Día completo ─────────────────────────────────────────────────
        elif tipo in ('día completo', 'dia completo'):
            for fecha, habs in date_habs.items():
                if len(habs) < MIN_COVERAGE:
                    continue
                if all(habs.get(h, False) for h in all_habs if h in habs):
                    met = True
                    break

        # ── Semana completa (7 consecutive days all habits cumplido) ─────
        elif tipo == 'semana completa':
            dates = sorted(date_habs.keys())
            i = 0
            while i < len(dates) and not met:
                window = [dates[i]]
                j = i + 1
                while j < len(dates):
                    try:
                        d_prev = datetime.strptime(window[-1], '%Y-%m-%d')
                        d_curr = datetime.strptime(dates[j], '%Y-%m-%d')
                    except ValueError:
                        break
                    if (d_curr - d_prev).days != 1:
                        break
                    window.append(dates[j])
                    j += 1
                if len(window) >= int(valor_req):
                    # Verify all days in the window have all habits cumplido
                    if all(
                        len(date_habs[d]) >= MIN_COVERAGE and
                        all(date_habs[d].get(h, False) for h in all_habs if h in date_habs[d])
                        for d in window[:int(valor_req)]
                    ):
                        met = True
                i += 1

        # ── Suma semanal ─────────────────────────────────────────────────
        elif tipo == 'suma semanal':
            week_sums = {}
            for r in user_rows:
                if criterio != 'todos' and _get_hab(r) != criterio:
                    continue
                fecha = _get_fecha(r)
                try:
                    iso_week = datetime.strptime(fecha, '%Y-%m-%d').strftime('%Y-W%W')
                except Exception:
                    continue
                week_sums[iso_week] = week_sums.get(iso_week, 0.0) + _get_valor_num(r)
            met = any(s >= valor_req for s in week_sums.values())

        # ── Acumulado ────────────────────────────────────────────────────
        elif tipo == 'acumulado':
            total = sum(
                _get_valor_num(r) for r in user_rows
                if criterio == 'todos' or _get_hab(r) == criterio
            )
            met = total >= valor_req

        # ── Valor diario ─────────────────────────────────────────────────
        elif tipo == 'valor diario':
            for r in user_rows:
                if criterio != 'todos' and _get_hab(r) != criterio:
                    continue
                if _get_valor_num(r) >= valor_req:
                    met = True
                    break

        # ── Porcentaje semanal ───────────────────────────────────────────
        elif tipo == 'porcentaje semanal':
            week_days = {}
            for fecha in date_habs:
                try:
                    iso_week = datetime.strptime(fecha, '%Y-%m-%d').strftime('%Y-W%W')
                except Exception:
                    continue
                week_days.setdefault(iso_week, []).append(fecha)
            for week, days in week_days.items():
                possible = len(days) * len(all_habs)
                if not possible:
                    continue
                cumplidos = sum(
                    1 for d in days for h in all_habs
                    if date_habs.get(d, {}).get(h, False)
                )
                if cumplidos / possible * 100 >= valor_req:
                    met = True
                    break

        # ── Reducción (peso o cintura bajados desde el primer registro) ─────
        elif tipo == 'reduccion':
            vals = sorted(
                [(r.get('Fecha', ''), _get_valor_num(r)) for r in user_rows
                 if _get_hab(r) == criterio and _get_valor_num(r) > 0],
                key=lambda x: x[0]
            )
            if len(vals) >= 2:
                reduccion = vals[0][1] - vals[-1][1]  # positivo = bajó
                met = reduccion >= valor_req

        # ── Peso meta alcanzado (valor <= valor_req) ──────────────────────
        elif tipo == 'peso_meta':
            met = any(
                _get_valor_num(r) <= valor_req
                for r in user_rows
                if _get_hab(r) == criterio and _get_valor_num(r) > 0
            )

        if met:
            earned_ids.append(lid)

    return earned_ids
