-- Tras 001-005 y la creación privada del bucket mediante la API de Storage.
BEGIN;
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM storage.buckets WHERE id = 'fitquest-media'
        -- El panel convierte 200 KB en 200 KiB. La aplicación genera hasta 200000 bytes.
        AND NOT public AND file_size_limit IN (200000, 204800)
        AND allowed_mime_types = ARRAY['image/webp']::text[]) THEN
        RAISE EXCEPTION 'Verificar el bucket privado y sus límites';
    END IF;
    IF EXISTS (SELECT FROM pg_policies WHERE schemaname='storage' AND tablename='objects') THEN
        RAISE EXCEPTION 'Revisar políticas previas de Storage';
    END IF;
END $$;

CREATE FUNCTION fitquest.media_owner() RETURNS text LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog AS $$
    SELECT id::text FROM fitquest.profiles WHERE id=auth.uid() AND active
$$;
REVOKE ALL ON FUNCTION fitquest.media_owner() FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION fitquest.media_owner() TO authenticated;

CREATE POLICY fq_media_read ON storage.objects FOR SELECT TO authenticated
USING (bucket_id='fitquest-media' AND split_part(name,'/',1)=(SELECT fitquest.media_owner()));
CREATE POLICY fq_media_create ON storage.objects FOR INSERT TO authenticated
WITH CHECK (bucket_id='fitquest-media'
    AND split_part(name,'/',1)=(SELECT fitquest.media_owner())
    AND name ~ '^[a-f0-9-]+/[0-9]{4}-[0-9]{2}-[0-9]{2}[.]webp$');

CREATE FUNCTION fitquest.storage_bytes() RETURNS bigint LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog AS $$
    SELECT CASE WHEN EXISTS (
        SELECT FROM fitquest.profiles
        WHERE id=nullif(current_setting('fitquest.uid',true),'')::uuid AND active AND role='admin'
    ) THEN (SELECT coalesce(sum((metadata->>'size')::bigint),0)::bigint FROM storage.objects) END
$$;
REVOKE ALL ON FUNCTION fitquest.storage_bytes() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION fitquest.storage_bytes() TO fq_app;
COMMIT;
