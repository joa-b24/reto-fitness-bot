-- Simulación de Storage, exclusivamente en el clúster desechable.
CREATE SCHEMA storage;
CREATE TABLE storage.buckets(id text PRIMARY KEY, public boolean, file_size_limit bigint, allowed_mime_types text[]);
CREATE TABLE storage.objects(bucket_id text, name text, version text DEFAULT NULL, metadata jsonb, PRIMARY KEY(bucket_id,name));
INSERT INTO storage.buckets VALUES ('fitquest-media',false,200000,ARRAY['image/webp']);
ALTER TABLE storage.objects ENABLE ROW LEVEL SECURITY;
GRANT USAGE ON SCHEMA storage TO authenticated;
GRANT SELECT, INSERT ON storage.objects TO authenticated;
