"""Parámetros compartidos de conexión a la única base remota de ensayo."""
import re
import psycopg

from .supabase_dev import dev_host


def diagnosis(error):
    # Nunca devolver el mensaje original, que puede contener datos de conexión.
    msg = str(error).lower()
    for fragments, advice in (
        (("could not translate", "getaddrinfo", "name resolution", "resolve host"),
         "DNS. Comprueba el host de Session pooler en Connect."),
        (("root certificate file", "could not read root", "sslrootcert"),
         "CA. Comprueba la ruta al certificado y que el archivo sea legible."),
        (("certificate", "ssl error", "tls handshake"),
         "TLS. No se pudo validar la conexión segura. Comprueba el host y la CA."),
        (("tenant or user not found", "tenant not found"),
         "Pooler. Comprueba el host y la región de fitquest-dev y que el proyecto esté activo."),
        (("password authentication failed", "authentication failed", "wrong password", "sasl authentication"),
         "Autenticación rechazada. Revisa la contraseña del rol indicado."),
        (("timeout", "timed out", "tiempo de espera"),
         "Tiempo agotado. Comprueba que el proyecto esté activo y el puerto 5432 sea accesible."),
        (("refused", "unreachable", "network is down", "rechazó"),
         "Red. No se pudo conectar al host por el puerto 5432."),
        (("server closed", "connection reset", "eof detected"),
         "Conexión interrumpida por el servidor o la red."),
    ):
        if any(fragment in msg for fragment in fragments):
            return advice
    return "Diagnóstico pendiente. Comunica únicamente la fase y el código."


def connect_dev(opts, password):
    try:
        return psycopg.connect(**opts, password=password)
    except psycopg.OperationalError as error:
        if (opts["sslrootcert"] != "system" or not opts["host"].endswith(".pooler.supabase.com")
                or "certificate verify failed" not in str(error).lower()):
            raise
        # El paquete binario de libpq puede no encontrar las CA del sistema en Windows.
        try:
            import certifi
        except ImportError:
            raise error from None
        print("Reintentando TLS con las autoridades públicas de certifi y verificación completa.")
        return psycopg.connect(**{**opts, "sslrootcert": certifi.where()}, password=password)


def connection_options(ref):
    direct_host = "db." + dev_host(ref)
    host = input("Host de Session pooler o directo de desarrollo: ").strip().lower()
    if host != direct_host and not re.fullmatch(r"aws-\d+-[a-z0-9-]+\.pooler\.supabase\.com", host):
        raise ValueError()
    ca = input("Ruta al certificado CA de Supabase (Enter para CA del sistema): ").strip().strip('"')
    return dict(host=host, port=5432, dbname="postgres",
                user="fq_dev_app" if host == direct_host else "fq_dev_app." + ref,
                sslmode="verify-full", sslrootcert=ca or "system",
                connect_timeout=10, autocommit=True, prepare_threshold=None)
