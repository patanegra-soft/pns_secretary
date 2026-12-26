# Registro de cambios

Qué cambia para quien usa este módulo, una sección por versión publicada, la más reciente primero. El encabezado es la etiqueta de git. Traducción de `CHANGELOG.md`; si difieren, manda el inglés.

## owl1-1.0.809_owl2-1.0.809_owl3-1.0.809 (2026-12-26)

- Todas las versiones de Odoo: el botón Herramientas de la lista de guiones lo pinta pns_base, en el mismo sitio que en los demás módulos.
- Odoo 16 y posteriores: el botón de copiar de los campos de texto usa el de pns_base. Dice lo mismo que antes.

## owl1-1.0.807_owl2-1.0.807_owl3-1.0.807 (2026-12-14)

- Instalar Secretary en una base nueva vuelve a funcionar: la instalación se paraba al preparar los guiones (en todas las versiones de Odoo).

## owl1-1.0.806_owl2-1.0.806_owl3-1.0.806 (2026-12-14)

- Odoo 15 instala la versión de Odoo 14 del módulo con su propio manifiesto (los assets en el manifiesto), y así sus pantallas funcionan allí.

## owl1-1.0.805_owl2-1.0.805_owl3-1.0.805 (2026-12-14)

- Aceptar en el teléfono, y el botón Odoo que entrega una tanda de fotos, piden ahora que el teléfono esté acreditado, no una sesión de Odoo. La primera vez el teléfono enseña un candado y un código; un administrador de IA lo acredita en Motor de IA → Seguridad → Dispositivos que aprueban. Cada cambio apunta qué teléfono lo aceptó.
- Solo con la clave API el teléfono pregunta a la IA, lista registros, abre el calendario, toma notas y fotos y prepara fichas, como Cursor o Claude.
- Un enlace con el PIN temporal (`/secretary/#pin=…`, en la columna Secretary de Usuarios de IA) abre el walkie con el PIN ya puesto. En iPhone, la pantalla de instalar enseña el PIN para pegarlo.
- Un botón Atrás bajo el botón redondo en la app web: cierra el menú, el de compartir o una ficha a medias, como el atrás del propio teléfono.

## owl1-1.0.790_owl2-1.0.790_owl3-1.0.790 (2026-12-11)

- Funciona en Odoo 20 (de 14.0 a 20.0).
- Seguridad: Aceptar en el teléfono, tanto un cambio que propone la IA como una ficha que dictas, pide ahora tu sesión de Odoo en ese navegador. La clave del walkie sola no aprueba nada. Sin sesión, el teléfono abre el inicio de sesión de Odoo; entras, vuelves y pulsas Aceptar otra vez.
- Un cambio que propone la IA también se puede abrir y aprobar en Odoo desde su tarjeta. Rechazar desde el teléfono funciona como antes.
- La bandeja se refresca al volver a la app, así que lo que aprobaste en Odoo desaparece.
- Las claves únicas de las tablas propias del walkie se mantienen en Odoo 19 y 20.

## owl1-1.0.787_owl2-1.0.787 (2026-12-11)

- Seguridad: tus conversaciones, fichas dictadas, tandas de fotos y turnos solo se pueden leer desde Odoo; las escribe el walkie, y solo en tus filas. Una conversación guardada se vuelve a limpiar antes de que el teléfono la enseñe.
- Seguridad: un enlace de una respuesta ya no puede salirse de su dirección.
- Seguridad: las notificaciones solo se mandan a un servicio push público por https, nunca dentro de tu red, y sin seguir redirecciones.
- Seguridad: la clave del walkie ya no se acepta en la dirección de una petición; el teléfono la manda en una cabecera o en el cuerpo, como ya hacía.

## owl1-1.0.786_owl2-1.0.786 (2026-12-11)

- Primera versión. Un walkie de voz para Odoo en el teléfono: se instala desde el navegador, mantienes pulsado para hablar y la IA responde en voz alta y en pantalla, con tablas y enlaces a los registros.
- La IA trabaja como tú, con tus permisos. Cualquier cambio que propone espera a que lo confirmes en el teléfono, y luego enseña lo que se escribió.
- Un botón redondo crea o lista registros preguntando los campos uno a uno, y hace tandas de fotos para entregarlas a otro módulo (por ejemplo, tickets de proveedor).
- Las conversaciones se guardan por persona, y una respuesta larga llega como notificación cuando está lista.
