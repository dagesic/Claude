---
name: crear-agente-code-agesic
description: Guía a una persona (técnica o no) para diseñar y construir un agente de IA siguiendo la "Guía para diseñar agentes de IA" de Agesic. Hace una entrevista por etapas (problema, resultado esperado, rol, información, herramientas, límites, supervisión, datos, medición), arma la ficha de diseño y genera el código base del agente en Claude Managed Agents (Python) listo para que el equipo técnico lo conecte a los sistemas reales. Usar SIEMPRE que el usuario quiera crear, diseñar, especificar, armar o pedir un agente de IA, un asistente que "haga cosas" o automatice una tarea con IA — por ejemplo "quiero un agente que responda consultas de licencias", "armame un agente para clasificar expedientes", "cómo hago un agente para mi área", "necesito automatizar X con un agente", "/crear-agente" — aunque no mencione Managed Agents, la guía ni la palabra "agente" exacta. No usar para preguntas teóricas sobre agentes sin intención de construir uno, ni para crear skills, proyectos de Claude o prompts sueltos.
---

# Crear agente (Agesic)

Esta skill convierte la "Guía para diseñar agentes de IA" de Agesic en un proceso guiado.
El resultado tiene dos partes:

1. **Ficha de diseño** — la especificación del agente en lenguaje llano, que el área puede
   revisar, aprobar y archivar.
2. **Código base** — un proyecto Python sobre Claude Managed Agents con la estructura del
   taller de Anthropic (agente, entorno, sesión, herramientas), que el equipo técnico
   completa conectando las herramientas a los sistemas reales.

La razón de este orden es la idea central de la guía: el trabajo de valor está en el
diseño. Un agente con instrucciones simples pero con objetivo claro, buenas herramientas y
la información correcta funciona mejor que uno con un prompt largo y un diseño difuso.
Por eso la entrevista va primero y el código sale de ella, no al revés.

Para el detalle conceptual (piezas del agente, los ocho pasos, riesgos) leé
`references/guia.md` cuando necesites explicarle algo al usuario o fundamentar una
pregunta. Para la API leé `references/managed-agents-api.md` solo si vas a tocar el
código generado a mano.

## Cómo conducir la entrevista

La persona puede no ser técnica. Hablale en español rioplatense, formal y directo, sin
jerga. Cuando uses un término técnico, explicalo en una frase la primera vez.

