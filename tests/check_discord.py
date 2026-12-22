"""T-14. Solo desde el clúster temporal. El transporte es memoria, jamás la red."""
from asyncio import run
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest import TestCase

import psycopg

from backend.services.catalog import install_catalog
from backend.services.discord_runtime import Runtime, create_client, due, JOBS
from backend.services.discord_link import read_record
from check_storage import fixture_id


def check(admin,registry,db):
    case=TestCase()
    with case.assertRaises(psycopg.errors.InsufficientPrivilege):
        registry.execute("SELECT * FROM fitquest.health_measurements")
    with case.assertRaises(psycopg.errors.InsufficientPrivilege):
        db.execute("SELECT * FROM fitquest.discord_codes")
    admin.execute("INSERT INTO fitquest.discord_connections(profile_id,discord_id) VALUES (%s,'8')",(fixture_id(1),))
    install_catalog(admin,{"Logros":[],"Retos":[
        dict(ID=f"M{i}",Nombre=f"Mini {i}",Tipo="Mini",Puntos=3) for i in range(16)]+[
        dict(ID=f"RS0{i}",Nombre="Semanal",Tipo="Semanal",Puntos=5) for i in range(1,4)],
        "Recompensas":[],"Castigos":[]})
    from scripts.discord_dev import sample
    with case.assertRaises(ValueError):
        sample(admin)
    messages=[]

    async def send(dest,reply):
        messages.append((dest,reply))
        if dest=="registro-diario":
            raise TimeoutError()

    def make():
        return Runtime(registry,db,send,{"pasos":("racha",1)})

    runtime=make()
    async def exercise():
        def event(text,author=1,public=False):
            return SimpleNamespace(id=len(messages)+100,content=text,
                guild=object() if public else None, author=SimpleNamespace(id=author,bot=False))
        async def reply(text,author=1,public=False):
            before=len(messages)
            assert await runtime.message(event(text,author,public))=="delivered"
            assert len(messages)==before+1
            return messages[-1][1]
        assert await runtime.message(event("hola"))=="ignored"
        assert "privado" in (await reply("!vincular",9,True)).text
        assert "Código privado" in (await reply("!vincular",9)).text
        assert "vínculo" in (await reply("!ranking",9)).text
        assert "vínculo" in (await reply("!bingo")).text
        assert "privado" in (await reply("peso: 50",1,True)).text
        assert "No se guardó" in (await reply("fecha: 2999-01-01\npasos: 120")).text
        assert "No se guardó" in (await reply("agua: 1\nagua: 2")).text
        msg=event("fecha: 2026-03-02\npasos: 200\nejercicio: 20 min\nagua: 1,5 L")
        assert await runtime.message(msg)=="delivered"
        assert await make().message(msg)=="duplicate"
        row=read_record(registry,db,1,"2026-03-02")["values"]
        assert row["pasos"]==200 and row["agua"]==1.5 and row["ejercicio"]==20 and row["sesiones"]==1
        assert "rpe" not in row
        assert "guardado" in (await reply("fecha: 2026-03-02\npeso: 50 kg")).text
        assert "guardado" in (await reply("pasos: 500")).text
        for cmd,expected in (("!stats","pts"),("!resumen","pts"),("!help","FitQuest"),
                ("!ranking","Semanal"),("!total_ranking","Anual"),("!logros","Logros"),
                ("!sugerencias","pasos"),("!subirmeta pasos","+10 pts")):
            assert expected in (await reply(cmd)).text,cmd
        for cmd,prefix in (("!mini_reto","Mini-reto completado, "),("!reto_semanal","Reto semanal completado, ")):
            notice=await reply(cmd,8)
            code=notice.text.splitlines()[1].split()[0]
            assert "Reto completado" in (await reply(prefix+code)).text
            assert "Revisa" in (await reply(prefix+code)).text
        board=await reply("!bingo",8)
        assert board.image.startswith(b"\x89PNG") and messages[-1][0]=="retos"
        code=board.text.split()[1]
        assert "Revisa" in (await reply("BINGO "+code)).text
        assert "20 pts" in (await reply("BINGO "+code+" 1 6 11 16")).text
        assert "Revisa" in (await reply("BINGO "+code+" 4 7 10 13")).text
        assert "Semanal" in (await reply("!finsemana",8)).text
        assert len(JOBS)==10 and not due(datetime(2026,12,15,4,59))
        # Cubrir una semana de disparadores y repetir tras recrear el servicio.
        local=datetime(2026,12,7,tzinfo=timezone(timedelta(hours=-6)))
        for weekday,hour,minute in sorted({(w or 0,h,m) for _,w,h,m in JOBS}):
            instant=local+timedelta(days=weekday,hours=hour,minutes=minute)
            results,_=await runtime.tick(instant)
            assert results
            assert ("uncertain" in results)==(hour==23 and minute==0), (weekday,hour,minute,results)
            assert not (await make().tick(instant))[0]
        assert registry.execute("SELECT count(*) FROM fitquest.discord_runs WHERE finished_at IS NULL").fetchone()==(2,)
        # Tras despertar el lunes siguiente se recuperan dos publicaciones una sola vez.
        wake=local+timedelta(days=7,hours=10)
        jobs,_=await make().tick(wake,resume=True)
        assert jobs==["delivered","delivered"],jobs
        assert not (await make().tick(wake,resume=True))[0]
        client=create_client(registry,db,10,{"retos":11})
        ignored=event("!ranking",1,True)
        ignored.guild=SimpleNamespace(id=99)
        ignored.channel=SimpleNamespace(id=11)
        size=len(messages)
        await client.on_message(ignored)
        assert len(messages)==size
        # Recorrer el callback nativo de discord.py sin abrir un socket.
        from unittest.mock import AsyncMock, patch
        member=SimpleNamespace(send=AsyncMock())
        guild=SimpleNamespace(fetch_member=AsyncMock(return_value=member))
        accepted=event("!stats")
        accepted.id=999999
        with patch.object(client,"get_guild",return_value=guild), patch.object(
                client,"fetch_user",AsyncMock(return_value=member)):
            await client.on_message(accepted)
            await client.on_message(accepted)
            member.send.assert_awaited_once()
            assert "pts" in member.send.await_args.args[0]
        await client.close()

    run(exercise())
    print("T-14 OK: mensajes privados, comandos, imagen, permisos, 10 horarios, reinicios y entrega incierta")
