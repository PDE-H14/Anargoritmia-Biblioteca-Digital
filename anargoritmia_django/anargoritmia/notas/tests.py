from io import StringIO

from django.core.management import call_command

from anargoritmia.pruebas_mongo import MongoAPITestCase
from usuarios import repositorio
from usuarios.repositorio import crear_usuario

URL = "/api/notas/"


def bloque(id_, tipo="texto", publico=True, contenido="$a^2+b^2=c^2$", **extra):
    return {"id": id_, "tipo": tipo, "publico": publico, "contenido": contenido, **extra}


class NotasTests(MongoAPITestCase):
    def setUp(self):
        super().setUp()
        self.db["Categoria"].insert_one({"id_categoria": "cat-1", "nombre": "Álgebra", "ficha": "algebra"})
        self.autora = crear_usuario(username="ada", email="ada@example.com", password="x")
        self.otro = crear_usuario(username="otro", email="otro@example.com", password="x")
        self.admin = crear_usuario(
            username="admin", email="admin@example.com", password="x", is_staff=True
        )
        self.client.force_authenticate(self.autora)

    def crear(self, **datos):
        respuesta = self.client.post(URL, datos, format="json")
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        return respuesta.data

    def crear_publicada(self, titulo="Teorema de Pitágoras", bloques=None):
        return self.crear(
            titulo=titulo, id_categoria="cat-1", es_borrador=False,
            bloques=bloques or [bloque("b1"), bloque("b2", publico=False, contenido="privado")],
        )

    def detalle(self, nota):
        return f"{URL}{nota['id_documento']}/"

    # --- Borradores y autoguardado ---------------------------------------
    def test_crear_borrador_vacio_para_autoguardado(self):
        nota = self.crear()
        self.assertTrue(nota["es_borrador"])
        self.assertEqual(nota["titulo"], "")
        self.assertTrue(nota["ficha"].startswith("sin-titulo-"))
        self.assertIsNone(nota["fecha_publicacion"])
        self.assertIsNotNone(nota["fecha_modificacion"])

    def test_varios_borradores_sin_titulo_no_chocan(self):
        self.crear()
        self.crear()

    def test_autoguardado_patch_bloques(self):
        nota = self.crear()
        bloques = [bloque("b1", contenido="  indentado\n    código"), bloque("b2", tipo="codigo", lenguaje="python")]
        respuesta = self.client.patch(self.detalle(nota), {"bloques": bloques}, format="json")
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.assertEqual(respuesta.data["bloques"][0]["contenido"], "  indentado\n    código")
        self.assertEqual(respuesta.data["bloques"][1]["lenguaje"], "python")

    def test_ids_de_bloque_repetidos_400(self):
        respuesta = self.client.post(URL, {"bloques": [bloque("x"), bloque("x")]}, format="json")
        self.assertEqual(respuesta.status_code, 400)

    def test_tipo_de_bloque_invalido_400(self):
        respuesta = self.client.post(URL, {"bloques": [bloque("x", tipo="video")]}, format="json")
        self.assertEqual(respuesta.status_code, 400)

    # --- Publicación -----------------------------------------------------
    def test_publicar_exige_titulo_categoria_y_bloque_publico(self):
        nota = self.crear(bloques=[bloque("b1", publico=False)])
        respuesta = self.client.patch(self.detalle(nota), {"es_borrador": False}, format="json")
        self.assertEqual(respuesta.status_code, 400)
        for campo in ("titulo", "id_categoria", "bloques"):
            self.assertIn(campo, respuesta.data)

    def test_publicar_fija_fecha_y_despublicar_la_borra(self):
        nota = self.crear(titulo="Lista", id_categoria="cat-1", bloques=[bloque("b1")])
        publicada = self.client.patch(self.detalle(nota), {"es_borrador": False}, format="json").data
        self.assertIsNotNone(publicada["fecha_publicacion"])
        borrador = self.client.patch(self.detalle(nota), {"es_borrador": True}, format="json").data
        self.assertIsNone(borrador["fecha_publicacion"])

    def test_editar_publicada_conserva_fecha(self):
        nota = self.crear_publicada()
        respuesta = self.client.patch(self.detalle(nota), {"titulo": "Otro título"}, format="json")
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.assertEqual(respuesta.data["fecha_publicacion"], nota["fecha_publicacion"])
        self.assertEqual(respuesta.data["ficha"], "otro-titulo")

    def test_contenido_derivado_de_bloques_publicos(self):
        nota = self.crear_publicada(bloques=[
            bloque("b1", contenido="uno"), bloque("b2", publico=False, contenido="secreto"),
            bloque("b3", tipo="codigo", contenido="print(1)"), bloque("b4", contenido="dos"),
        ])
        guardada = self.db["Nota"].find_one({"id_documento": nota["id_documento"]})
        self.assertEqual(guardada["contenido"], "uno\n\ndos")

    # --- Lectura pública: filtro en el servidor -----------------------------
    def test_lector_solo_recibe_bloques_publicos(self):
        nota = self.crear_publicada()
        self.client.force_authenticate(None)
        bloques = self.client.get(self.detalle(nota)).data["bloques"]
        self.assertEqual([b["id"] for b in bloques], ["b1"])
        # El listado no trae celdas, y su conteo no revela las privadas
        listado = self.client.get(URL).data
        self.assertNotIn("bloques", listado[0])
        self.assertEqual(listado[0]["celdas"]["total"], 1)

    def test_autor_recibe_todos_y_puede_previsualizar(self):
        nota = self.crear_publicada()
        self.assertEqual(len(self.client.get(self.detalle(nota)).data["bloques"]), 2)
        vista = self.client.get(self.detalle(nota) + "?vista=publica").data
        self.assertEqual(len(vista["bloques"]), 1)

    def test_listado_publico_excluye_borradores(self):
        self.crear(titulo="Borrador")
        self.crear_publicada("Publicada")
        self.client.force_authenticate(None)
        self.assertEqual([n["titulo"] for n in self.client.get(URL).data], ["Publicada"])

    def test_mias_incluye_borradores(self):
        self.crear(titulo="Borrador")
        respuesta = self.client.get(f"{URL}mias/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(len(respuesta.data), 1)

    def test_borrador_visible_solo_para_autor_o_admin(self):
        nota = self.crear(titulo="Borrador")
        self.assertEqual(self.client.get(self.detalle(nota)).status_code, 200)
        self.client.force_authenticate(self.otro)
        self.assertEqual(self.client.get(self.detalle(nota)).status_code, 404)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get(self.detalle(nota)).status_code, 200)

    def test_no_expone_correo_del_autor(self):
        nota = self.crear_publicada()
        self.assertNotIn("correo", nota["autor"])

    # --- Unicidad y permisos -----------------------------------------------
    def test_titulo_duplicado_del_mismo_autor_400(self):
        self.crear(titulo="Mi nota")
        respuesta = self.client.post(URL, {"titulo": "mi NOTA"}, format="json")
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("titulo", respuesta.data)

    def test_mismo_titulo_distinto_autor_permitido(self):
        self.crear(titulo="Compartido")
        self.client.force_authenticate(self.otro)
        self.crear(titulo="Compartido")

    def test_categoria_inexistente_400(self):
        respuesta = self.client.post(URL, {"id_categoria": "nada"}, format="json")
        self.assertEqual(respuesta.status_code, 400)

    def test_admin_puede_editar(self):
        nota = self.crear(titulo="Original")
        self.client.force_authenticate(self.admin)
        respuesta = self.client.patch(self.detalle(nota), {"titulo": "Corregida"}, format="json")
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.assertEqual(respuesta.data["autor"]["alias"], "ada")

    def test_otro_usuario_no_edita_ni_borra(self):
        nota = self.crear()
        self.client.force_authenticate(self.otro)
        self.assertEqual(self.client.patch(self.detalle(nota), {"titulo": "x"}, format="json").status_code, 403)
        self.assertEqual(self.client.delete(self.detalle(nota)).status_code, 403)

    def test_borrar(self):
        nota = self.crear()
        self.assertEqual(self.client.delete(self.detalle(nota)).status_code, 204)


