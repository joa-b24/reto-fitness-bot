"""Nombres estables de hojas. Leer el entorno solo al iniciar un servicio."""
import os


def load_environment():
    from dotenv import load_dotenv
    load_dotenv()


def discord_token():
    load_environment()
    return os.environ["TOKEN"]


SHEET_DATOS = "Datos"
SHEET_LEADERBOARD = "Leaderboard"
SHEET_LEADERBOARD_TOTAL = "LeaderboardTotal"
SHEET_CASTIGOS = "Castigos"
SHEET_RECOMPENSAS = "Recompensas"
SHEET_RETOS = "Retos"
SHEET_HISTORICO = "RetosHistóricos"
