-- Ejecutar solo en fitquest-dev, después de crear las cuatro cuentas de prueba.
-- Un único bloque atómico. No modifica Auth ni sobreescribe perfiles existentes.
DO $$
DECLARE
    item record;
    account_id uuid;
BEGIN
    IF (SELECT count(*) FROM auth.users) <> 4 THEN
        RAISE EXCEPTION 'Se esperaban exactamente cuatro cuentas de prueba. Revisa el proyecto.';
    END IF;
    FOR item IN SELECT * FROM (VALUES
        ('admin@fitquest.example', 'Admin Demo', 'admin'),
        ('demo1@fitquest.example', 'Demo 1', 'participant'),
        ('demo2@fitquest.example', 'Demo 2', 'participant'),
        ('demo3@fitquest.example', 'Demo 3', 'participant')
    ) AS expected(email, label, app_role)
    LOOP
        SELECT id INTO STRICT account_id FROM auth.users WHERE lower(email) = item.email;
        INSERT INTO fitquest.profiles(id, display_name, role)
        VALUES (account_id, item.label, item.app_role)
        ON CONFLICT (id) DO NOTHING;
        IF NOT EXISTS (
            SELECT FROM fitquest.profiles
            WHERE id = account_id AND display_name = item.label AND role = item.app_role AND active
        ) THEN
            RAISE EXCEPTION 'Perfil previo diferente o inactivo. Revisa %.', item.label;
        END IF;
    END LOOP;
EXCEPTION WHEN no_data_found OR too_many_rows THEN
    RAISE EXCEPTION 'Los correos no coinciden con las cuatro cuentas ficticias esperadas.';
END $$;

SELECT display_name AS nombre, role AS rol, active AS activo
FROM fitquest.profiles ORDER BY display_name;
