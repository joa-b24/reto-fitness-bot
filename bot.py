"""Entradas de Discord. Sin argumentos conserva el arranque combinado."""
import argparse
import logging

from config import discord_token

logger = logging.getLogger(__name__)


def create_bot():
    import discord
    from tasks import start_tasks

    intents = discord.Intents.default()
    intents.message_content = True
    bot = discord.Client(intents=intents)

    @bot.event
    async def on_ready():
        start_tasks(bot)
        logger.info("Discord conectado y tareas iniciadas")

    @bot.event
    async def on_message(message):
        await handle_message(bot, message)

    return bot


async def handle_message(bot, message):
    from habitos import registrar_habitos, registrar_mediciones
    from retos import publicar_reto_semanal, publicar_mini_reto, publicar_bingo, validar_reto
    from leaderboard import get_ranking, fin_semana
    from ajustes import sugerir_ajustes, subir_meta
    from estadisticas import mensaje_estadistica, resumen_semanal
    from logros import revisar_logros

    if message.author == bot.user:
        return

    usuario = message.author.name
    content = message.content.lower()

    # registro de mediciones (peso, cintura - sin puntos)
    if any(m in content for m in ["peso:", "cintura:"]):
        respuestas = registrar_mediciones(message, usuario)
        if respuestas:
            await message.channel.send("\n".join(respuestas))
        return

    # registro de hábitos
    if any(h in content for h in [
            "agua:", "pasos:", "ejercicio:", "calorias:", "sueño:",
            "duolingo:", "lectura:", "celular:", "dientes:", "ducha:"
    ]):
        respuestas = registrar_habitos(message, usuario)
        if respuestas:
            await message.channel.send("\n".join(respuestas))
        return

    if content.startswith("!ranking"):
        msg = get_ranking("semanal")
        await message.channel.send(msg)
        return

    if content.startswith("!total_ranking"): 
        msg = get_ranking("total")
        await message.channel.send(msg)
        return

    if content.startswith("!finsemana"): # AUN NO AUTOMATIZADO
        msg = fin_semana()
        await message.channel.send(msg)
        return

    if content.startswith("!reto_semanal"):
        try:
            msg = publicar_reto_semanal()
        except Exception as e:
            logger.error(f"Error en !reto_semanal: {e}", exc_info=True)
            msg = f"❌ Error al publicar reto semanal: {e}"
        await message.channel.send(msg)
        return

    # --- Mini reto (YA AUTOMATIZADO)
    if content.startswith("!mini_reto"):
        msg = publicar_mini_reto()
        await message.channel.send(msg)
        return

    # --- Bingo (AUN NO AUTOMATIZADO)
    if content.startswith("!bingo"):
        import discord
        msg, buffer = publicar_bingo()
        await message.channel.send(msg,
                                   file=discord.File(fp=buffer,
                                                     filename="bingo.png"))
        return

    # --- Validar reto o bingo
    if "reto semanal completado" in content or "mini-reto completado" in content or content.startswith(
            "bingo"):
        msg = validar_reto(usuario, message.content)
        await message.channel.send(msg)
        return

    if message.content.lower().startswith("!sugerencias"):
        sugerencias = sugerir_ajustes(message.author.name)
        if sugerencias:
            await message.channel.send("\n".join(sugerencias))
        else:
            await message.channel.send("No hay sugerencias por ahora.")
        return

    # subir meta
    if message.content.lower().startswith("!subirmeta"):
        try:
            habito = message.content.split(" ")[1].strip().lower()
            msg = subir_meta(message.author.name, habito)
            await message.channel.send(msg)
        except:
            await message.channel.send("Usa el formato: !subirmeta [habito]")
        return

    # --- Estadísticas aleatorias (AUN NO AUTOMATIZADO)
    if content.startswith("!stats"):
        msg = mensaje_estadistica(usuario)
        await message.channel.send(msg)
        return

    # --- Resumen semanal
    if content.startswith("!resumen"):
        msg = resumen_semanal(usuario)
        await message.channel.send(msg)
        return

    if content.startswith("!logros"): # AUN NO AUTOMATIZADO
        msgs = revisar_logros(usuario)
        await message.channel.send("\n".join(msgs))
        return
    
    if content.startswith("!help"):
        ayuda = """
        **Comandos disponibles:**
        Registro de hábitos: agua:, pasos:, ejercicio:, calorias:, sueño:, duolingo:, lectura:, celular:, dientes:, ducha: (cada hábito en una línea)
        Registro de mediciones: peso: [valor], cintura: [valor]

        `!ranking` - Ranking semanal
        `!total_ranking` - Ranking total
        `!reto_semanal` - Publicar reto semanal
        `!mini_reto` - Publicar mini-reto
        `!bingo` - Publicar bingo semanal

        Validar retos: "Reto semanal completado, R001", "Mini-reto completado, M001", "BINGO BNG1234"

        `!sugerencias` - Sugerencias de ajustes automáticos
        `!subirmeta [habito]` - Subir meta de un hábito específico
        `!stats` - Estadística aleatoria personalizada
        `!resumen` - Resumen semanal personalizado
        `!logros` - Revisar logros y bonificaciones obtenidos
        """
        await message.channel.send(ayuda)
        return


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--bot-only", action="store_true", help="Iniciar Discord sin Flask")
    args = parser.parse_args(argv)
    token = discord_token()
    bot = create_bot()
    if not args.bot_only:
        from keep_alive import keep_alive
        keep_alive()
    bot.run(token)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
