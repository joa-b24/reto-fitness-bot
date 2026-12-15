"""Criterios semanales compartidos por Sheets y el motor de competición."""

def _meta(habito, metas_usuario):
    for m in metas_usuario:
        if m.get("Hábito", "").lower() == habito.lower():
            try:
                return float(m["Meta"])
            except (ValueError, TypeError):
                return None
    return None


def _vals(habito, datos_semana):
    return [
        float(r["Valor"]) for r in datos_semana
        if r.get("Hábito", "").lower() == habito.lower()
        and r.get("Valor") not in ("", None)
    ]


def _dias_cumplido(habito, datos_semana):
    return len({
        r["Fecha"] for r in datos_semana
        if r.get("Hábito", "").lower() == habito.lower()
        and r.get("Cumplido") == 1
    })


def evaluar_reto_semanal_criterio(reto_id, datos_semana, metas_usuario):
    """Devuelve True si el usuario cumplió las condiciones del reto semanal."""
    rid = reto_id.upper()

    if rid == "RS01":
        # agua cumplida 7 días (racha completa)
        return _dias_cumplido("agua", datos_semana) >= 7

    elif rid == "RS02":
        # pasos: suma semanal >= meta_diaria * 10
        m = _meta("pasos", metas_usuario)
        if m is None:
            return False
        return sum(_vals("pasos", datos_semana)) >= m * 10

    elif rid == "RS03":
        # ejercicio: suma semanal >= meta_diaria * 7 * 1.5
        m = _meta("ejercicio", metas_usuario)
        if m is None:
            return False
        return sum(_vals("ejercicio", datos_semana)) >= m * 7 * 1.5

    elif rid == "RS04":
        # sueño >= 8h al menos 6 noches
        return len([v for v in _vals("sueño", datos_semana) if v >= 8]) >= 6

    elif rid == "RS05":
        # calorías cumplidas al menos 5 días
        return _dias_cumplido("calorias", datos_semana) >= 5

    elif rid == "RS06":
        # celular: promedio semanal <= 2.5h
        v = _vals("celular", datos_semana)
        if not v:
            return False
        return (sum(v) / len(v)) <= 2.5

    elif rid == "RS07":
        # duolingo: suma >= 500 XP
        return sum(_vals("duolingo", datos_semana)) >= 500

    elif rid == "RS08":
        # lectura: suma >= 5h (300 min)
        return sum(_vals("lectura", datos_semana)) >= 300

    elif rid == "RS09":
        # semana perfecta: los 7 días con TODOS los hábitos cumplidos
        habitos_base = {
            m["Hábito"].lower() for m in metas_usuario
            if m.get("Hábito") and m["Hábito"] not in ["Peso", "Cintura"]
        }
        fechas = {r["Fecha"] for r in datos_semana}
        perfectos = 0
        for fecha in fechas:
            dia = [r for r in datos_semana if r["Fecha"] == fecha]
            cumplidos_dia = {r["Hábito"].lower() for r in dia if r.get("Cumplido") == 1}
            if habitos_base and habitos_base.issubset(cumplidos_dia):
                perfectos += 1
        return perfectos >= 7

    elif rid == "RS10":
        # pasos + agua + ejercicio cumplidos el mismo día, al menos 3 días
        fechas = {r["Fecha"] for r in datos_semana}
        combo = 0
        for fecha in fechas:
            dia = [r for r in datos_semana if r["Fecha"] == fecha]
            cumplidos_dia = {r["Hábito"].lower() for r in dia if r.get("Cumplido") == 1}
            if {"pasos", "agua", "ejercicio"}.issubset(cumplidos_dia):
                combo += 1
        return combo >= 3

    elif rid == "RS11":
        # ejercicio: al menos un día con valor >= meta * 2
        m = _meta("ejercicio", metas_usuario)
        if m is None:
            return False
        return any(v >= m * 2 for v in _vals("ejercicio", datos_semana))

    elif rid == "RS15":
        # registrar todos los hábitos cada día durante 7 días
        habitos_base = {
            m["Hábito"].lower() for m in metas_usuario
            if m.get("Hábito") and m["Hábito"] not in ["Peso", "Cintura"]
        }
        fechas = {r["Fecha"] for r in datos_semana}
        if len(fechas) < 7:
            return False
        for fecha in fechas:
            dia = {r["Hábito"].lower() for r in datos_semana if r["Fecha"] == fecha}
            if not habitos_base.issubset(dia):
                return False
        return True

    return False
