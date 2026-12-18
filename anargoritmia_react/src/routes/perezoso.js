import { lazy } from "react";

// Página que se descarga hasta que alguien la abre (OBS-09). Las páginas
// exportan con nombre; React.lazy necesita un export por defecto.
export const perezoso = (cargar, nombre) => lazy(() => cargar().then((m) => ({ default: m[nombre] })));