class DerechoAlOlvidoTests(MongoAPITestCase):
    def setUp(self):
        super().setUp()
        self.db["Categoria"].insert_one({"id_categoria": "cat-1", "nombre": "Álgebra", "ficha": "algebra"})
        self.usuario = crear_usuario(username="ada", email="ada@example.com", password="clave")
        self.admin = crear_usuario(
            username="admin", email="admin@example.com", password="x", is_staff=True
        )
        self.client.force_authenticate(self.usuario)
        self.client.post(URL, {"titulo": "Borrador"}, format="json")
        self.client.post(URL, {"titulo": "Publicada", "id_categoria": "cat-1", "es_borrador": False,
                               "bloques": [bloque("b1")]}, format="json")

    def comprobar_anonimizado(self):
        notas = list(self.db["Nota"].find({}))
        self.assertEqual([n["titulo"] for n in notas], ["Publicada"])
        autor = notas[0]["autor"]
        self.assertEqual(autor["alias"], "Comunidad Anargoritmia")
        self.assertEqual(autor["correo"], "")
        self.assertNotEqual(autor["id_usuario"], str(self.usuario.id))

    def test_borrar_mi_cuenta_anonimiza(self):
        respuesta = self.client.delete("/api/auth/me/", {"password": "clave"}, format="json")
        self.assertEqual(respuesta.status_code, 204)
        self.comprobar_anonimizado()

    def test_admin_borra_cuenta_y_anonimiza(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.delete(f"/api/usuarios/{self.usuario.id}/").status_code, 204)
        self.comprobar_anonimizado()

    def test_cambiar_username_actualiza_alias(self):
        self.client.patch("/api/auth/me/", {"username": "ada-lovelace"}, format="json")
        aliases = {n["autor"]["alias"] for n in self.db["Nota"].find({})}
        self.assertEqual(aliases, {"ada-lovelace"})


class BaseDeDatosCaidaTests(MongoAPITestCase):
    """Si MongoDB no responde, la API contesta 503 con un mensaje claro (no 500)."""

    def test_mongo_caido_responde_503(self):
        from unittest import mock
        from pymongo.errors import ServerSelectionTimeoutError

        coleccion = mock.MagicMock()
        coleccion.find.side_effect = ServerSelectionTimeoutError("Atlas no responde")
        caida = mock.MagicMock()
        caida.__getitem__.return_value = coleccion
        with mock.patch("notas.api.views.db", caida):
            respuesta = self.client.get(URL)
        self.assertEqual(respuesta.status_code, 503)
        self.assertIn("base de datos no responde", respuesta.data["error"])


