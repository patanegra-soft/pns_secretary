# Registro de cambios

Qué cambia para quien usa este módulo, una sección por versión publicada, la más reciente primero. El encabezado es la etiqueta de git. Traducción de `CHANGELOG.md`; si difieren, manda el inglés.

## owl1-1.0.824_owl2-1.0.824_owl3-1.0.824 (2027-01-01)

- Importar guiones dice lo que deja fuera: los campos del fichero que aquí no se conocen, también en las traducciones, y las filas que no pueden existir. El resto entra, como antes.

## owl1-1.0.823_owl2-1.0.823_owl3-1.0.823 (2027-01-01)

- Quién lo ha hecho: los años llegan hasta el actual, en vez de pararse en 2026.

## owl1-1.0.822_owl2-1.0.822_owl3-1.0.822 (2026-12-30)

- Ajustes enseña también la dirección para usar la PWA en el navegador sin instalarla, y cómo escribir la de cualquier otro Odoo.

## owl1-1.0.821_owl2-1.0.821_owl3-1.0.821 (2026-12-30)

- Ajustes pone primero la PWA, que es la de todos, con el enlace para instalarla. La app de Android va después, para los teléfonos que prepara IT. Los textos dicen a quién se manda cada enlace.
- Los rótulos de los dos enlaces salen en español.

## owl1-1.0.820_owl2-1.0.820_owl3-1.0.820 (2026-12-30)

- La versión de la PWA en el menú es la de la página abierta. Antes, una página antigua enseñaba la versión instalada en Odoo.

## owl1-1.0.819_owl2-1.0.819_owl3-1.0.819 (2026-12-30)

- El botón de recargar se pone naranja siempre que la página que quedó abierta es más antigua que la de Odoo. Antes, el navegador podía renovar su copia guardada por detrás de la página abierta y el botón seguía apagado. Al abrir la app, la versión nueva sigue entrando sola.

## owl1-1.0.818_owl2-1.0.818_owl3-1.0.818 (2026-12-30)

- En Android, la app del teléfono abierta en el navegador o instalada desde él pregunta «Cámara» o «Galería» al añadir o repetir una foto. Antes solo salía la galería. La cámara hace una foto cada vez. La app Android (APK) no cambia.

## owl1-1.0.817_owl2-1.0.817_owl3-1.0.817 (2026-12-29)

- Una línea se propone cuando un valor es, para el proveedor de Decisión, al menos el doble de probable que cualquier otro, en vez de exigir su confianza mínima fija, que es demasiado en una lista larga. El registro de IA enseña los tres más probables. Si el proveedor no da probabilidades, cuenta su mínimo.

## owl1-1.0.815_owl2-1.0.815_owl3-1.0.815 (2026-12-29)

- Una línea del guion puede nombrar el contexto de IA que dice qué va en cada valor («Lo explica»). La IA lee esas reglas antes de proponer, y pesan más que los registros anteriores.
- La IA ve más ejemplos de cada valor, y un título repetido cuenta una vez.

## owl1-1.0.814_owl2-1.0.814_owl3-1.0.814 (2026-12-29)

- Una línea propuesta ya no espera al cliente: puede bastar con saber qué trabajo es. Antes, con varios clientes de ese nombre, salía también la lista de esa línea. Al elegir el cliente se tiene en cuenta su historial.
- Cada propuesta queda en el registro de IA (`field_proposal`), con lo que se contestó y con qué seguridad.

## owl1-1.0.813_owl2-1.0.813_owl3-1.0.813 (2026-12-29)

- Odoo abre la base aunque el código nuevo ya esté en disco y el módulo aún no se haya actualizado. Antes podía negarse a arrancar hasta actualizar.

## owl1-1.0.812_owl2-1.0.812_owl3-1.0.812 (2026-12-29)

- Una línea del guion la puede proponer la IA cuando nadie la dice: «Proponer según» nombra la línea cuyos registros anteriores cuentan, como el cliente. La IA mira lo dictado y los últimos registros de ese cliente. Si está segura, rellena la línea y la marca «propuesta»; si no, sale la lista con lo más probable primero. Siempre se puede cambiar, y una línea que vacías se queda vacía. Necesita un proveedor con el rol Decisión; sin él, sale la lista como antes.

## owl1-1.0.811_owl2-1.0.811_owl3-1.0.811 (2026-12-29)

- Con la IA encendida, «un aviso para Acme, el polipasto se atasca, para el jueves» abre la tarjeta ya rellena. Antes la tarjeta se abría y la frase se perdía.
- La app del teléfono mira si hay versión nueva cada vez que vuelves a ella, no solo al cargarse.

## owl1-1.0.810_owl2-1.0.810_owl3-1.0.810 (2026-12-29)

- Decir un cliente por nombre y población, calle o alias a la vez ya lo encuentra: «Acme, la de Villaejemplo». Antes solo contaba el nombre y una población sola se descartaba. También cuentan las poblaciones y calles de las direcciones del propio cliente.
- Cuando puede ser más de uno, la lista enseña la dirección de cada uno y cuántos registros lo usan. Primero sale lo que más usas tú.
- Una línea del guion puede ofrecer solo lo que cuelga de otra línea: `[('id', 'child_of', '{partner_id}')]` en «Qué filas» ofrece las direcciones del cliente de la tarjeta. Si solo hay una, se rellena sola; si cambia el cliente, la anterior se quita.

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
