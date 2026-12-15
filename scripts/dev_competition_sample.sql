-- Exclusivo del laboratorio y fitquest-dev. No otorga puntos ni sustituye tableros.
DO $sample$
BEGIN
    IF (SELECT count(*) FROM auth.users) <> 4 OR
       (SELECT count(DISTINCT lower(email)) FROM auth.users
        WHERE lower(email) IN ('admin@fitquest.example','demo1@fitquest.example',
                               'demo2@fitquest.example','demo3@fitquest.example')) <> 4 THEN
        RAISE EXCEPTION 'Se requieren las cuatro cuentas ficticias';
    END IF;
    INSERT INTO fitquest.achievements(code,title,rules,points)
    VALUES ('demo-walk','Paso a paso','{"tipo":"valor diario","criterio":"pasos","valor_req":12350,"descripcion":"Registra 12 350 pasos en un día de ensayo"}',5)
    ON CONFLICT DO NOTHING;
    INSERT INTO fitquest.bingo_cells(instance_id,position,condition)
    SELECT i.id,x.n-1,jsonb_build_object('title',x.title)
    FROM fitquest.challenge_instances i JOIN fitquest.bingo_boards b ON b.instance_id=i.id
    CROSS JOIN unnest(ARRAY['Caminar','Estirar','Leer','Meditar','Preparar fruta','Bailar',
        'Dar un paseo','Ordenar','Planear menú','Respirar','Subir escaleras','Escribir',
        'Probar receta','Hacer una pausa','Salir al parque','Planear semana']) WITH ORDINALITY x(title,n)
    WHERE i.challenge_code='demo-bingo' AND i.ends_at>=now()
      AND NOT EXISTS (SELECT FROM fitquest.bingo_cells c WHERE c.instance_id=i.id);
END
$sample$;
