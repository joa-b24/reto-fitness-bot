"""Controles independientes de vigencia, penalizaciones y continuidad histórica."""
from collections import defaultdict
from datetime import date

from scripts.history_rehearsal import parse_date, number
from decimal import Decimal
from backend.repositories.dev_postgres import Records
from backend.services.scoring import evaluate


def streak(days):
    current = longest = 0
    previous = None
    for day, passed in sorted(days):
        if previous and (day-previous).days != 1:
            current = 0
        current = current+1 if passed else 0
        longest = max(longest,current)
        previous = day
    return current,longest


def consecutive_entries(values):
    # La hoja Rachas ordenaba las capturas y omitía días vacíos.
    seq = "".join("1" if passed else "0" for passed in values)
    return (len(seq)-len(seq.rstrip("1")), max(map(len,seq.split("0"))),
            len(seq)-len(seq.rstrip("0")), max(map(len,seq.split("1"))))


def audit(db,tabs,accounts,facts,history):
    expected = defaultdict(list)
    for f in facts:
        if f.kind=="habit" and f.met is not None:
            expected[f.owner,f.code].append((f.day,f.met))
    observed = defaultdict(list)
    for uid,code,day,passed in db.execute("""SELECT profile_id,habit,day,met FROM fitquest.habit_entries
                                            WHERE met IS NOT NULL ORDER BY day"""):
        observed[uid,code].append((day,passed))
    if {k:sorted(v) for k,v in expected.items()} != dict(observed):
        raise ValueError("Días de rachas inconsistentes")
    legacy = tabs.get("Rachas",[])
    raw = defaultdict(list)
    for who,day,habit,_,passed,_ in sorted(history["Datos"],key=lambda row:parse_date(row[1])):
        if passed!="":
            raw[accounts[who],habit.strip().lower()].append(bool(int(passed)))
    changed = calendar = negative = 0
    for row in legacy:
        key = accounts[row["Usuario"]],row["Hábito"].strip().lower()
        original = consecutive_entries(raw[key])
        if original[:2] != (int(row["Racha Actual"] or 0),int(row["Mejor Racha"] or 0)):
            raise ValueError("No se pudo reproducir la racha de origen")
        if original[3] != int(row["Peor Racha Negativa"] or 0):
            raise ValueError("No se pudo reproducir el máximo negativo")
        prefix = history["Datos"][:row.get("_negative_limit")]
        window = consecutive_entries(int(r[4]) for r in sorted(prefix,key=lambda r:parse_date(r[1]))
                                     if (accounts[r[0]],r[2].strip().lower())==key and r[4]!="")
        if window[2]!=int(row["Racha Negativa"] or 0):
            raise ValueError("No se pudo reproducir la racha negativa original")
        negative += original[2]!=window[2]
        entries = observed.get(key,[])
        latest = consecutive_entries(passed for _,passed in entries)
        changed += latest[:2]!=original[:2]
        calendar += streak(entries)!=latest[:2]
    print("Rachas positivas de origen verificadas",len(legacy),"· cambios por última captura",changed,
          "· diferencias adicionales por días sin registro",calendar)
    print("Cambios negativos al ampliar el rango antiguo",negative)
    rules = {}
    for alias,uid in accounts.items():
        rec = Records(db,uid,alias)
        for day in (date(2026,12,31), date(2027,1,1)):
            rules[uid,day.year] = {row["Hábito"].lower():row for row in rec.targets(day)}
    for row in tabs.get("Metas",[]):
        uid = accounts[row["Usuario"]]
        target = float(row["Meta"])
        step = float(row["PenaltyUnit"] or 1)
        probes = [target,target-step,target+step,target-2*step,target+2*step]
        if row["Antimeta"]!="":
            probes.extend([float(row["Antimeta"])-1,float(row["Antimeta"])+1])
        for year in (2026,2027):
            candidate = rules[uid,year][row["Hábito"].strip().lower()]
            if any(evaluate(candidate,x)!=evaluate(row,x) for x in probes):
                raise ValueError("Diferencias al evaluar metas")
    print("Metas verificadas a ambos lados del cambio de año",len(tabs.get("Metas",[])))


def check_totals(db, tables, accounts, facts):
    source_totals = defaultdict(Decimal)
    for who, _, _, _, _, score in tables["Datos"]:
        source_totals[accounts[who]] += number(score) if score != "" else 0
    ranking = {accounts[row[0]]: number(row[1]) for row in tables["LeaderboardTotal"]}
    if len(ranking) != len(tables["LeaderboardTotal"]) or source_totals != ranking:
        raise ValueError("El ranking y el diario de origen no coinciden")
    actual = dict(db.execute("""SELECT d.profile_id,coalesce(sum(e.points),0)
          FROM fitquest.daily_logs d LEFT JOIN fitquest.point_events e
          ON e.profile_id=d.profile_id AND e.day=d.day GROUP BY d.profile_id"""))
    matches = sum(actual.get(key) == value for key,value in ranking.items())
    order_changed = any((actual.get(a,0) > actual.get(b,0)) != (ranking[a] > ranking[b])
                        for a in ranking for b in ranking)
    for f in facts:
        ranking[f.owner] -= sum(points or 0 for _, _, points in f.previous)
    print("Coincidencias con 1.0", matches, "de", len(ranking), "· cambio de orden", order_changed,
          "· diferencias sin justificar", sum(actual.get(key) != value for key,value in ranking.items()))
    return actual == ranking
