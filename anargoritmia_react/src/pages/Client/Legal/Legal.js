import React, { useEffect } from "react";

import { MarkdownView } from "../../../components/Notes/MarkdownView/MarkdownView";
import { ACTUALIZADO, AVISO_PRIVACIDAD, POLITICA_USO } from "./textos";
import "./Legal.css";

function Documento({ titulo, texto }) {
  useEffect(() => {
    document.title = `${titulo} · Anargoritmia`;
    return () => {
      document.title = "Anargoritmia";
    };
  }, [titulo]);

  return (
    <article className="legal">
      <h1 className="legal__titulo">{titulo}</h1>
      <p className="legal__fecha">Última actualización: {ACTUALIZADO}</p>
      <MarkdownView className="legal__texto">{texto}</MarkdownView>
    </article>
  );
}

export function AvisoPrivacidad() {
  return <Documento titulo="Aviso de privacidad" texto={AVISO_PRIVACIDAD} />;
}

export function PoliticaUso() {
  return <Documento titulo="Política de uso" texto={POLITICA_USO} />;
}
