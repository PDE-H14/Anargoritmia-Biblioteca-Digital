// Aviso de privacidad y política de uso (OBS-08, SUG-11).
// Borrador para revisión: no sustituye la opinión de una persona experta en
// derecho. Al cambiar un texto, actualiza también ACTUALIZADO.

// atajo: sin domicilio del responsable (la ley lo pide); agregarlo cuando se defina
export const RESPONSABLE = {
  nombre: "Porfirio Damián Escamilla Huerta",
  correo: "anargoritmia@gmail.com",
};

export const ACTUALIZADO = "17 de diciembre de 2026";

export const AVISO_PRIVACIDAD = `
## Quién es responsable de tus datos

${RESPONSABLE.nombre}, estudiante de la Licenciatura en Matemática Algorítmica de la ESFM del IPN, es responsable del tratamiento de los datos personales que recaba Anargoritmia. Para cualquier asunto sobre tus datos, el medio de contacto es ${RESPONSABLE.correo}. Anargoritmia es un proyecto estudiantil: no es un servicio oficial del IPN ni de la ESFM.

## Qué datos recabamos

Solo los que necesita tu cuenta:

- **Al registrarte:** nombre de usuario (alias), correo electrónico y contraseña. Nombre y apellidos son opcionales.
- **Al usar tu cuenta:** la firma con la que apareces en tus notas, la fecha de alta, la fecha de tu último acceso y un registro de tus sesiones abiertas (un identificador y su fecha de vencimiento).
- **Lo que escribes:** tus notas, sus celdas y las correcciones que propones, junto con la autoría.

La contraseña se guarda cifrada de forma irreversible: nadie, ni la administración, puede leerla. No recabamos datos personales sensibles. Para limitar los registros abusivos se usa tu dirección IP en la memoria del servidor por una hora, sin guardarla en la base de datos.

Para leer notas no necesitas cuenta y no recabamos ningún dato tuyo.

## Para qué los usamos

1. Crear tu cuenta, identificarte al entrar y proteger tu sesión.
2. Mostrar tu firma como autora o autor de lo que publicas. La licencia CC BY-SA 4.0 exige atribuir la autoría.
3. Avisarte de cambios en la plataforma dentro del propio sitio.
4. Evitar abusos: límites de peticiones y moderación de contenido.

No usamos tus datos para publicidad, perfiles comerciales ni estadísticas de uso. El sitio no tiene rastreadores ni cookies de terceros.

## Con quién se comparten

No vendemos ni transferimos tus datos a terceros. Para funcionar, la plataforma usa proveedores que los guardan o los transmiten por cuenta del responsable, con las medidas de seguridad de sus servicios:

- **MongoDB Atlas** (MongoDB, Inc.): base de datos.
- **Render** (Render Services, Inc., Estados Unidos): servidor de la API.
- **Cloudflare Pages** (Cloudflare, Inc., Estados Unidos): publicación del sitio.

Estos proveedores pueden registrar tu dirección IP en sus bitácoras técnicas, según sus propias políticas.

## Qué se guarda en tu navegador

Anargoritmia guarda en el almacenamiento local de tu navegador tu sesión, el tema claro u oscuro, los avisos que cerraste y una copia de respaldo de tus borradores mientras se guardan. Nada de eso sale de tu navegador salvo la sesión, que se envía al servidor para identificarte y se borra al cerrar sesión. La copia de un borrador se borra cuando el servidor lo guarda o cuando la descartas.

## Tus derechos

Puedes acceder a tus datos, rectificarlos, cancelarlos u oponerte a su tratamiento (derechos ARCO), y revocar tu consentimiento:

- **Desde la plataforma:** en *Mis datos* puedes ver y corregir tu información, y borrar tu cuenta.
- **Por correo:** escribe a ${RESPONSABLE.correo} con tu nombre de usuario y lo que solicitas. Respondemos en un plazo máximo de 20 días hábiles.

Al borrar tu cuenta se eliminan tus datos y tus borradores. Las notas que publicaste se conservan como parte del procomún a nombre de «Comunidad Anargoritmia», sin tus datos. Las copias que otras personas hayan hecho bajo la licencia CC BY-SA 4.0 no pueden retirarse.

## Cambios a este aviso

Cualquier cambio se publica en esta página y se anuncia en *Novedades*.
`;

export const POLITICA_USO = `
## Qué es Anargoritmia

Una biblioteca digital de acceso abierto para la producción académica de la Licenciatura en Matemática Algorítmica. Es un proyecto estudiantil, sin fines de lucro, que **no es un servicio oficial del IPN ni de la ESFM**. Las notas expresan la opinión de quien las escribe.

## Licencia de lo que publicas

Todo lo que publicas queda bajo la licencia [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.es): cualquiera puede copiarlo, adaptarlo y compartirlo, siempre que reconozca la autoría y comparta bajo la misma licencia. Al publicar declaras que el contenido es tuyo o que tienes derecho a compartirlo así. Tus borradores y celdas privadas no se publican.

## Qué no se permite

- Copiar trabajo ajeno sin atribución o con una licencia incompatible.
- Publicar datos personales de otras personas sin su permiso.
- Acoso, discriminación, amenazas o contenido ilegal.
- Exámenes o soluciones cuya difusión hayan prohibido expresamente los profesores.
- Animaciones o código que intenten dañar a quien lee, recabar sus datos o salir del espacio aislado donde se ejecutan.
- Publicidad, spam o cuentas creadas en masa.

## Moderación

La administración puede corregir el formato, retirar contenido que incumpla esta política y suspender o borrar cuentas que la incumplan de forma reiterada. Si crees que algo debe retirarse, escribe a ${RESPONSABLE.correo}.

## Sin garantías

La plataforma se ofrece tal como está, en servidores gratuitos que pueden tardar en responder o fallar. El contenido lo escriben estudiantes y puede tener errores: corrígelo con las herramientas del procomún. Guarda tus propias copias de lo que te importe.

## Cambios

Cualquier cambio a esta política se publica en esta página y se anuncia en *Novedades*.
`;
