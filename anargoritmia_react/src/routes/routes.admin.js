import React from "react";
import { Navigate } from "react-router-dom";
import { AdminLayout } from "../layouts";
import { RUTAS, RUTA_EDITAR_NOTA } from "../utils/constants";
import { perezoso } from "./perezoso";

// El taller y la administración se descargan solo al entrar (OBS-09)
const HomeAdmin = perezoso(() => import("../pages/Admin/HomeAdmin"), "HomeAdmin");
const MyNotes = perezoso(() => import("../pages/Admin/Notes/MyNotes/MyNotes"), "MyNotes");
const NoteEditor = perezoso(() => import("../pages/Admin/Notes/NoteEditor/NoteEditor"), "NoteEditor");
const Me = perezoso(() => import("../pages/Admin/Me/Me"), "Me");
const UsersAdmin = perezoso(() => import("../pages/Admin/UsersAdmin/UsersAdmin"), "UsersAdmin");
const Categories = perezoso(() => import("../pages/Admin/Categories/Categories"), "Categories");
const Moderacion = perezoso(() => import("../pages/Admin/Moderacion/Moderacion"), "Moderacion");
const Avisos = perezoso(() => import("../pages/Admin/Avisos/Avisos"), "Avisos");
const Mapa = perezoso(() => import("../pages/Client/Mapa/Mapa"), "Mapa");

const SinLayout = ({ children }) => children;
const IrAlLab = () => <Navigate to={RUTAS.LAB} replace />;

// /lab/*: cualquier usuario con sesión.
// /admin/*: solo administradores (staffOnly); el resto vuelve a /lab.
const routesAdmin = [
  {
    path: RUTAS.LAB,
    layout: AdminLayout,
    component: HomeAdmin,
  },
  {
    path: RUTAS.MIS_NOTAS,
    layout: AdminLayout,
    component: MyNotes,
  },
  {
    // La red del procomún dentro del taller (en /red está la pública)
    path: RUTAS.RED,
    layout: AdminLayout,
    component: Mapa,
  },
  {
    // Incluye /lab/notas/nueva (RUTAS.CREAR): el editor crea el borrador al primer guardado
    path: RUTA_EDITAR_NOTA,
    layout: AdminLayout,
    component: NoteEditor,
  },
  {
    path: RUTAS.MIS_DATOS,
    layout: AdminLayout,
    component: Me,
  },
  {
    path: RUTAS.USUARIOS,
    layout: AdminLayout,
    component: UsersAdmin,
    staffOnly: true,
  },
  {
    path: RUTAS.CATEGORIAS,
    layout: AdminLayout,
    component: Categories,
    staffOnly: true,
  },
  {
    path: RUTAS.CORRECCIONES,
    layout: AdminLayout,
    component: Moderacion,
    staffOnly: true,
  },
  {
    path: RUTAS.AVISOS,
    layout: AdminLayout,
    component: Avisos,
    staffOnly: true,
  },
  {
    // /admin a secas no tiene página propia
    path: "/admin",
    layout: SinLayout,
    component: IrAlLab,
  },
];

export default routesAdmin;