class RedisenoNotasTests(MongoAPITestCase):
    """Celdas con archivo y título, firma elegida, listados ligeros y control de concurrencia."""

    def setUp(self):
        super().setUp()
        self.db["Categoria"].insert_one({"id_categoria": "cat-1", "nombre": "Álgebra", "ficha": "algebra"})
        self.autora = crear_usuario(
            username="ada", email="ada@example.com", password="x", first_name="Ada", last_name="Lovelace"
        )
        self.client.force_authenticate(self.autora)

    def crear(self, **datos):
        respuesta = self.client.post(URL, datos, format="json")
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        return respuesta.data

    def publicada(self):
        return self.crear(titulo="Newton", id_categoria="cat-1", es_borrador=False, bloques=[
            bloque("t1"),
            bloque("c1", tipo="codigo", lenguaje="python", archivo="newton.py", titulo="Método de Newton",
                   contenido="def f(x): return x"),
            bloque("p1", publico=False, contenido="borrador privado"),
        ])

    # --- Celdas ---------------------------------------------------------
    def test_celda_guarda_archivo_y_titulo(self):
        nota = self.publicada()
        codigo = nota["bloques"][1]
        self.assertEqual(codigo["archivo"], "newton.py")
        self.assertEqual(codigo["titulo"], "Método de Newton")
        self.assertEqual(nota["bloques"][0]["archivo"], "")

    def test_archivo_con_barras_o_espacios_400(self):
        for archivo in ("../etc/passwd", "mi archivo.py"):
            respuesta = self.client.post(URL, {"bloques": [bloque("x", archivo=archivo)]}, format="json")
            self.assertEqual(respuesta.status_code, 400, archivo)

    # --- Firma ----------------------------------------------------------
    def test_firma_alias_por_omision_y_nombre_si_se_elige(self):
        nota = self.publicada()
        self.assertEqual(nota["autor"]["firma"], "ada")
        self.client.patch("/api/auth/me/", {"firma": "nombre"}, format="json")
        lectura = self.client.get(f"{URL}{nota['id_documento']}/").data
        self.assertEqual(lectura["autor"]["firma"], "Ada Lovelace")
        self.assertEqual(self.client.get(URL).data[0]["autor"]["firma"], "Ada Lovelace")

    def test_firma_nombre_sin_nombre_usa_alias(self):
        sin_nombre = crear_usuario(username="anon", email="anon@example.com", password="x",
                                                 firma="nombre")
        self.client.force_authenticate(sin_nombre)
        self.assertEqual(self.crear()["autor"]["firma"], "anon")

    def test_nota_antigua_sin_firma_muestra_alias(self):
        nota = self.publicada()
        self.db["Nota"].update_one({"id_documento": nota["id_documento"]}, {"$unset": {"autor.firma": ""}})
        self.assertEqual(self.client.get(URL).data[0]["autor"]["firma"], "ada")

    # --- Listados ligeros ---------------------------------------------------
    def test_catalogo_no_incluye_celdas_y_cuenta_solo_publicas(self):
        self.publicada()
        nota = self.client.get(URL).data[0]
        self.assertNotIn("bloques", nota)
        self.assertNotIn("contenido", nota)
        self.assertEqual(nota["celdas"], {"total": 2, "publicas": 2, "tipos_publicos": ["texto", "codigo"]})

    def test_respuestas_publicas_con_cache_de_un_minuto(self):
        self.publicada()
        self.assertEqual(self.client.get(URL)["Cache-Control"], "public, max-age=60")
        self.assertEqual(self.client.get(f"{URL}grafo/")["Cache-Control"], "public, max-age=60")
        self.assertEqual(self.client.get("/api/categorias/")["Cache-Control"], "public, max-age=60")
        # Con los borradores propios la red no se guarda en caché pública
        self.assertNotIn("public", self.client.get(f"{URL}grafo/?borradores=1").get("Cache-Control", ""))

    def test_mias_resume_celdas_y_correcciones(self):
        self.publicada()
        nota = self.client.get(f"{URL}mias/").data[0]
        self.assertNotIn("bloques", nota)
        self.assertEqual(nota["celdas"]["total"], 3)
        self.assertEqual(nota["celdas"]["publicas"], 2)
        self.assertEqual(nota["correcciones_abiertas"], 0)

    def test_nota_antigua_sin_resumen_se_completa(self):
        nota = self.publicada()
        self.db["Nota"].update_one({"id_documento": nota["id_documento"]}, {"$unset": {"celdas": ""}})
        # La lectura ya no escribe en la base: lo completa el comando
        self.assertEqual(self.client.get(f"{URL}mias/").data[0]["celdas"]["total"], 0)
        self.assertNotIn("celdas", self.db["Nota"].find_one({"id_documento": nota["id_documento"]}))
        call_command("completar_resumenes", stdout=StringIO())
        self.assertEqual(self.client.get(f"{URL}mias/").data[0]["celdas"]["total"], 3)

    def test_limite_del_listado(self):
        for i in range(3):
            self.crear(titulo=f"Nota {i}", id_categoria="cat-1", es_borrador=False, bloques=[bloque("b")])
        self.assertEqual(len(self.client.get(f"{URL}?limite=2").data), 2)
        self.assertEqual(len(self.client.get(f"{URL}?limite=abc").data), 3)

    def test_lectura_incluye_categoria(self):
        nota = self.publicada()
        self.client.force_authenticate(None)
        lectura = self.client.get(f"{URL}{nota['id_documento']}/").data
        self.assertEqual(lectura["categoria"], {"id_categoria": "cat-1", "nombre": "Álgebra", "ficha": "algebra"})
        self.assertEqual(lectura["celdas"]["total"], 2)

    # --- Concurrencia -------------------------------------------------------
    def test_revision_avanza_con_cada_guardado(self):
        nota = self.crear()
        self.assertEqual(nota["revision"], 1)
        r = self.client.patch(f"{URL}{nota['id_documento']}/", {"titulo": "A", "revision": 1}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["revision"], 2)

    def test_revision_vieja_responde_409_y_no_pisa(self):
        nota = self.crear()
        detalle = f"{URL}{nota['id_documento']}/"
        self.client.patch(detalle, {"titulo": "Primera ventana", "revision": 1}, format="json")
        r = self.client.patch(detalle, {"titulo": "Segunda ventana", "revision": 1}, format="json")
        self.assertEqual(r.status_code, 409)
        self.assertEqual(self.client.get(detalle).data["titulo"], "Primera ventana")

    def test_sin_revision_se_acepta(self):
        nota = self.crear()
        r = self.client.patch(f"{URL}{nota['id_documento']}/", {"titulo": "Sin control"}, format="json")
        self.assertEqual(r.status_code, 200)

    def test_nota_antigua_sin_revision_se_puede_editar(self):
        nota = self.crear()
        self.db["Nota"].update_one({"id_documento": nota["id_documento"]}, {"$unset": {"revision": ""}})
        detalle = f"{URL}{nota['id_documento']}/"
        r = self.client.patch(detalle, {"titulo": "B", "revision": 0}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["revision"], 1)


