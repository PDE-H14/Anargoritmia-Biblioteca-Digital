import { PublicoLayout } from "../layouts/PublicoLayout";
import { Portada } from "../pages/Client/Portada/Portada";
import { perezoso } from "./perezoso";
import { RUTA_LEER_NOTA, RUTA_MAPA, RUTA_NOVEDADES, RUTA_POLITICA_USO, RUTA_PRIVACIDAD } from "../utils/constants";

// La portada va en el paquete inicial; lo demás se descarga al abrirlo
const NoteView = perezoso(() => import("../pages/Client/NoteView/NoteView"), "NoteView");
const Mapa = perezoso(() => import("../pages/Client/Mapa/Mapa"), "Mapa");
const Novedades = perezoso(() => import("../pages/Client/Novedades/Novedades"), "Novedades");
const AvisoPrivacidad = perezoso(() => import("../pages/Client/Legal/Legal"), "AvisoPrivacidad");
const PoliticaUso = perezoso(() => import("../pages/Client/Legal/Legal"), "PoliticaUso");

// Rutas públicas (diseño F): accesibles con o sin sesión
const routesClient = [
  {
    path: "/",
    layout: PublicoLayout,
    component: Portada,
  },
  {
    path: RUTA_LEER_NOTA,
    layout: PublicoLayout,
    component: NoteView,
  },
  {
    path: RUTA_MAPA,
    layout: PublicoLayout,
    component: Mapa,
  },
  {
    path: RUTA_NOVEDADES,
    layout: PublicoLayout,
    component: Novedades,
  },
  {
    path: RUTA_PRIVACIDAD,
    layout: PublicoLayout,
    component: AvisoPrivacidad,
  },
  {
    path: RUTA_POLITICA_USO,
    layout: PublicoLayout,
    component: PoliticaUso,
  },
];

export default routesClient;
