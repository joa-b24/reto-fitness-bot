"""Adaptador 2.0. Se inyectan dos conexiones dedicadas y un transporte, nunca Sheets."""
import asyncio
from datetime import datetime, timedelta, timezone
from io import BytesIO
import logging
from random import choice

import psycopg

from backend.repositories.dev_postgres import Records
from . import competition
from .diary import Conflict
from .discord_commands import Reply, command, publish, close, summary, UNITS, PUBLICATIONS
from .reminders import dispatch_due

LOG = logging.getLogger(__name__)
# Día de semana de Python. None indica todos los días, en hora de Ciudad de México.
JOBS = (
    ("mini",None,5,0), ("weekly",0,5,0), ("bingo",2,5,0), ("close",0,6,0),
    ("missing",None,7,0), ("reminder",None,23,0), ("stats",None,23,30),
    ("auto",None,23,45), ("achievements",6,23,0), ("summary",6,23,59),
)
REMINDERS = ("¿Ya registraste tu día?", "Guarda tus hábitos antes de cerrar el día.",
    "Última revisión del día en FitQuest.", "¿Qué lograste hoy? Regístralo en FitQuest.",
    "Recuerda completar tu registro diario.", "Revisa los pendientes de hoy en Registro.")


def due(local,jobs=JOBS):
    return [name for name,weekday,hour,minute in jobs if (weekday is None or weekday==local.weekday())
            and (hour,minute)==(local.hour,local.minute)]


def pending_publications(local,jobs=JOBS):
    return [name for name,weekday,hour,minute in jobs
            if name in PUBLICATIONS.values() and (weekday is None or weekday==local.weekday())
            and (hour,minute)<(local.hour,local.minute)]


def accepts(text):
    t=text.lower().strip()
    return (bool(t) and (t.split()[0] in {*PUBLICATIONS,"!help","!vincular","!ranking","!total_ranking",
            "!stats","!resumen","!logros","!sugerencias","!subirmeta","!finsemana","bingo"}
            or t.startswith(("reto semanal completado,","mini-reto completado,"))
            or any(line.partition(":")[0].strip() in UNITS and ":" in line for line in t.splitlines())))


class Runtime:
    def __init__(self,registry,db,send,adjustments=None):
        if not registry.autocommit or not db.autocommit or registry is db:
            raise ValueError("Se necesitan conexiones independientes en autocommit")
        self.registry,self.db,self.send,self.adjustments=registry,db,send,adjustments

    def reserve(self,key):
        return self.registry.execute("""INSERT INTO fitquest.discord_runs(event_key)
            VALUES(%s) ON CONFLICT DO NOTHING""",(key,)).rowcount==1

    async def deliver(self,key,recipient,reply):
        if reply is not None:
            try:
                await self.send(recipient,reply)
            except (TimeoutError,ConnectionError):
                return "uncertain"
        self.registry.execute("UPDATE fitquest.discord_runs SET finished_at=now() WHERE event_key=%s",(key,))
        return "delivered" if reply else "skipped"

    async def message(self,event):
        if event.author.bot or not accepts(event.content):
            return "ignored"
        key=f"message:{event.id}"
        if not self.reserve(key):
            return "duplicate"
        try:
            reply=command(self.registry,self.db,event.author.id,event.id,event.content,
                          event.guild is None,self.adjustments)
        except PermissionError:
            reply=Reply("Revisa tu vínculo en Perfil y los permisos de tu cuenta.")
        except (ValueError,Conflict):
            reply=Reply("No se guardó. Comprueba fecha, valores, catálogo y versión del registro.")
        except psycopg.Error:
            LOG.error("Operación de Discord sin confirmar. Revisar la reserva antes de reintentar.")
            return "uncertain"
        return await self.deliver(key,reply.channel or event.author.id,reply)

    def group(self,name,day,instant):
        if name in PUBLICATIONS.values():
            return publish(self.registry,name,instant)
        if name=="close":
            return close(self.registry,day)
        if name=="reminder":
            return Reply(choice(REMINDERS),channel="registro-diario")
        if name=="missing":
            count=self.registry.execute("SELECT fitquest.missing_count(%s)",(day-timedelta(days=1),)).fetchone()[0]
            return Reply(f"Perfiles sin registro ayer · {count}",channel="sistema-bot")
        raise ValueError("Tarea no disponible")

    def personal(self,name,uid):
        with self.db.transaction():
            rec=Records(self.db,uid,str(uid))
            active=rec.activate()
            if not active:
                return None
            today=active[0]
            if name=="auto":
                codes=competition.auto_weekly(rec,today)
                return Reply("Retos cumplidos · "+", ".join(codes)) if codes else None
            if name=="achievements":
                codes=competition.unlock(rec,today)
                return Reply("Nuevos logros · "+", ".join(codes)) if codes else None
            return Reply(("Resumen semanal" if name=="summary" else "Hoy")+" · "+
                         summary(rec,today,name=="summary"))

    async def tick(self,instant,*,resume=False,jobs=JOBS):
        if instant.utcoffset() is None:
            raise ValueError("Se necesita zona horaria")
        local=self.registry.execute("SELECT %s AT TIME ZONE 'America/Mexico_City'",(instant,)).fetchone()[0]
        day=local.date()
        results=[]
        missed = pending_publications(local,jobs) if resume else []
        for name in due(local,jobs)+missed:
            key=f"job:{day}:{name}"
            if name in ("stats","summary","auto","achievements"):
                profiles=self.registry.execute("""SELECT p.id,c.discord_id,
                    coalesce(p.notifications->'discord'='true'::jsonb,false)
                    FROM fitquest.profiles p LEFT JOIN fitquest.discord_connections c ON c.profile_id=p.id
                    WHERE p.active""").fetchall()
                for uid,recipient,enabled in profiles:
                    ref=f"{key}:{uid}"
                    if not self.reserve(ref):
                        continue
                    try:
                        reply=self.personal(name,uid)
                        allowed=recipient and enabled and self.registry.execute("""SELECT 1
                            FROM fitquest.profiles p JOIN fitquest.discord_connections c ON p.id=c.profile_id
                            WHERE p.id=%s AND p.active AND c.discord_id=%s AND p.notifications->'discord'='true'::jsonb""",
                            (uid,recipient)).fetchone()
                        results.append(await self.deliver(ref,int(recipient) if allowed else None,reply if allowed else None))
                    except (ValueError,psycopg.Error,Conflict):
                        results.append("uncertain")
            elif self.reserve(key):
                try:
                    if name in missed and self.registry.execute(
                            "SELECT 1 FROM fitquest.challenge_instances WHERE starts_with(source_key,%s) LIMIT 1",
                            (f"round:{name}:{day}:",)).fetchone():
                        results.append(await self.deliver(key,None,None))
                        continue
                    reply=self.group(name,day,instant)
                    results.append(await self.deliver(key,reply.channel,reply))
                except (ValueError,psycopg.Error):
                    results.append("uncertain")
        async def dm(recipient,text):
            await self.send(recipient,Reply(text))
        return results,await dispatch_due(self.registry,instant,dm)


