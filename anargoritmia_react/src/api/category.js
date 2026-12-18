import { apiFetch } from "./http";

function toFormData(data) {
  const formData = new FormData();
  formData.append("nombre", data.nombre);
  formData.append("descripcion", data.descripcion || "");

  // Solo se envía la imagen cuando el usuario eligió un archivo nuevo;
  // si no, el backend conserva la actual.
  if (data.imagen_portada instanceof File) {
    formData.append("imagen_portada", data.imagen_portada);
  }

  // Punto de enfoque de la portada (% del ancho y del alto)
  if (data.enfoque) {
    formData.append("enfoque_x", data.enfoque.x);
    formData.append("enfoque_y", data.enfoque.y);
  }

  (data.padres || []).forEach((padre) => formData.append("padres", padre));
  return formData;
}

// La API deja la lista en caché del navegador un minuto; `fresca` la pide de
// nuevo al servidor (la administración debe ver sus cambios al instante)
export function getCategoriesApi({ fresca = false } = {}) {
  return apiFetch("/api/categorias/", fresca ? { cache: "no-cache" } : {});
}

export function addCategoryApi(data, token) {
  return apiFetch("/api/categorias/", {
    method: "POST",
    token,
    body: toFormData(data),
  });
}

// PUT: reemplaza nombre, descripción y padres (una lista vacía los elimina).
export function updateCategoryApi(id_categoria, data, token) {
  return apiFetch(`/api/categorias/${id_categoria}/`, {
    method: "PUT",
    token,
    body: toFormData(data),
  });
}

export function deleteCategoryApi(id_categoria, token) {
  return apiFetch(`/api/categorias/${id_categoria}/`, {
    method: "DELETE",
    token,
  });
}