class CorreccionesTests(MongoAPITestCase):
    """Correcciones comunitarias: ligadas a una celda pública, con tipo de error y descripción."""

    DESCRIPCION = "La derivada está mal: la de x al cuadrado es 2x y no x."

    def setUp(self):
        super().setUp()
        self.db["Categoria"].insert_one({"id_categoria": "cat-1", "nombre": "Álgebra", "ficha": "algebra"})
        self.autora = crear_usuario(username="ada", email="ada@example.com", password="x")
        self.lector = crear_usuario(username="lee", email="lee@example.com", password="x")
        self.otro = crear_usuario(username="otro", email="otro@example.com", password="x")
        self.client.force_authenticate(self.autora)
        self.nota = self.client.post(URL, {
            "titulo": "Newton", "id_categoria": "cat-1", "es_borrador": False,
            "bloques": [bloque("t1"), bloque("c1", tipo="codigo", contenido="x = 1"),
                        bloque("p1", publico=False)],
        }, format="json").data
        self.url = f"{URL}{self.nota['id_documento']}/correcciones/"
        self.client.force_authenticate(self.lector)

    def proponer(self, **datos):
        cuerpo = {"id_bloque": "t1", "tipo_error": "matematico", "descripcion": self.DESCRIPCION, **datos}
        return self.client.post(self.url, cuerpo, format="json")

    def test_proponer_correccion(self):
        r = self.proponer(fragmento="f(x) = x^2")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["estado"], "abierta")
        self.assertEqual(r.data["tipo_bloque"], "texto")
        self.assertEqual(r.data["autor"]["firma"], "lee")
        self.assertNotIn("correo", r.data["autor"])

    def test_exige_celda_publica_existente(self):
        for id_bloque in ("p1", "no-existe"):
            r = self.proponer(id_bloque=id_bloque)
            self.assertEqual(r.status_code, 400)
            self.assertIn("id_bloque", r.data)

    def test_tipo_de_error_debe_corresponder_a_la_celda(self):
        r = self.proponer(tipo_error="codigo")  # celda de texto
        self.assertEqual(r.status_code, 400)
        self.assertIn("tipo_error", r.data)
        self.assertEqual(self.proponer(id_bloque="c1", tipo_error="replicacion").status_code, 201)

    def test_tipo_otro_exige_decir_cual(self):
        for celda in ("t1", "c1"):  # «Otro» vale en cualquier clase de celda
            r = self.proponer(id_bloque=celda, tipo_error="otro")
            self.assertEqual(r.status_code, 400)
            self.assertIn("tipo_otro", r.data)
        r = self.proponer(tipo_error="otro", tipo_otro="  Notación inconsistente  ")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["tipo_otro"], "Notación inconsistente")

    def test_tipo_otro_solo_se_guarda_con_otro(self):
        r = self.proponer(tipo_otro="no aplica")
        self.assertEqual(r.status_code, 201, r.data)
        guardada = self.db["Correccion"].find_one({"id_correccion": r.data["id_correccion"]})
        self.assertNotIn("tipo_otro", guardada)

    def test_descripcion_minima(self):
        r = self.proponer(descripcion="esta mal")
        self.assertEqual(r.status_code, 400)
        self.assertIn("descripcion", r.data)

    def test_no_duplica_misma_celda_y_tipo(self):
        self.assertEqual(self.proponer().status_code, 201)
        self.assertEqual(self.proponer().status_code, 400)
        self.assertEqual(self.proponer(tipo_error="redaccion").status_code, 201)

    def test_maximo_de_abiertas_por_nota(self):
        combinaciones = [("t1", "matematico"), ("t1", "redaccion"), ("t1", "referencia"),
                         ("c1", "codigo"), ("c1", "replicacion"), ("c1", "matematico")]
        codigos = [self.proponer(id_bloque=b, tipo_error=t).status_code for b, t in combinaciones]
        self.assertEqual(codigos, [201] * 5 + [400])

    def test_autora_no_se_corrige_a_si_misma(self):
        self.client.force_authenticate(self.autora)
        self.assertEqual(self.proponer().status_code, 400)

    def test_sin_sesion_401(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.proponer().status_code, 401)

    def test_borrador_no_admite_correcciones(self):
        self.client.force_authenticate(self.autora)
        self.client.patch(f"{URL}{self.nota['id_documento']}/", {"es_borrador": True}, format="json")
        self.client.force_authenticate(self.lector)
        self.assertEqual(self.proponer().status_code, 404)

    def test_visibilidad(self):
        self.proponer()
        self.client.force_authenticate(self.otro)
        self.proponer(tipo_error="redaccion")
        self.assertEqual(len(self.client.get(self.url).data), 1)  # solo la suya
        self.client.force_authenticate(self.autora)
        self.assertEqual(len(self.client.get(self.url).data), 2)
        self.assertEqual(len(self.client.get(f"{self.url}?estado=abierta").data), 2)
        self.assertEqual(self.client.get(f"{URL}mias/").data[0]["correcciones_abiertas"], 2)

    def test_autora_atiende_y_lector_no(self):
        correccion = self.proponer().data
        detalle = f"/api/correcciones/{correccion['id_correccion']}/"
        r = self.client.patch(detalle, {"estado": "atendida"}, format="json")
        self.assertEqual(r.status_code, 403)

        self.client.force_authenticate(self.autora)
        r = self.client.patch(detalle, {"estado": "atendida", "respuesta": "Corregido, gracias."}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["estado"], "atendida")
        self.assertIsNotNone(r.data["fecha_resolucion"])
        reabierta = self.client.patch(detalle, {"estado": "abierta"}, format="json").data
        self.assertIsNone(reabierta["fecha_resolucion"])

    def test_retirar_solo_la_propia_y_abierta(self):
        correccion = self.proponer().data
        detalle = f"/api/correcciones/{correccion['id_correccion']}/"
        self.client.force_authenticate(self.otro)
        self.assertEqual(self.client.delete(detalle).status_code, 403)
        self.client.force_authenticate(self.lector)
        self.assertEqual(self.client.delete(detalle).status_code, 204)

    def test_borrar_nota_borra_sus_correcciones(self):
        self.proponer()
        self.client.force_authenticate(self.autora)
        self.client.delete(f"{URL}{self.nota['id_documento']}/")
        self.assertEqual(self.db["Correccion"].count_documents({}), 0)

    def test_borrar_cuenta_anonimiza_sus_correcciones(self):
        self.proponer()
        self.client.force_authenticate(self.lector)
        self.client.delete("/api/auth/me/", {"password": "x"}, format="json")
        autor = self.db["Correccion"].find_one({})["autor"]
        self.assertEqual(autor["firma"], "Comunidad Anargoritmia")
        self.assertEqual(autor["correo"], "")