def create_client(registry,db,guild_id,channels,adjustments=None,*,resolve_channels=None):
    """No inicia sesión. Solo admite una comunidad privada y sus canales configurados."""
    import discord
    from discord.ext import tasks

    intents=discord.Intents.default()
    intents.message_content=True
    client=discord.Client(intents=intents,allowed_mentions=discord.AllowedMentions.none())
    lock=asyncio.Lock()

    async def send(destination,reply):
        try:
            if isinstance(destination,int):
                target=await client.fetch_user(destination)
            else:
                guild=client.get_guild(guild_id)
                target=guild.get_channel(channels.get(destination)) if guild else None
                if not target:
                    raise ConnectionError()
            for i in range(0,len(reply.text),1900):
                extra={}
                if i==0 and reply.image:
                    extra["file"]=discord.File(BytesIO(reply.image),filename="bingo.png")
                await target.send(reply.text[i:i+1900],**extra)
        except (discord.HTTPException,OSError):
            raise ConnectionError() from None

    service=Runtime(registry,db,send,adjustments)

    resume = False

    @tasks.loop(seconds=20)
    async def scheduled():
        nonlocal resume
        async with lock:
            try:
                if not client.is_ready() or not channels:
                    return
                db.execute("SELECT 1")
                calendar=JOBS
                if resolve_channels:
                    schedule=registry.execute("""SELECT kind,weekday,at_time FROM fitquest.publication_schedule
                        WHERE enabled ORDER BY kind""")
                    calendar=tuple((name,weekday,t.hour,t.minute) for name,weekday,t in schedule) + tuple(
                        job for job in JOBS if job[0] not in PUBLICATIONS.values())
                jobs,notices=await service.tick(datetime.now(timezone.utc),resume=resume,jobs=calendar)
                resume=False
                if "uncertain" in jobs or notices["uncertain"]:
                    LOG.warning("Hay entregas sin confirmar. Revisar antes de reintentar.")
            except psycopg.Error:
                LOG.error("Se perdió la conexión a PostgreSQL. Reiniciando Discord.")
                await client.close()

    @client.event
    async def on_resumed():
        nonlocal resume
        resume=True

    @client.event
    async def on_ready():
        nonlocal resume
        resume=True
        if resolve_channels is not None:
            channels.clear()
            guild=client.get_guild(guild_id)
            if guild is None:
                LOG.error("Discord no encuentra el servidor configurado.")
                await client.close()
                return
            try:
                channels.update(resolve_channels(guild))
            except ValueError as error:
                LOG.error("%s",error)
                await client.close()
                return
        LOG.info("Discord 2.0 conectado. Canales preparados.")
        if not scheduled.is_running():
            scheduled.start()

    @client.event
    async def on_message(message):
        if message.guild is not None and (message.guild.id!=guild_id or message.channel.id not in channels.values()):
            return
        if message.author.bot or not accepts(message.content):
            return
        if message.guild is None:
            guild=client.get_guild(guild_id)
            if guild is None:
                return
            try:
                await guild.fetch_member(message.author.id)
            except discord.HTTPException:
                return
        async with lock:
            await service.message(message)

    return client
