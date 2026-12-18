"""
Calcula el conteo de celdas (`celdas`) de las notas guardadas antes del
rediseño, que no lo tienen. Antes se hacía en cada lectura del catálogo;
ahora basta correrlo una vez (OBS-11):

    python manage.py completar_resumenes

Se puede repetir: solo toca las notas que aún no tienen `celdas`.
"""
from django.core.management.base import BaseCommand
from db import db
from notas.api.views import resumen_celdas


class Command(BaseCommand):
    help = "Guarda el conteo de celdas de las notas que no lo tienen."

    def handle(self, *args, **opciones):
        faltantes = list(db["Nota"].find({"celdas": {"$exists": False}}, {"id_documento": 1, "bloques": 1}))
        # Una escritura por nota: corre una sola vez, así que no hace falta bulk_write
        for nota in faltantes:
            db["Nota"].update_one(
                {"id_documento": nota["id_documento"]},
                {"$set": {"celdas": resumen_celdas(nota.get("bloques", []))}},
            )
        self.stdout.write(f"Notas completadas: {len(faltantes)}")