class BusquedaTests(MongoAPITestCase):
    """?q= en el catálogo: título, texto público, etiquetas y firma; sin acentos ni mayúsculas."""

    def setUp(self):
        super().setUp()
        self.db["Categoria"].insert_one({"id_categoria": "cat-1", "nombre": "Álgebra", "ficha": "algebra"})
        self.autora = crear_usuario(username="ada", email="ada@example.com", password="x")
        self.client.force_authenticate(self.autora)
        self.publicar("Teorema de Pitágoras", "En un triángulo rectángulo...", etiquetas=["geometría"])
        self.publicar("Método de Newton", "Aproxima raíces de funciones.", privado="secreto escondido")
        self.client.post(URL, {"titulo": "Borrador de Álgebra lineal"}, format="json")
        self.client.force_authenticate(None)

    def publicar(self, titulo, texto, etiquetas=(), privado=None):
        bloques = [bloque("b1", contenido=texto)]
        if privado:
            bloques.append(bloque("b2", publico=False, contenido=privado))
        r = self.client.post(URL, {"titulo": titulo, "id_categoria": "cat-1", "es_borrador": False,
                                   "etiquetas": list(etiquetas), "bloques": bloques}, format="json")
        self.assertEqual(r.status_code, 201, r.data)

    def titulos(self, q):
        return [n["titulo"] for n in self.client.get(URL, {"q": q}).data]

    def test_busca_en_titulo_sin_acentos_ni_mayusculas(self):
        self.assertEqual(self.titulos("pitagoras"), ["Teorema de Pitágoras"])
        self.assertEqual(self.titulos("METODO"), ["Método de Newton"])

    def test_busca_en_texto_publico_y_etiquetas(self):
        self.assertEqual(self.titulos("raices"), ["Método de Newton"])
        self.assertEqual(self.titulos("geometria"), ["Teorema de Pitágoras"])

    def test_todas_las_palabras_deben_aparecer(self):
        self.assertEqual(self.titulos("teorema triangulo"), ["Teorema de Pitágoras"])
        self.assertEqual(self.titulos("teorema newton"), [])

    def test_no_encuentra_celdas_privadas_ni_borradores(self):
        self.assertEqual(self.titulos("escondido"), [])
        self.assertEqual(self.titulos("lineal"), [])

    def test_caracteres_especiales_no_rompen_la_consulta(self):
        self.assertEqual(self.client.get(URL, {"q": "(.*[ \\"}).status_code, 200)

    def test_consulta_vacia_devuelve_todo(self):
        self.assertEqual(len(self.client.get(URL, {"q": "   "}).data), 2)


class ModeracionTests(MongoAPITestCase):
    """GET /api/correcciones/: vista general de correcciones, solo para staff."""

    DESCRIPCION = "La derivada está mal: la de x al cuadrado es 2x y no x."

    def setUp(self):
        super().setUp()
        self.db["Categoria"].insert_one({"id_categoria": "cat-1", "nombre": "Álgebra", "ficha": "algebra"})
        self.autora = crear_usuario(username="ada", email="ada@example.com", password="x")
        self.lector = crear_usuario(username="lee", email="lee@example.com", password="x")
        self.admin = crear_usuario(username="admin", email="admin@example.com", password="x",
                                                 is_staff=True)
        self.client.force_authenticate(self.autora)
        self.nota = self.client.post(URL, {
            "titulo": "Newton", "id_categoria": "cat-1", "es_borrador": False,
            "bloques": [bloque("t1"), bloque("c1", tipo="codigo", contenido="x = 1", titulo="Iteración")],
        }, format="json").data
        self.client.force_authenticate(self.lector)
        base = f"{URL}{self.nota['id_documento']}/correcciones/"
        self.c1 = self.client.post(base, {"id_bloque": "t1", "tipo_error": "matematico",
                                          "descripcion": self.DESCRIPCION}, format="json").data
        self.c2 = self.client.post(base, {"id_bloque": "c1", "tipo_error": "codigo",
                                          "descripcion": self.DESCRIPCION}, format="json").data

    def test_solo_staff(self):
        self.assertEqual(self.client.get("/api/correcciones/").status_code, 403)
        self.client.force_authenticate(self.autora)
        self.assertEqual(self.client.get("/api/correcciones/").status_code, 403)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/correcciones/").status_code, 401)

    def test_lista_con_nota_celda_y_actividad_del_proponente(self):
        self.client.force_authenticate(self.admin)
        lista = self.client.get("/api/correcciones/").data
        self.assertEqual(len(lista), 2)
        primera = lista[0]
        self.assertEqual(primera["nota"]["titulo"], "Newton")
        self.assertEqual(primera["celda"]["indice"], 0)
        self.assertEqual(primera["abiertas_del_autor"], 2)
        codigo = next(c for c in lista if c["id_bloque"] == "c1")
        self.assertEqual(codigo["celda"]["titulo"], "Iteración")

    def test_abiertas_primero_y_filtros(self):
        self.client.force_authenticate(self.admin)
        self.client.patch(f"/api/correcciones/{self.c1['id_correccion']}/", {"estado": "descartada"}, format="json")
        lista = self.client.get("/api/correcciones/").data
        self.assertEqual([c["estado"] for c in lista], ["abierta", "descartada"])
        self.assertEqual(len(self.client.get("/api/correcciones/", {"estado": "abierta"}).data), 1)
        self.assertEqual(len(self.client.get("/api/correcciones/", {"tipo_error": "codigo"}).data), 1)

    def test_celda_borrada_se_indica(self):
        self.client.force_authenticate(self.autora)
        self.client.patch(f"{URL}{self.nota['id_documento']}/", {"bloques": [bloque("t1")]}, format="json")
        self.client.force_authenticate(self.admin)
        codigo = next(c for c in self.client.get("/api/correcciones/").data if c["id_bloque"] == "c1")
        self.assertIsNone(codigo["celda"])

    def test_staff_atiende_y_retira(self):
        self.client.force_authenticate(self.admin)
        r = self.client.patch(f"/api/correcciones/{self.c1['id_correccion']}/",
                              {"estado": "atendida", "respuesta": "Revisado por la administración."}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.delete(f"/api/correcciones/{self.c2['id_correccion']}/").status_code, 204)


