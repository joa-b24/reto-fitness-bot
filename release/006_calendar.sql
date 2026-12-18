-- Ejecutar una vez tras resolver los perfiles y revisar las fechas de alta.
INSERT INTO fitquest.seasons(name,starts_on,ends_on,status)
VALUES ('Archivo 2026','2026-01-01','2026-12-31','archived'),
       ('Temporada 2027','2027-01-01','2027-12-31','active');
INSERT INTO fitquest.competition_periods(season_id,position,label,starts_on,ends_on)
SELECT s.id,i, (ARRAY['Enero – febrero','Marzo – abril','Mayo – junio','Julio – agosto',
                       'Septiembre – octubre','Noviembre – diciembre'])[i],
       make_date(2027,i*2-1,1),make_date(2027,i*2,1)+interval '1 month - 1 day'
FROM fitquest.seasons s CROSS JOIN generate_series(1,6) i WHERE s.status='active';
INSERT INTO fitquest.season_participants(season_id,profile_id,joined_on)
SELECT s.id,p.id,s.starts_on FROM fitquest.seasons s CROSS JOIN fitquest.profiles p;

-- Franjas iniciales editables. Los objetivos se definen en la cuenta.
INSERT INTO fitquest.meal_slots(profile_id,label,scheduled_time)
SELECT p.id,t.label,t.hour::time FROM fitquest.profiles p CROSS JOIN (VALUES
    ('Desayuno','08:00'),('Colación','11:00'),('Comida','14:00'),
    ('Merienda','17:00'),('Cena','20:00')) t(label,hour);