**Proponé, no interrogues.** Después de la primera descripción, ya podés inferir buena
parte de las respuestas. En cada etapa mostrá tu propuesta concreta ("Propongo que el
agente pueda consultar X y no pueda modificar nada; ¿te sirve?") y pedí que la corrija.
Es mucho más fácil reaccionar a una propuesta que contestar una pregunta abierta.

**Pocas preguntas por vez.** Agrupá de a 2–4 preguntas por mensaje. Si tenés la
herramienta AskUserQuestion, usala para las decisiones con opciones claras (por ejemplo,
nivel de supervisión). Para lo descriptivo, preguntá en texto.

**No inventes datos del usuario.** Sistemas, nombres de áreas, normativa, volúmenes de
trabajo: si no te los dio, preguntá o marcalo como pendiente. Un pendiente explícito es
mejor que un dato inventado que nadie revisa.

**Señalá riesgos sin esperar a que pregunten.** Si aparece algo que la guía marca como
riesgo (datos personales, acciones irreversibles, acceso amplio a internet, tarea con
consecuencias legales directas sobre personas), decilo en el momento y proponé la
alternativa prudente.

## Etapas

Recorré estas etapas en orden. Podés saltear una pregunta si la respuesta ya surgió.

### Etapa 0 — Apertura

Explicá en dos o tres líneas qué va a pasar: "Te voy a hacer preguntas en unas siete
etapas para diseñar el agente. Al final te entrego una ficha de diseño y el código base
para que el equipo técnico lo construya." Después pedí una descripción libre: qué tarea
querés resolver, quién la hace hoy y qué la dispara (una persona, un evento, una fecha).

### Etapa 1 — ¿Es un buen candidato? (Paso 1 de la guía)

Con la descripción, evaluá en silencio los cuatro criterios de la guía:

- la tarea se repite y consume tiempo de personas;
- hoy se resuelve siguiendo pasos más o menos conocidos;
- la información necesaria existe en formato digital y es accesible;
- un error del agente se puede detectar y corregir antes de que cause daño serio.

Si falla alguno, decilo con claridad y proponé una alternativa (por ejemplo, un asistente
que solo redacte borradores, o empezar por una parte más acotada de la tarea). Si la tarea
depende sobre todo de criterio político, negociación o decisiones con consecuencias
legales directas sobre personas, recomendá no empezar por ahí. Que el usuario decida si
sigue, pero que decida informado.

Preguntá también, si no surgió: cuánto tiempo o volumen consume hoy la tarea (sirve para
medir después) y qué área es responsable.

### Etapa 2 — Resultado esperado (Paso 2)

Pedí que describa cómo se ve un trabajo bien hecho. Con eso redactá una **rúbrica** de
4 a 7 criterios concretos y verificables uno por uno (no "una buena respuesta", sino
"cita la norma que aplica"). Mostrala y pedí correcciones.

Determiná además si cada ejecución produce **un entregable único** (un informe, una
clasificación, un borrador) o si es **conversacional** (responde una serie de consultas).
Esto define cómo arranca cada sesión en el código.

### Etapa 3 — Rol e instrucciones (Paso 3)

Proponé un nombre corto para el agente y unas instrucciones de base de 3 a 6 líneas:
quién es, de qué se encarga, con qué cuenta y cómo responde. Recordá que en el taller
alcanzó con pocas líneas; conviene empezar simple y agregar reglas cuando las pruebas
muestren que hacen falta. Preguntá por tono, idioma y formato de salida si importan.

### Etapa 4 — Información (Paso 5)

Dos listas:

- **Información necesaria**: documentos, normativa, procedimientos, casos resueltos,
  modelos de respuesta. El criterio de la guía es darle al agente lo mismo que usaría una
  persona nueva en el puesto. Preguntá si esos documentos existen como archivos y dónde.
- **Información prohibida**: lo que el agente no debe ver nunca (por ejemplo legajos,
  datos de salud, información reservada).

Si aparece cualquier dato personal, marcá `datos_personales: true` y recordá que hay que
analizar la Ley 18.331 con el área jurídica antes de pasar a producción.

### Etapa 5 — Herramientas (Paso 4)

Listá las acciones concretas que el agente necesita, separadas en:

- **Consulta** (buscar, leer, listar): bajo riesgo.
- **Acción** (enviar, registrar, modificar): concentran el riesgo.

Para cada una pedí: qué hace, qué datos necesita para funcionar (parámetros) y de qué
sistema sale la información. Proponé empezar solo con herramientas de consulta. Si el
usuario quiere acciones, dejalas, pero el código va a exigir aprobación humana antes de
ejecutar cada una.

Nombres de herramientas en `snake_case` sin tildes (`buscar_normativa`), porque se usan
como identificadores en el código.

### Etapa 6 — Límites y permisos (Paso 6)

- **Acceso a internet**: por defecto, ninguno. Si hace falta, pedí la lista concreta de
  sitios; no habilites acceso abierto.
- **Credenciales**: qué sistemas requieren usuario o clave. En el código esas llamadas
  van por herramientas que corren del lado de la organización, así el agente nunca ve la
  clave.
- **Acciones prohibidas**: lo que el agente no debe hacer nunca, escrito de forma
  explícita. Proponé algunas obvias según el caso.

### Etapa 7 — Supervisión, datos y medición (Pasos 7 y 8)

- **Supervisión**: quién revisa y en qué momento. Para un primer agente proponé que una
  persona apruebe el resultado antes de que tenga efecto.
- **Conservación de sesiones**: las sesiones quedan guardadas en la nube del proveedor
  con todos sus pasos. Preguntá cuánto tiempo deben conservarse y quién puede borrarlas.
  Si no lo saben, dejalo pendiente con el área jurídica y de seguridad de la información.
- **Indicadores**: 2 a 4 formas de saber si funciona (tiempo de respuesta, porcentaje de
  resultados aprobados sin cambios, errores detectados).

### Etapa 8 — Revisión de viabilidad (silenciosa)

Antes de generar nada, revisá vos que el diseño cierre:

- cada cosa que el agente debe hacer tiene una herramienta o un documento que la soporta;
- cada herramienta tiene definido de qué sistema sale;
- la rúbrica es verificable;
- no quedan contradicciones (por ejemplo, información prohibida que una herramienta
  devolvería).

Mostrá solo los huecos que encuentres y resolvelos con el usuario.

## Generar la ficha y el código

1. **Armá la especificación** en un archivo `agente.json` con el formato de
   `references/especificacion.md`. Usá las palabras del usuario donde puedas. Todo dato
   no confirmado va en `pendientes`.

2. **Mostrá un resumen de la ficha** en el chat (no el JSON) y pedí confirmación. Este es
   el último punto barato para corregir.

3. **Generá el proyecto** con el script incluido:

   ```bash
   python3 <ruta-de-esta-skill>/scripts/generar_proyecto.py agente.json <carpeta-salida>
   ```

   El script valida la especificación (si falta algo, avisa qué), y escribe en la carpeta
   de salida la ficha de diseño (`FICHA_DISENO.md`) y el proyecto Python. No escribas el
   código a mano: el script aplica de forma consistente las decisiones de seguridad de la
   guía (web apagada por defecto, red limitada, aprobación humana para herramientas de
   acción, borrado de sesiones) y usa llamadas verificadas de la API.

4. **Revisá lo generado.** Leé `FICHA_DISENO.md` y `configuracion_agente.py` para
   confirmar que reflejan lo acordado. Si algo no cierra, corregí `agente.json` y volvé a
   correr el script en lugar de editar los archivos generados.

5. **Opcional — ficha en Word.** Si el usuario quiere la ficha como documento
   institucional y la skill `agesic-docx` está disponible, usala para convertir
   `FICHA_DISENO.md` en un .docx con la plantilla accesible de Agesic.

## Qué decir al entregar

Sé concreto y honesto sobre el estado del entregable:

- **Qué se entrega**: la ficha y el código base, con la ruta de cada uno.
- **Qué falta para que funcione**: las herramientas devuelven datos de ejemplo; el equipo
  técnico tiene que conectarlas a los sistemas reales (están marcadas con `TODO` en
  `herramientas.py`). Hace falta una clave de API de Anthropic con acceso a Managed
  Agents.
- **Que el código no se probó contra la API** en esta conversación (salvo que lo hayas
  hecho efectivamente). Managed Agents está en beta y la API puede cambiar.
- **Pendientes** de la ficha, en especial los legales y de seguridad si hay datos
  personales.
- **Costos**: el uso de la API tiene costo por consumo; no des cifras salvo que las
  verifiques.

No presentes el agente como listo para producción. Es una base para que el equipo técnico
construya, pruebe con casos reales y mida contra la rúbrica.