class EjerciciosRutaYDerivadasTests(MongoAPITestCase):
    """Celdas de ejercicio, ruta de estudio (prerrequisitos) y versiones derivadas."""

    def setUp(self):
        super().setUp()
        self.db["Categoria"].insert_one({"id_categoria": "cat-1", "nombre": "Álgebra", "ficha": "algebra"})
        self.autora = crear_usuario(username="ada", email="ada@example.com", password="x")
        self.otra = crear_usuario(username="emmy", email="emmy@example.com", password="x")
        self.client.force_authenticate(self.autora)

    def publicar(self, titulo, bloques=None, **extra):
        r = self.client.post(URL, {"titulo": titulo, "id_categoria": "cat-1", "es_borrador": False,
                                   "bloques": bloques or [bloque("b1")], **extra}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        return r.data

    # --- Ejercicios ---------------------------------------------------------
    def test_ejercicio_guarda_pista_y_solucion(self):
        nota = self.publicar("Ejercicios", [bloque("e1", tipo="ejercicio", contenido="Calcula $\int_0^1 x\,dx$.",
                                                   pista="Usa la regla de la potencia.", solucion="$1/2$")])
        celda = nota["bloques"][0]
        self.assertEqual(celda["tipo"], "ejercicio")
        self.assertEqual(celda["pista"], "Usa la regla de la potencia.")
        self.assertEqual(celda["solucion"], "$1/2$")

    def test_busqueda_encuentra_enunciado_pero_no_solucion(self):
        self.publicar("Ejercicios", [bloque("e1", tipo="ejercicio", contenido="Encuentra el determinante.",
                                            solucion="Respuesta secreta cuarenta y dos")])
        self.client.force_authenticate(None)
        self.assertEqual(len(self.client.get(URL, {"q": "determinante"}).data), 1)
        self.assertEqual(len(self.client.get(URL, {"q": "secreta"}).data), 0)

    def test_ejercicio_admite_correcciones_de_su_tipo(self):
        nota = self.publicar("Ejercicios", [bloque("e1", tipo="ejercicio", contenido="Enunciado")])
        self.client.force_authenticate(self.otra)
        base = f"{URL}{nota['id_documento']}/correcciones/"
        texto = "La solución omite el caso en que el denominador es cero."
        self.assertEqual(self.client.post(base, {"id_bloque": "e1", "tipo_error": "matematico",
                                                 "descripcion": texto}, format="json").status_code, 201)
        self.assertEqual(self.client.post(base, {"id_bloque": "e1", "tipo_error": "codigo",
                                                 "descripcion": texto}, format="json").status_code, 400)

    # --- Ruta de estudio ----------------------------------------------------
    def test_prerrequisitos_y_notas_que_siguen(self):
        base = self.publicar("Límites")
        nota = self.publicar("Derivadas", prerrequisitos=[base["id_documento"]])
        self.client.force_authenticate(None)
        lectura = self.client.get(f"{URL}{nota['id_documento']}/").data
        self.assertEqual([p["titulo"] for p in lectura["ruta"]["prerrequisitos"]], ["Límites"])
        anterior = self.client.get(f"{URL}{base['id_documento']}/").data
        self.assertEqual([s["titulo"] for s in anterior["ruta"]["siguen"]], ["Derivadas"])

    def test_prerrequisito_debe_ser_nota_publicada(self):
        borrador = self.client.post(URL, {"titulo": "Borrador"}, format="json").data
        r = self.client.post(URL, {"titulo": "X", "prerrequisitos": [borrador["id_documento"]]}, format="json")
        self.assertEqual(r.status_code, 400)
        r = self.client.post(URL, {"titulo": "Y", "prerrequisitos": ["no-existe"]}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_nota_no_es_prerrequisito_de_si_misma(self):
        nota = self.publicar("Límites")
        r = self.client.patch(f"{URL}{nota['id_documento']}/", {"prerrequisitos": [nota["id_documento"]]}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_ruta_no_expone_borradores(self):
        base = self.publicar("Límites")
        nota = self.publicar("Derivadas", prerrequisitos=[base["id_documento"]])
        self.client.patch(f"{URL}{nota['id_documento']}/", {"es_borrador": True}, format="json")
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(f"{URL}{base['id_documento']}/").data["ruta"]["siguen"], [])

    # --- Versiones derivadas ------------------------------------------------
    def test_derivar_nota_ajena_copia_solo_publicas_con_atribucion(self):
        original = self.publicar("Teorema", [bloque("b1"), bloque("b2", publico=False, contenido="privado")])
        self.client.force_authenticate(self.otra)
        r = self.client.post(f"{URL}{original['id_documento']}/derivar/", format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertTrue(r.data["es_borrador"])
        self.assertEqual(r.data["autor"]["alias"], "emmy")
        self.assertEqual([b["id"] for b in r.data["bloques"]], ["b1"])
        self.assertEqual(r.data["origen"], {"id_documento": original["id_documento"], "titulo": "Teorema", "firma": "ada"})
        self.assertEqual(r.data["licencia"], "CC BY-SA 4.0")

    def test_derivar_propia_dos_veces_no_choca_por_titulo(self):
        original = self.publicar("Teorema")
        t1 = self.client.post(f"{URL}{original['id_documento']}/derivar/", format="json").data["titulo"]
        t2 = self.client.post(f"{URL}{original['id_documento']}/derivar/", format="json").data["titulo"]
        self.assertEqual([t1, t2], ["Teorema (versión 2)", "Teorema (versión 3)"])

    def test_no_se_deriva_borrador_ajeno_ni_sin_sesion(self):
        borrador = self.client.post(URL, {"titulo": "Privado"}, format="json").data
        self.client.force_authenticate(self.otra)
        self.assertEqual(self.client.post(f"{URL}{borrador['id_documento']}/derivar/").status_code, 404)
        original = self.publicar("Público")
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post(f"{URL}{original['id_documento']}/derivar/").status_code, 401)


class CategoriasExtraYEtiquetasTests(MongoAPITestCase):
    """Una nota aparece en su categoría principal y en hasta tres más; etiquetas limpias."""

    def setUp(self):
        super().setUp()
        for i, nombre in enumerate(["Álgebra", "Grafos", "Física", "Redes", "Lógica"], 1):
            self.db["Categoria"].insert_one({"id_categoria": f"c{i}", "nombre": nombre, "ficha": f"f{i}", "padres": []})
        self.autora = crear_usuario(username="ada", email="ada@example.com", password="x")
        self.client.force_authenticate(self.autora)

    def publicar(self, **extra):
        r = self.client.post(URL, {"titulo": "Matrices de adyacencia", "id_categoria": "c1", "es_borrador": False,
                                   "bloques": [bloque("b1")], **extra}, format="json")
        return r

    def test_extra_aparece_en_filtro_y_lectura(self):
        nota = self.publicar(categorias_extra=["c2", "c2", "c1"]).data
        self.assertEqual(nota["categorias_extra"], ["c2"])  # sin repetir y sin la principal
        self.client.force_authenticate(None)
        self.assertEqual(len(self.client.get(URL, {"categoria": "c2"}).data), 1)
        self.assertEqual(len(self.client.get(URL, {"categoria": "c1"}).data), 1)
        self.assertEqual(len(self.client.get(URL, {"categoria": "c3"}).data), 0)
        lectura = self.client.get(f"{URL}{nota['id_documento']}/").data
        self.assertEqual([c["nombre"] for c in lectura["otras_categorias"]], ["Grafos"])
        self.assertEqual(self.client.get(URL).data[0]["categorias_extra"], ["c2"])

    def test_extra_inexistente_o_demasiadas_400(self):
        self.assertEqual(self.publicar(categorias_extra=["nada"]).status_code, 400)
        self.assertEqual(self.publicar(categorias_extra=["c2", "c3", "c4", "c5"]).status_code, 400)

    def test_cambiar_principal_a_una_extra_la_quita_de_extra(self):
        nota = self.publicar(categorias_extra=["c2", "c3"]).data
        r = self.client.patch(f"{URL}{nota['id_documento']}/", {"id_categoria": "c2"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["categorias_extra"], ["c3"])

    def test_no_se_borra_categoria_usada_como_extra(self):
        self.publicar(categorias_extra=["c2"])
        admin = crear_usuario(username="admin", email="admin@example.com", password="x", is_staff=True)
        self.client.force_authenticate(admin)
        self.assertEqual(self.client.delete("/api/categorias/c2/").status_code, 400)

    def test_etiquetas_limpias(self):
        nota = self.publicar(etiquetas=["  grafos ", "Grafos", "", "teoría   espectral"]).data
        self.assertEqual(nota["etiquetas"], ["grafos", "teoría espectral"])
        self.assertEqual(self.publicar(etiquetas=[f"e{i}" for i in range(11)]).status_code, 400)

    def test_derivar_conserva_categorias_extra(self):
        nota = self.publicar(categorias_extra=["c3"]).data
        otra = crear_usuario(username="emmy", email="emmy@example.com", password="x")
        self.client.force_authenticate(otra)
        derivada = self.client.post(f"{URL}{nota['id_documento']}/derivar/").data
        self.assertEqual(derivada["categorias_extra"], ["c3"])



SVG_SIMPLE = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10" width="10" height="10"><circle cx="5" cy="5" r="4" fill="var(--acc)"/></svg>'


class CiclosFigurasYAtribucionTests(MongoAPITestCase):
    """Rutas sin ciclos, figuras de las celdas de animación y atribución de las derivadas."""

    def setUp(self):
        super().setUp()
        self.db["Categoria"].insert_one({"id_categoria": "cat-1", "nombre": "Álgebra", "ficha": "algebra"})
        self.autora = crear_usuario(username="ada", email="ada@example.com", password="x",
                                    first_name="Ada", last_name="Lovelace", firma="nombre")
        self.otra = crear_usuario(username="emmy", email="emmy@example.com", password="x")
        self.client.force_authenticate(self.autora)

    def publicar(self, titulo, bloques=None, **extra):
        r = self.client.post(URL, {"titulo": titulo, "id_categoria": "cat-1", "es_borrador": False,
                                   "bloques": bloques or [bloque("b1")], **extra}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        return r.data

    def pedir(self, nota, prerrequisitos):
        return self.client.patch(f"{URL}{nota['id_documento']}/", {"prerrequisitos": prerrequisitos}, format="json")

    # --- Ciclos -------------------------------------------------------------
    def test_ciclo_directo_se_rechaza_con_el_camino(self):
        a = self.publicar("Límites")
        b = self.publicar("Derivadas", prerrequisitos=[a["id_documento"]])
        r = self.pedir(a, [b["id_documento"]])
        self.assertEqual(r.status_code, 400)
        self.assertIn("«Derivadas» ya pide", str(r.data["prerrequisitos"]))

    def test_ciclo_de_tres_nombra_la_nota_intermedia(self):
        a = self.publicar("Límites")
        b = self.publicar("Derivadas", prerrequisitos=[a["id_documento"]])
        c = self.publicar("Taylor", prerrequisitos=[b["id_documento"]])
        r = self.pedir(a, [c["id_documento"]])
        self.assertEqual(r.status_code, 400)
        self.assertIn("a través de «Derivadas»", str(r.data["prerrequisitos"]))

    def test_ciclo_por_una_nota_en_borrador_tambien_se_rechaza(self):
        a = self.publicar("Límites")
        b = self.publicar("Derivadas", prerrequisitos=[a["id_documento"]])
        c = self.publicar("Taylor", prerrequisitos=[b["id_documento"]])
        # B vuelve a borrador pero conserva su prerrequisito: al republicarla cerraría la vuelta
        self.client.patch(f"{URL}{b['id_documento']}/", {"es_borrador": True}, format="json")
        self.assertEqual(self.pedir(a, [c["id_documento"]]).status_code, 400)

    def test_ramas_sin_vuelta_se_aceptan(self):
        a = self.publicar("Límites")
        b = self.publicar("Derivadas", prerrequisitos=[a["id_documento"]])
        c = self.publicar("Integrales", prerrequisitos=[a["id_documento"]])
        self.assertEqual(self.pedir(c, [a["id_documento"], b["id_documento"]]).status_code, 200)

    # --- Figuras ------------------------------------------------------------
    def test_animacion_guarda_su_figura(self):
        nota = self.publicar("Figuras", [bloque("f1", tipo="animacion", contenido="escena.append(svg)",
                                                figura=True, svg=SVG_SIMPLE, svg_codigo="abc123")])
        celda = nota["bloques"][0]
        self.assertTrue(celda["figura"])
        self.assertEqual(celda["svg"], SVG_SIMPLE)
        self.client.force_authenticate(None)
        lectura = self.client.get(f"{URL}{nota['id_documento']}/").data
        self.assertEqual(lectura["bloques"][0]["svg"], SVG_SIMPLE)

    def test_figura_invalida_se_rechaza(self):
        malos = [
            "<html><body>no</body></html>",
            "<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>",
            "<svg xmlns='http://www.w3.org/2000/svg'><foreignObject/></svg>",
            "<!DOCTYPE svg [<!ENTITY a 'x'>]><svg xmlns='http://www.w3.org/2000/svg'>&a;</svg>",
            "<svg xmlns='http://www.w3.org/2000/svg'><circle></svg>",
            "<svg xmlns='http://www.w3.org/2000/svg'>" + "<g/>" * 60_000 + "</svg>",
        ]
        for svg in malos:
            r = self.client.post(URL, {"titulo": "X", "bloques": [bloque("f1", tipo="animacion", figura=True, svg=svg)]},
                                 format="json")
            self.assertEqual(r.status_code, 400, svg[:40])

    def test_solo_las_animaciones_guardan_figura(self):
        nota = self.publicar("Texto", [bloque("t1", figura=True, svg=SVG_SIMPLE)])
        self.assertNotIn("svg", self.db["Nota"].find_one({"id_documento": nota["id_documento"]})["bloques"][0])

    # --- Atribución de las derivadas ----------------------------------------
    def derivada_de(self, original):
        self.client.force_authenticate(self.otra)
        r = self.client.post(f"{URL}{original['id_documento']}/derivar/", format="json")
        self.client.patch(f"{URL}{r.data['id_documento']}/", {"es_borrador": False}, format="json")
        return r.data

    def test_derivada_se_anonimiza_al_borrar_la_cuenta_del_origen(self):
        original = self.publicar("Teorema")
        derivada = self.derivada_de(original)
        self.assertEqual(derivada["origen"]["firma"], "Ada Lovelace")
        self.client.force_authenticate(self.autora)
        self.assertEqual(self.client.delete("/api/auth/me/", {"password": "x"}, format="json").status_code, 204)
        guardada = self.db["Nota"].find_one({"id_documento": derivada["id_documento"]})
        self.assertEqual(guardada["origen"]["firma"], "Comunidad Anargoritmia")

    def test_derivada_sigue_el_cambio_de_firma(self):
        original = self.publicar("Teorema")
        derivada = self.derivada_de(original)
        self.client.force_authenticate(self.autora)
        self.client.patch("/api/auth/me/", {"firma": "alias"}, format="json")
        guardada = self.db["Nota"].find_one({"id_documento": derivada["id_documento"]})
        self.assertEqual(guardada["origen"]["firma"], "ada")

    def test_origen_no_disponible_si_vuelve_a_borrador(self):
        original = self.publicar("Teorema")
        derivada = self.derivada_de(original)
        self.client.force_authenticate(None)
        self.assertTrue(self.client.get(f"{URL}{derivada['id_documento']}/").data["origen"]["disponible"])
        self.client.force_authenticate(self.autora)
        self.client.patch(f"{URL}{original['id_documento']}/", {"es_borrador": True}, format="json")
        self.client.force_authenticate(None)
        self.assertFalse(self.client.get(f"{URL}{derivada['id_documento']}/").data["origen"]["disponible"])



class GrafoTests(MongoAPITestCase):
    """GET /api/notas/grafo/: mapa público de notas publicadas y sus enlaces."""

    def setUp(self):
        super().setUp()
        self.db["Categoria"].insert_one({"id_categoria": "cat-1", "nombre": "Álgebra", "ficha": "algebra"})
        self.autora = crear_usuario(username="ada", email="ada@example.com", password="x")
        self.client.force_authenticate(self.autora)

    def publicar(self, titulo, **extra):
        r = self.client.post(URL, {"titulo": titulo, "id_categoria": "cat-1", "es_borrador": False,
                                   "bloques": [bloque("b1")], **extra}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        return r.data

    def test_grafo_publico_con_prerrequisitos_y_origen(self):
        a = self.publicar("Límites")
        b = self.publicar("Derivadas", prerrequisitos=[a["id_documento"]])
        derivada = self.client.post(f"{URL}{b['id_documento']}/derivar/", format="json").data
        self.client.patch(f"{URL}{derivada['id_documento']}/", {"es_borrador": False}, format="json")
        self.client.post(URL, {"titulo": "Borrador"}, format="json")
        self.client.force_authenticate(None)
        r = self.client.get(f"{URL}grafo/")
        self.assertEqual(r.status_code, 200)
        notas = {n["titulo"]: n for n in r.data["notas"]}
        self.assertEqual(set(notas), {"Límites", "Derivadas", "Derivadas (versión 2)"})
        self.assertEqual(notas["Derivadas"]["prerrequisitos"], [a["id_documento"]])
        self.assertEqual(notas["Derivadas (versión 2)"]["origen"], b["id_documento"])
        self.assertNotIn("bloques", notas["Límites"])

    def test_aristas_hacia_borradores_no_salen(self):
        a = self.publicar("Límites")
        b = self.publicar("Derivadas", prerrequisitos=[a["id_documento"]])
        self.client.patch(f"{URL}{a['id_documento']}/", {"es_borrador": True}, format="json")
        r = self.client.get(f"{URL}grafo/")
        notas = {n["titulo"]: n for n in r.data["notas"]}
        self.assertEqual(notas["Derivadas"]["prerrequisitos"], [])
        self.assertNotIn("Límites", notas)
        self.assertTrue(b)

    def test_borradores_propios_solo_con_sesion_y_campos_de_descripcion(self):
        a = self.publicar("Límites", etiquetas=["calculo"])
        borrador = self.client.post(URL, {"titulo": "Borrador", "prerrequisitos": [a["id_documento"]]}, format="json").data
        con = self.client.get(f"{URL}grafo/", {"borradores": "1"}).data["notas"]
        notas = {n["titulo"]: n for n in con}
        self.assertTrue(notas["Borrador"]["es_borrador"])
        self.assertEqual(notas["Borrador"]["prerrequisitos"], [a["id_documento"]])
        self.assertEqual(notas["Límites"]["etiquetas"], ["calculo"])
        self.assertEqual(notas["Límites"]["id_autor"], str(self.autora.id))
        self.assertEqual(notas["Límites"]["celdas"]["publicas"], 1)
        self.client.force_authenticate(None)
        sin = {n["titulo"] for n in self.client.get(f"{URL}grafo/", {"borradores": "1"}).data["notas"]}
        self.assertNotIn("Borrador", sin)
        self.assertTrue(borrador)
