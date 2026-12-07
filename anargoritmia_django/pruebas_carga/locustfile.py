"""
Prueba de carga de solo lectura para la API de Anargoritmia.

Simula lectores del sitio público: catálogo, búsqueda, red del procomún,
lectura de notas, categorías y avisos. No inicia sesión ni escribe nada,
así que puede correrse contra producción en un horario sin probadores.

Uso (desde esta carpeta, con el entorno de carga instalado):

    locust -H https://<api> --users 30 --spawn-rate 1 --run-time 3m

Antes de medir, despierta el servidor con una petición a mano: el arranque
en frío de Render (unos 50 s) no es parte de lo que queremos medir.
"""
import random

from locust import HttpUser, between, events, task

BUSQUEDAS = ["grafo", "derivada", "algoritmo", "matriz", "probabilidad"]
ids_notas = []


@events.test_start.add_listener
def cargar_ids(environment, **_):
    """Toma los ids del catálogo una sola vez para que los lectores abran notas reales."""
    import requests

    respuesta = requests.get(f"{environment.host}/api/notas/?limite=100", timeout=90)
    respuesta.raise_for_status()
    ids_notas.extend(n["id_documento"] for n in respuesta.json())


class Lector(HttpUser):
    # Pausa entre clics de una persona real.
    wait_time = between(2, 8)

    def on_start(self):
        # Primera visita: portada con catálogo, categorías y avisos.
        self.client.get("/api/notas/?limite=20", name="catálogo")
        self.client.get("/api/categorias/", name="categorías")
        self.client.get("/api/avisos/?lugar=publico", name="avisos")

    # TODO(human): elegir los pesos de cada tarea con @task(n).
    def catalogo(self):
        self.client.get("/api/notas/?limite=20", name="catálogo")

    def buscar(self):
        self.client.get(f"/api/notas/?q={random.choice(BUSQUEDAS)}", name="búsqueda")

    def leer_nota(self):
        if ids_notas:
            self.client.get(f"/api/notas/{random.choice(ids_notas)}/", name="leer nota")

    def red(self):
        self.client.get("/api/notas/grafo/", name="red")
