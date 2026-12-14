# Secretary (pns_secretary)

![Talk to your Odoo from the phone](common/static/description/banner.png)

**[English](#english) · [Español](#español) · [www.patanegra.com](https://www.patanegra.com/secretary.html)**

## English

**A voice walkie for Odoo on the phone.** Hold to talk: the AI answers out
loud and acts on your data, with your own permissions. It is a web app that
Odoo serves, and it runs on the AI Engine
([`pns_ai_mcp`](https://github.com/patanegra-soft/pns_ai_mcp)).

### The pain

**Out in the field, nobody types into Odoo.**
A technician in a van, a salesperson between two visits, a manager in a
corridor: the record waits until they are back at a desk, and by then half
of it is forgotten. Secretary is a button on the phone. Say it, and Odoo
hears it.

### What you get

**Talk to Odoo**
- Hold to talk. The answer is read out loud and shown as text, tables and record links.
- Each conversation is kept per user. Tap a record in an answer and the next question is about those rows only.
- A sentence the noise got wrong carries a pencil: fix it as text and send it again.
- The transcriber hears names better: the clip goes up as clean mono audio, and the prompt carries the names the conversation just used.

**Changes you can trust**
- A change is a plan with the values it will write. Nothing changes until someone accepts it.
- After it is accepted, a card shows what was written: the record, the reference Odoo gave it and each field, under the label the form uses.
- Accepting from the phone needs that phone to be accredited (see *Approving from the phone*). Without it, the phone still asks, drafts and takes photos.

**Quick capture**
- The round button asks the fields a script says, one by one, then creates or lists records. The scripts are Odoo records: another module seeds them, or a person writes them.
- Photos: take a batch of pictures and hand them to the module that reads that kind of paper (supplier tickets, work reports).
- A long answer arrives as a phone notification when it is ready.

**Plain Odoo**
- A module like any other: no app store, no external server. The phone opens `https://<your-odoo>/secretary` and installs it from the browser.
- It reads and writes as the signed-in user: their access rights, record rules and companies.
- Apache 2.0. No fee per user, per database or per year.

### Approving from the phone

The API key says who you are. With it, the phone asks the AI, lists records,
opens the calendar, takes notes and photos and prepares cards, like Cursor or
Claude would. Two things write in Odoo: **Accept** on a pending change, and
the **Odoo** button that hands a batch of photos over. Those need the phone to
be accredited.

- The first time, the phone shows a padlock and a short code.
- An AI administrator opens *AI Engine → Security → Approving devices*, finds
  the row with that code and presses **Accredit**.
- From then on that phone accepts its person's pending changes. Each change
  records which phone accepted it. Revoke the row to cut a lost phone.

For a rollout, an AI administrator can turn on promiscuous mode: every phone
that asks gets in, marked *To review*. Turn it off when everyone is in.

### Photos: Scans and Billables

Secretary takes the photos; another module reads them. Two are published
next to it:

- [**Scans**](https://github.com/patanegra-soft/pns_scan) (`pns_scan`):
  the register of everything handed in. Each person sees what they handed in
  and what came out of it.
- [**Billables**](https://github.com/patanegra-soft/pns_bills) (`pns_bills`):
  the accountant's tray of supplier tickets. The AI reads each ticket, and
  the accountant turns it into a draft vendor bill.

Installing Billables brings Secretary and Scans. Secretary names neither of
them: a module plugs in as a kind of capture.

### What it does not do

- Bring scripts of its own. The round button shows the scripts another module seeds or a person writes in Odoo.
- Read a receipt or post a bill. That is the module of each kind of photo, in its own menu.
- Skip Odoo's rights. The walkie sees and changes only what the user can.
- Approve with the API key alone. An MCP client holds that key too, and an AI must not approve its own plan.

### Questions

**Does it need an app store?** No. It is a web app (PWA) that Odoo serves at
`/secretary`. On Android, Chrome's *Install app* makes a real app. On an
iPhone, Safari's *Add to Home Screen*.

**Does it need Chatboo?** No. Secretary and Chatboo are two faces of the same
AI Engine. Install either or both.

**Who pays for the AI?** Your company, with its own provider and key, set on
the Secretary agent. There is no fee per user or per question.

**What if a phone is lost?** Revoke its row in *Approving devices*. It can no
longer accept anything. Change the person's API key to cut it off entirely.

### Getting started

1. Install `pns_secretary`. It brings `pns_base` and `pns_ai_mcp`.
2. Set up the AI Engine: an AI administrator, an AI provider and the person's
   API key ([Getting started](https://github.com/patanegra-soft/pns_ai_mcp#getting-started)).
3. *AI Engine → Agents → Secretary*: the providers and contexts of the
   walkie, its app name and icon, and who it says it is.
4. On the phone, open `https://<your-odoo>/secretary`, paste the key and
   install the app from the browser.
5. Accredit the phone, if it is going to accept changes.

To hand out keys without reading them aloud, use the temporary PIN of the AI
Engine (*AI Engine → Security → Users → Tools → Key list*). The *Secretary*
column there has a link that opens the walkie with the PIN already typed:
`https://<your-odoo>/secretary/#pin=<PIN>`. The part after `#` never reaches
the server logs.

### For IT staff

#### Repository layout

| Path | Contents |
| :--- | :--- |
| `common/` | Models, controllers, the web app, views and the Apps sheet, shared by every stack |
| `stacks/owl1/pns_secretary/` | Odoo 14 and 15 |
| `stacks/owl2/pns_secretary/` | Odoo 16 to 19 |
| `stacks/owl3/pns_secretary/` | Odoo 20 and later |

- From `main`: `./install_flat.sh 19.0 <dir>` builds the flat module of a
  series, ready for the addons path.
- Or clone the flat branch of your series: `git clone -b 19.0 …`.

#### Odoo versions

| Series | Stack | Status |
| :--- | :--- | :--- |
| 14.0 | `owl1` | Tested. Flat branch published. |
| 15.0 | `owl1` | Tested. Flat branch published. |
| 16.0 | `owl2` | Tested. Flat branch published. |
| 17.0 | `owl2` | Tested. Flat branch published. |
| 18.0 | `owl2` | Tested. Flat branch published. |
| 19.0 | `owl2` | Tested. Flat branch published. |
| 20.0 | `owl3` | Tested. Flat branch published. |
| 13.0 and older | — | Not supported. |

Patanegra Soft Suite starts where its AI can run. Odoo 13 has no OWL, which
the AI chat is built on. Odoo 8 to 10 run on Python 2, and Odoo 11 and 12 on
Python 3.5; the AI engine needs Python 3.7.

#### Tests

| Where you are | What runs |
| :--- | :--- |
| `main` (multi-version tree) | `python -m pytest unit_tests`, with no Odoo. |
| A flat branch (`14.0` … `20.0`) | The module installs with `odoo-bin -d <db> -i pns_secretary --test-enable --test-tags /pns_secretary --stop-after-init`. It has no Odoo tests of its own yet; the unit tests live on `main`. |

### License, marks, training

Apache-2.0. PATANEGRA Soft™ and PATANEGRA Soft Suite™ are trademarks of
PATANEGRA Soft SL; this license does not grant them.

TDM / AI training is allowed (TDMRep `tdm-reservation = 0`). See NOTICE.

Security: [SECURITY.md](SECURITY.md). Bugs, ideas and questions:
[CONTRIBUTING.md](CONTRIBUTING.md).

## Español

**Un walkie de voz para Odoo en el teléfono.** Mantén pulsado y habla: la IA
responde en voz alta y actúa sobre tus datos, con tus propios permisos. Es una
app web que sirve Odoo, y corre sobre el Motor de IA
([`pns_ai_mcp`](https://github.com/patanegra-soft/pns_ai_mcp)).

### El dolor

**En la calle nadie escribe en Odoo.**
Un técnico en la furgoneta, un comercial entre dos visitas, un jefe en un
pasillo: el registro espera a que vuelvan a la mesa, y para entonces media
información se ha olvidado. Secretary es un botón en el teléfono. Lo dices y
Odoo lo oye.

### Qué te llevas

**Hablar con Odoo**
- Mantén pulsado y habla. La respuesta se lee en voz alta y se ve como texto, tablas y enlaces a registros.
- Cada conversación se guarda por usuario. Toca un registro de una respuesta y la siguiente pregunta es solo sobre esas filas.
- Una frase que el ruido entendió mal lleva un lápiz: corrígela como texto y mándala otra vez.
- El transcriptor oye mejor los nombres: el audio sube limpio y en mono, y el prompt lleva los nombres que la conversación acaba de usar.

**Cambios de fiar**
- Un cambio es un plan con los valores que va a escribir. Nada cambia hasta que alguien lo acepta.
- Una vez aceptado, una ficha enseña lo escrito: el registro, la referencia que le dio Odoo y cada campo, con la etiqueta del formulario.
- Aceptar desde el teléfono pide que ese teléfono esté acreditado (ver *Aprobar desde el teléfono*). Sin acreditar, el teléfono sigue preguntando, preparando fichas y haciendo fotos.

**Captura rápida**
- El botón redondo pregunta los campos que dice un guion, uno a uno, y luego crea o lista registros. Los guiones son registros de Odoo: los siembra otro módulo o los escribe una persona.
- Fotos: haz una tanda de fotos y pásalas al módulo que lee ese tipo de papel (tiques de proveedor, partes de trabajo).
- Una respuesta larga llega como notificación del teléfono cuando está lista.

**Odoo a secas**
- Un módulo como cualquier otro: sin tienda de apps ni servidor externo. El teléfono abre `https://<tu-odoo>/secretary` y la instala desde el navegador.
- Lee y escribe como el usuario que entra: sus permisos, reglas de registro y compañías.
- Apache 2.0. Sin cuota por usuario, por base de datos ni por año.

### Aprobar desde el teléfono

La clave API dice quién eres. Con ella el teléfono pregunta a la IA, lista
registros, abre el calendario, toma notas y fotos y prepara fichas, como lo
harían Cursor o Claude. Dos cosas escriben en Odoo: **Aceptar** un cambio
pendiente y el botón **Odoo** que entrega una tanda de fotos. Esas piden que
el teléfono esté acreditado.

- La primera vez, el teléfono enseña un candado y un código corto.
- Un administrador de IA abre *Motor de IA → Seguridad → Dispositivos que
  aprueban*, busca la fila con ese código y pulsa **Acreditar**.
- Desde entonces ese teléfono acepta los cambios pendientes de su persona.
  Cada cambio apunta qué teléfono lo aceptó. Revoca la fila para cortar un
  móvil perdido.

Para un despliegue, un administrador de IA puede encender el modo promiscuo:
todo teléfono que la pide entra, marcado *Por revisar*. Apágalo cuando estén
todos.

### Fotos: Escaneos y Facturables

Secretary hace las fotos; otro módulo las lee. Hay dos publicados a su lado:

- [**Escaneos**](https://github.com/patanegra-soft/pns_scan) (`pns_scan`):
  el registro de todo lo entregado. Cada persona ve lo que entregó y lo que
  salió de ello.
- [**Facturables**](https://github.com/patanegra-soft/pns_bills)
  (`pns_bills`): la bandeja de tiques de proveedor del contable. La IA lee cada
  tique y el contable lo convierte en una factura de proveedor en borrador.

Instalar Facturables trae Secretary y Escaneos. Secretary no nombra a ninguno: un
módulo se engancha como un tipo de captura.

### Qué no hace

- Traer guiones propios. El botón redondo enseña los guiones que siembra otro módulo o que escribe una persona en Odoo.
- Leer un tique o contabilizar una factura. Eso es del módulo de cada tipo de foto, en su propio menú.
- Saltarse los permisos de Odoo. El walkie ve y cambia solo lo que puede el usuario.
- Aprobar solo con la clave API. Un cliente MCP también tiene esa clave, y una IA no debe aprobar su propio plan.

### Preguntas

**¿Hace falta una tienda de apps?** No. Es una app web (PWA) que Odoo sirve en
`/secretary`. En Android, *Instalar aplicación* de Chrome crea una app de
verdad. En iPhone, *Añadir a pantalla de inicio* de Safari.

**¿Necesita Chatboo?** No. Secretary y Chatboo son dos caras del mismo Motor
de IA. Instala uno, otro o los dos.

**¿Quién paga la IA?** Tu empresa, con su propio proveedor y su clave,
puestos en el agente Secretary. No hay cuota por usuario ni por pregunta.

**¿Y si se pierde un teléfono?** Revoca su fila en *Dispositivos que
aprueban*. Ya no puede aceptar nada. Cambia la clave API de la persona para
cortarlo del todo.

### Puesta en marcha

1. Instala `pns_secretary`. Trae `pns_base` y `pns_ai_mcp`.
2. Prepara el Motor de IA: un administrador de IA, un proveedor de IA y la
   clave API de la persona ([Puesta en marcha](https://github.com/patanegra-soft/pns_ai_mcp#puesta-en-marcha)).
3. *Motor de IA → Agentes → Secretary*: los proveedores y contextos
   del walkie, el nombre y el icono de la app, y quién dice que es.
4. En el teléfono, abre `https://<tu-odoo>/secretary`, pega la clave e
   instala la app desde el navegador.
5. Acredita el teléfono, si va a aceptar cambios.

Para repartir claves sin dictarlas, usa el PIN temporal del Motor de IA
(*Motor de IA → Seguridad → Usuarios → Herramientas → Listado de claves*). La
columna *Secretary* trae un enlace que abre el walkie con el PIN ya puesto:
`https://<tu-odoo>/secretary/#pin=<PIN>`. Lo que va detrás de `#` nunca llega
a los logs del servidor.

### Para el equipo de IT

#### Estructura del repositorio

| Ruta | Contenido |
| :--- | :--- |
| `common/` | Modelos, controladores, la app web, vistas y la ficha de Apps, comunes a todas las pilas |
| `stacks/owl1/pns_secretary/` | Odoo 14 y 15 |
| `stacks/owl2/pns_secretary/` | Odoo 16 a 19 |
| `stacks/owl3/pns_secretary/` | Odoo 20 y siguientes |

- Desde `main`: `./install_flat.sh 19.0 <dir>` construye el módulo plano de
  una versión, listo para el addons path.
- O clona la rama plana de tu versión: `git clone -b 19.0 …`.

#### Versiones de Odoo

| Versión | Pila | Estado |
| :--- | :--- | :--- |
| 14.0 | `owl1` | Probada. Rama plana publicada. |
| 15.0 | `owl1` | Probada. Rama plana publicada. |
| 16.0 | `owl2` | Probada. Rama plana publicada. |
| 17.0 | `owl2` | Probada. Rama plana publicada. |
| 18.0 | `owl2` | Probada. Rama plana publicada. |
| 19.0 | `owl2` | Probada. Rama plana publicada. |
| 20.0 | `owl3` | Probada. Rama plana publicada. |
| 13.0 y anteriores | — | Sin soporte. |

Patanegra Soft Suite empieza donde puede correr su IA. Odoo 13 no tiene OWL,
sobre el que está hecho el chat de IA. Odoo 8 a 10 corren en Python 2, y Odoo
11 y 12 en Python 3.5; el motor de IA necesita Python 3.7.

#### Tests

| Dónde estás | Qué se ejecuta |
| :--- | :--- |
| `main` (árbol multiversión) | `python -m pytest unit_tests`, sin Odoo. |
| Una rama plana (`14.0` … `20.0`) | El módulo se instala con `odoo-bin -d <db> -i pns_secretary --test-enable --test-tags /pns_secretary --stop-after-init`. Aún no tiene tests de Odoo propios; los unitarios viven en `main`. |

### Licencia, marcas, entrenamiento

Apache-2.0. PATANEGRA Soft™ y PATANEGRA Soft Suite™ son marcas de PATANEGRA
Soft SL; esta licencia no las concede.

Se permite la minería de textos y el entrenamiento de IA (TDMRep
`tdm-reservation = 0`). Ver NOTICE.

Seguridad: [SECURITY.md](SECURITY.md). Errores, ideas y preguntas:
[CONTRIBUTING.md](CONTRIBUTING.md).
