-- Ejemplo privado de demo1. No afecta ejecuciones ni puntos.
DO $$
DECLARE
    owner_id uuid;
    plan uuid;
    monday date := date_trunc('week',now() AT TIME ZONE 'America/Mexico_City')::date;
BEGIN
    SELECT p.id INTO STRICT owner_id FROM fitquest.profiles p JOIN auth.users u ON p.id=u.id
        WHERE u.email='demo1@fitquest.example' AND p.active;
    IF EXISTS (SELECT FROM fitquest.training_plans WHERE profile_id=owner_id) THEN
        RAISE EXCEPTION 'Ya hay un plan';
    END IF;
    INSERT INTO fitquest.training_plans(profile_id,name) VALUES(owner_id,'Entrenamiento') RETURNING id INTO plan;
    INSERT INTO fitquest.training_phases(profile_id,plan_id,position,title,starts_on,ends_on) VALUES
        (owner_id,plan,1,'Adaptación',monday-21,monday-8),
        (owner_id,plan,2,'Fuerza y resistencia',monday-7,monday+13),
        (owner_id,plan,3,'Consolidación',monday+14,monday+27);
    INSERT INTO fitquest.planned_sessions(profile_id,phase_id,day,activity,minutes,start_time,details)
    SELECT owner_id,f.id,monday+d,sport,duration,hour::time,
           jsonb_build_object('title',title_text,'tags',tags,'description',descr,'sample',true)
    FROM (VALUES
        (-10,'caminar',30,'08:00','Paseo por el parque','Base, Exterior','Circuito corto por el parque.'),
        (-4,'natacion',35,'17:00','Técnica en piscina','Técnica','Sesión de piscina cubierta.'),
        (0,'correr',35,'07:00','Rodaje suave','Base, Exterior','Recorrido por el circuito del parque.'),
        (0,'movilidad',15,'19:00','Movilidad de cadera','Movilidad','Sesión breve en casa.'),
        (1,'fuerza',50,'18:30','Tren superior','Fuerza, Gimnasio','Trabajo de espalda y hombros.'),
        (3,'bicicleta',45,'07:30','Ruta en bici','Cardio','Ruta por la ciclovía.'),
        (4,'fuerza',40,'18:30','Tren inferior','Fuerza','Trabajo de piernas en gimnasio.'),
        (5,'tenis',60,'09:00','Partido de dobles','Exterior','Encuentro en pista.'),
        (8,'natacion',40,'08:00','Resistencia en piscina','Cardio','Sesión en piscina cubierta.'),
        (15,'caminar',45,'08:00','Caminata larga','Exterior','Ruta de fin de fase.')
    ) AS samples(d,sport,duration,hour,title_text,tags,descr)
    JOIN fitquest.training_phases f ON f.profile_id=owner_id AND f.plan_id=plan AND monday+d BETWEEN f.starts_on AND f.ends_on;
END $$;
