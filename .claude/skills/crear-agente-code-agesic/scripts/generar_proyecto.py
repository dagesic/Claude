#!/usr/bin/env python3
"""Genera la ficha de diseño y el código base de un agente en Claude Managed Agents
a partir de una especificación `agente.json` (formato en references/especificacion.md).

Uso:
    python3 generar_proyecto.py agente.json carpeta_salida [--forzar]

Por qué existe: la entrevista produce decisiones de diseño; este script las traduce
siempre de la misma forma a código, aplicando las reglas de la guía (web apagada por
defecto, red limitada, aprobación humana para herramientas de acción, agente creado una
sola vez, borrado de sesiones) con llamadas de API verificadas. Escribir ese código a mano
en cada conversación es donde se cuelan errores.
"""

import json
import os
import re
import sys
from datetime import date

MODELO_POR_DEFECTO = "claude-opus-5-5"
TIPOS_PARAM = {"string", "integer", "number", "boolean"}
OBLIGATORIOS = [
    "nombre", "slug", "area", "problema", "resultado_esperado", "rubrica",
    "entregable_unico", "rol", "instrucciones", "informacion_necesaria",
    "supervision", "conservacion_datos", "datos_personales", "indicadores",
]


# ----------------------------------------------------------------------------
# Validación
# ----------------------------------------------------------------------------
def validar(spec):
    errores = []
    for campo in OBLIGATORIOS:
        if campo not in spec or spec[campo] in ("", None, []):
            errores.append(f"Falta el campo obligatorio '{campo}'.")
    if errores:
        return errores

    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", spec["slug"]):
        errores.append("'slug' debe tener solo minúsculas, números y guiones (sin tildes ni espacios).")
    if not isinstance(spec["rubrica"], list) or not (1 <= len(spec["rubrica"]) <= 15):
        errores.append("'rubrica' debe ser una lista de criterios (idealmente 3 a 10).")
    if not isinstance(spec["entregable_unico"], bool):
        errores.append("'entregable_unico' debe ser true o false.")
    if not isinstance(spec["datos_personales"], bool):
        errores.append("'datos_personales' debe ser true o false.")

    for i, info in enumerate(spec["informacion_necesaria"]):
        if not isinstance(info, dict) or not info.get("nombre"):
            errores.append(f"informacion_necesaria[{i}] debe ser un objeto con 'nombre'.")

    nombres = set()
    for i, h in enumerate(spec.get("herramientas", [])):
        ref = f"herramientas[{i}]"
        n = h.get("nombre", "")
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", n):
            errores.append(f"{ref}: 'nombre' debe ser snake_case sin tildes (ej. buscar_normativa).")
        if n in nombres:
            errores.append(f"{ref}: nombre de herramienta repetido '{n}'.")
        nombres.add(n)
        if n in {"bash", "read", "write", "edit", "glob", "grep", "web_fetch", "web_search"}:
            errores.append(f"{ref}: '{n}' choca con una herramienta integrada; usá otro nombre.")
        if h.get("tipo") not in ("consulta", "accion"):
            errores.append(f"{ref}: 'tipo' debe ser 'consulta' o 'accion'.")
        for campo in ("descripcion", "sistema_origen"):
            if not h.get(campo):
                errores.append(f"{ref}: falta '{campo}'.")
        for j, p in enumerate(h.get("parametros", [])):
            if not re.fullmatch(r"[a-z][a-z0-9_]*", p.get("nombre", "")):
                errores.append(f"{ref}.parametros[{j}]: 'nombre' debe ser snake_case.")
            if p.get("tipo", "string") not in TIPOS_PARAM:
                errores.append(f"{ref}.parametros[{j}]: 'tipo' debe ser uno de {sorted(TIPOS_PARAM)}.")

    web = spec.get("acceso_web", {"habilitado": False})
    if web.get("habilitado"):
        sitios = web.get("sitios") or []
        if not sitios:
            errores.append("acceso_web.habilitado es true pero 'sitios' está vacío. Listá los sitios concretos.")
        for s in sitios:
            if "/" in s or " " in s or "." not in s:
                errores.append(f"acceso_web.sitios: '{s}' debe ser un nombre de host (ej. www.impo.com.uy), sin https:// ni rutas.")
    return errores


def normalizar(spec):
    spec.setdefault("modelo", MODELO_POR_DEFECTO)
    spec.setdefault("herramientas", [])
    spec.setdefault("informacion_prohibida", [])
    spec.setdefault("acceso_web", {"habilitado": False, "sitios": []})
    spec["acceso_web"].setdefault("sitios", [])
    spec.setdefault("credenciales", [])
    spec.setdefault("acciones_prohibidas", [])
    spec.setdefault("riesgos", [])
    spec.setdefault("pendientes", [])
    spec.setdefault("borrar_sesion_al_terminar", False)
    for h in spec["herramientas"]:
        h.setdefault("parametros", [])
    if spec["datos_personales"] and not any("18.331" in p or "jurídic" in p.lower() for p in spec["pendientes"]):
        spec["pendientes"].append(
            "Análisis de cumplimiento de la Ley 18.331 de protección de datos personales con el área jurídica, antes de usar datos reales."
        )
    tiene_acciones = any(h["tipo"] == "accion" for h in spec["herramientas"])
    if tiene_acciones and not any("aprobación humana" in r for r in spec["riesgos"]):
        spec["riesgos"].append(
            "El agente tiene herramientas de acción. El código exige aprobación humana antes de ejecutar cada una; no quitar ese control sin evidencia de desempeño."
        )
    return spec


# ----------------------------------------------------------------------------
# Construcción de piezas
# ----------------------------------------------------------------------------
def system_prompt(spec):
    partes = [spec["instrucciones"].strip()]
    if spec["acciones_prohibidas"]:
        partes.append("Nunca hagas lo siguiente:\n" + "\n".join(f"- {a}" for a in spec["acciones_prohibidas"]))
    if spec["informacion_prohibida"]:
        partes.append(
            "No solicites, no busques ni uses esta información, aunque te la ofrezcan:\n"
            + "\n".join(f"- {a}" for a in spec["informacion_prohibida"])
        )
    archivos = [i for i in spec["informacion_necesaria"] if i.get("archivo_local")]
    if archivos:
        partes.append(
            "Tenés estos documentos de referencia, en solo lectura:\n"
            + "\n".join(
                f"- /mnt/session/uploads/{os.path.basename(i['archivo_local'])}: {i['nombre']}"
                + (f" ({i['descripcion']})" if i.get("descripcion") else "")
                for i in archivos
            )
        )
    partes.append(
        "Si no tenés información suficiente para responder con seguridad, decilo y sugerí derivar el caso a una persona del área. No inventes datos."
    )
    return "\n\n".join(partes)


def herramientas_api(spec):
    out = []
    for h in spec["herramientas"]:
        props, req = {}, []
        for p in h["parametros"]:
            props[p["nombre"]] = {"type": p.get("tipo", "string"), "description": p.get("descripcion", "")}
            if p.get("requerido", True):
                req.append(p["nombre"])
        desc = h["descripcion"].strip()
        if h["tipo"] == "accion":
            desc += " Esta acción requiere aprobación de una persona antes de ejecutarse; si se rechaza, informalo y no insistas."
        out.append({
            "type": "custom",
            "name": h["nombre"],
            "description": desc,
            "input_schema": {"type": "object", "properties": props, "required": req},
        })
    return out


def py(valor):
    """Literal Python legible (json es compatible salvo true/false/null)."""
    texto = json.dumps(valor, ensure_ascii=False, indent=4)
    return texto.replace(": true", ": True").replace(": false", ": False").replace(": null", ": None")


def lista_md(items, vacio="Ninguno."):
    return "\n".join(f"- {x}" for x in items) if items else vacio


# ----------------------------------------------------------------------------
# Archivos generados
# ----------------------------------------------------------------------------
def gen_ficha(spec):
    herr = spec["herramientas"]
    filas = "\n".join(
        f"| `{h['nombre']}` | {'Consulta' if h['tipo'] == 'consulta' else 'Acción (requiere aprobación)'} | {h['descripcion']} | {h['sistema_origen']} |"
        for h in herr
    ) or "| N/A | N/A | Sin herramientas propias | N/A |"
    info = "\n".join(
        f"- **{i['nombre']}**" + (f". {i['descripcion']}" if i.get("descripcion") else "")
        + (f" Archivo: `{i['archivo_local']}`." if i.get("archivo_local") else " (sin archivo cargado todavía)")
        for i in spec["informacion_necesaria"]
    )
    web = spec["acceso_web"]
    web_txt = ("Habilitado solo para: " + ", ".join(web["sitios"])) if web.get("habilitado") else "Sin acceso a internet."
    return f"""# Ficha de diseño del agente: {spec['nombre']}

- **Área responsable:** {spec['area']}
- **Solicitado por:** {spec.get('responsable') or 'Sin dato'}
- **Fecha:** {date.today().isoformat()}
- **Modelo:** `{spec['modelo']}`
- **Elaborada según:** Guía para diseñar agentes de IA (Agesic, v1.0)

## 1. Problema

{spec['problema']}

**Situación actual:** {spec.get('situacion_actual') or 'Sin dato.'}

**Qué inicia cada ejecución:** {spec.get('disparador') or 'Sin dato.'}

## 2. Resultado esperado

{spec['resultado_esperado']}

**Rúbrica** (criterios para evaluar cada resultado):

{lista_md(spec['rubrica'])}

**Modo de trabajo:** {'Cada sesión produce un entregable único, que el agente revisa contra la rúbrica antes de terminar.' if spec['entregable_unico'] else 'Conversacional: responde una serie de consultas dentro de la misma sesión.'}

## 3. Rol e instrucciones

**Rol:** {spec['rol']}

**Instrucciones de base:**

> {spec['instrucciones'].strip().replace(chr(10), chr(10) + '> ')}

## 4. Información

**Necesaria:**

{info}

**Prohibida:**

{lista_md(spec['informacion_prohibida'])}

## 5. Herramientas

| Herramienta | Tipo | Qué hace | Sistema de origen |
|---|---|---|---|
{filas}

## 6. Límites y permisos

- **Acceso a internet:** {web_txt}
- **Credenciales necesarias:** {', '.join(spec['credenciales']) if spec['credenciales'] else 'Ninguna identificada.'} Las llamadas autenticadas se hacen desde las herramientas propias, del lado de la organización; el agente no ve las claves.

**Acciones prohibidas:**

{lista_md(spec['acciones_prohibidas'])}

## 7. Supervisión y datos

- **Supervisión humana:** {spec['supervision']}
- **Conservación de sesiones:** {spec['conservacion_datos']}
- **Datos personales:** {'Sí. Requiere análisis de la Ley 18.331 antes de usar datos reales.' if spec['datos_personales'] else 'No previstos.'}

## 8. Medición

{lista_md(spec['indicadores'])}

## 9. Riesgos identificados

{lista_md(spec['riesgos'], 'Ninguno adicional a los generales de la guía.')}

## 10. Pendientes

{lista_md(spec['pendientes'], 'Ninguno.')}
"""


def gen_configuracion(spec):
    archivos = [
        {"nombre": i["nombre"], "archivo_local": i["archivo_local"],
         "mount_path": "/" + os.path.basename(i["archivo_local"])}
        for i in spec["informacion_necesaria"] if i.get("archivo_local")
    ]
    tipos = {h["nombre"]: h["tipo"] for h in spec["herramientas"]}
    rubrica_txt = "\n".join(f"- {c}" for c in spec["rubrica"])
    return f'''"""Configuración del agente "{spec['nombre']}".

Generado desde agente.json. Para cambiar el diseño, editá agente.json y volvé a generar
el proyecto; si cambiás este archivo a mano, mantené la ficha de diseño actualizada.
"""

NOMBRE = {py(spec['nombre'])}
SLUG = {py(spec['slug'])}
MODELO = {py(spec['modelo'])}

SYSTEM_PROMPT = {py(system_prompt(spec))}

# Herramientas propias: las ejecuta este programa (ver herramientas.py), no el contenedor.
HERRAMIENTAS = {py(herramientas_api(spec))}

# "consulta" se ejecuta directo; "accion" pide aprobación humana antes de ejecutarse.
TIPO_HERRAMIENTA = {py(tipos)}

ACCESO_WEB = {spec['acceso_web'].get('habilitado', False)}
SITIOS_PERMITIDOS = {py(spec['acceso_web'].get('sitios', []))}

# Documentos de referencia que se suben y montan en cada sesión (solo lectura).
ARCHIVOS = {py(archivos)}

ENTREGABLE_UNICO = {spec['entregable_unico']}
DESCRIPCION_RESULTADO = {py(spec['resultado_esperado'])}
RUBRICA = {py(rubrica_txt)}

BORRAR_SESION_AL_TERMINAR = {spec['borrar_sesion_al_terminar']}
'''


def gen_herramientas(spec):
    funciones = []
    for h in spec["herramientas"]:
        obligatorios = [p["nombre"] for p in h["parametros"] if p.get("requerido", True)]
        opcionales = [p["nombre"] + "=None" for p in h["parametros"] if not p.get("requerido", True)]
        params = ", ".join(obligatorios + opcionales)
        firma = f"def {h['nombre']}({params + ', ' if params else ''}**_extra):"
        doc_params = "\n".join(
            f"        {p['nombre']} ({p.get('tipo', 'string')}): {p.get('descripcion', '')}" for p in h["parametros"]
        ) or "        (sin parámetros)"
        eco = ", ".join('"' + p["nombre"] + '": ' + p["nombre"] for p in h["parametros"])
        descripcion_doc = h["descripcion"].replace('"' * 3, "'" * 3)
        funciones.append(f'''
{firma}
    """{descripcion_doc}

    Tipo: {h['tipo']}. Sistema de origen: {h['sistema_origen']}.
    Parámetros:
{doc_params}
    """
    # TODO(equipo técnico): conectar con "{h['sistema_origen']}".
    # Las credenciales se leen acá (variables de entorno o gestor de secretos);
    # el agente nunca las ve. Devolver texto o un dict serializable.
    return {{
        "aviso": "DATOS DE EJEMPLO: herramienta sin conectar a {h['sistema_origen']}.",
        "entrada_recibida": {{{eco}}},
    }}
''')
    registro = ",\n".join(f'    "{h["nombre"]}": {h["nombre"]}' for h in spec["herramientas"])
    return f'''"""Herramientas propias del agente "{spec['nombre']}".

Cada función corresponde a una herramienta declarada en configuracion_agente.HERRAMIENTAS.
Hoy devuelven datos de ejemplo. El equipo técnico tiene que reemplazar cada TODO por la
conexión real al sistema de origen.
"""

import json
{"".join(funciones)}

REGISTRO = {{
{registro}
}}


def ejecutar_herramienta(nombre: str, entrada: dict) -> str:
    """Ejecuta una herramienta y devuelve el resultado como texto para el agente."""
    funcion = REGISTRO.get(nombre)
    if funcion is None:
        return f"Error: la herramienta '{{nombre}}' no existe."
    try:
        resultado = funcion(**(entrada or {{}}))
    except Exception as e:  # el agente recibe el error y puede reintentar o avisar
        return f"Error al ejecutar '{{nombre}}': {{e}}"
    return resultado if isinstance(resultado, str) else json.dumps(resultado, ensure_ascii=False)
'''


CONFIGURAR = '''"""Configuración única: crea el entorno y el agente en Claude Managed Agents.

Se ejecuta UNA vez. Guarda los IDs en ids_agente.json, que usan los demás scripts.
Crear un agente nuevo en cada ejecución acumula agentes huérfanos, por eso este script
se niega a correr si ya existe ids_agente.json.

Uso:  python configurar.py
"""

import json
import os
import sys

import anthropic

import configuracion_agente as cfg

IDS = "ids_agente.json"


def main():
    if os.path.exists(IDS):
        sys.exit(
            f"Ya existe {IDS}: el agente ya fue creado. Para cambiar su configuración, "
            "actualizalo desde la consola de Claude o con agents.update (crea una versión nueva). "
            f"Borrá {IDS} solo si querés crear un agente nuevo desde cero."
        )

    client = anthropic.Anthropic()  # usa ANTHROPIC_API_KEY o el perfil de `ant auth login`

    networking = {"type": "limited"}
    if cfg.ACCESO_WEB and cfg.SITIOS_PERMITIDOS:
        networking["allowed_hosts"] = cfg.SITIOS_PERMITIDOS

    environment = client.beta.environments.create(
        name=f"{cfg.SLUG}-entorno",
        config={"type": "cloud", "networking": networking},
    )
    print("Entorno creado:", environment.id)

    web = [{"name": "web_fetch", "enabled": cfg.ACCESO_WEB}, {"name": "web_search", "enabled": cfg.ACCESO_WEB}]
    if cfg.ACCESO_WEB:
        for c in web:
            c["allowed_domains"] = cfg.SITIOS_PERMITIDOS

    agent = client.beta.agents.create(
        name=cfg.NOMBRE,
        model=cfg.MODELO,
        system=cfg.SYSTEM_PROMPT,
        tools=[
            {
                "type": "agent_toolset_20260401",
                "default_config": {"enabled": True, "permission_policy": {"type": "auto"}},
                "configs": web,
            },
            *cfg.HERRAMIENTAS,
        ],
    )
    print("Agente creado:", agent.id, "versión", agent.version)

    archivos = []
    for a in cfg.ARCHIVOS:
        if not os.path.exists(a["archivo_local"]):
            print(f"AVISO: no existe {a['archivo_local']} ({a['nombre']}); se omite. Cargalo y volvé a subirlo.")
            continue
        with open(a["archivo_local"], "rb") as f:
            subido = client.beta.files.upload(file=f)
        archivos.append({"file_id": subido.id, "mount_path": a["mount_path"], "nombre": a["nombre"]})
        print("Archivo subido:", a["archivo_local"], "->", subido.id)

    with open(IDS, "w", encoding="utf-8") as f:
        json.dump(
            {"agent_id": agent.id, "agent_version": agent.version, "environment_id": environment.id, "archivos": archivos},
            f, indent=2, ensure_ascii=False,
        )
    print(f"IDs guardados en {IDS}.")


if __name__ == "__main__":
    main()
'''


EJECUTAR = '''"""Ejecuta una sesión del agente.

Uso:
    python ejecutar.py "texto del pedido"
    python ejecutar.py            (pide el texto por teclado)

Muestra en vivo lo que hace el agente, ejecuta las herramientas propias y pide
aprobación humana para las herramientas de acción.
"""

import json
import os
import sys

import anthropic

import configuracion_agente as cfg
from herramientas import ejecutar_herramienta

IDS = "ids_agente.json"
INTERACTIVO = sys.stdin.isatty()


def aprobar(descripcion: str) -> bool:
    """Supervisión humana. Sin terminal interactiva, se rechaza por defecto."""
    if not INTERACTIVO:
        print(f"\\n[RECHAZADO automáticamente, no hay una persona para aprobar] {descripcion}")
        return False
    resp = input(f"\\n¿Aprobás esta acción? {descripcion}\\n[s/N] ").strip().lower()
    return resp in ("s", "si", "sí")


def cargar_ids():
    if not os.path.exists(IDS):
        sys.exit(f"No existe {IDS}. Ejecutá primero: python configurar.py")
    with open(IDS, encoding="utf-8") as f:
        return json.load(f)


def evento_inicial(texto: str) -> dict:
    if cfg.ENTREGABLE_UNICO:
        # El agente itera contra la rúbrica hasta cumplirla (o hasta max_iterations).
        return {
            "type": "user.define_outcome",
            "description": f"{cfg.DESCRIPCION_RESULTADO}\\n\\nPedido: {texto}\\n"
                           "Guardá el entregable final en /mnt/session/outputs/.",
            "rubric": {"type": "text", "content": cfg.RUBRICA},
            "max_iterations": 3,
        }
    return {"type": "user.message", "content": [{"type": "text", "text": texto}]}


def descargar_salidas(client, session_id):
    os.makedirs("salidas", exist_ok=True)
    archivos = client.beta.files.list(scope_id=session_id, betas=["managed-agents-2026-04-01"])
    for f in archivos.data:
        destino = os.path.join("salidas", f.filename)
        client.beta.files.download(f.id).write_to_file(destino)
        print("Archivo producido:", destino)


def main():
    ids = cargar_ids()
    texto = " ".join(sys.argv[1:]).strip() or input("Pedido para el agente: ").strip()
    if not texto:
        sys.exit("No se ingresó ningún pedido.")

    client = anthropic.Anthropic()
    session = client.beta.sessions.create(
        agent={"type": "agent", "id": ids["agent_id"], "version": ids["agent_version"]},
        environment_id=ids["environment_id"],
        title=texto[:80],
        resources=[{"type": "file", "file_id": a["file_id"], "mount_path": a["mount_path"]} for a in ids["archivos"]],
    )
    print(f"Sesión {session.id}")
    print(f"Ver en la consola: https://platform.claude.com/workspaces/default/sessions/{session.id}\\n")

    # Abrir el stream ANTES de enviar el pedido, para no perder los primeros eventos.
    with client.beta.sessions.events.stream(session_id=session.id) as stream:
        client.beta.sessions.events.send(session_id=session.id, events=[evento_inicial(texto)])
        for event in stream:
            if event.type == "agent.message":
                for block in event.content:
                    if block.type == "text":
                        print(block.text, end="", flush=True)

            elif event.type == "agent.custom_tool_use":
                tipo = cfg.TIPO_HERRAMIENTA.get(event.name, "accion")
                print(f"\\n[herramienta] {event.name} {json.dumps(event.input, ensure_ascii=False)}")
                if tipo == "accion" and not aprobar(f"{event.name}({json.dumps(event.input, ensure_ascii=False)})"):
                    resultado = "La persona responsable rechazó esta acción. No la ejecutes; informá y continuá sin ella."
                else:
                    resultado = ejecutar_herramienta(event.name, event.input)
                client.beta.sessions.events.send(session_id=session.id, events=[{
                    "type": "user.custom_tool_result",
                    "custom_tool_use_id": event.id,
                    "content": [{"type": "text", "text": resultado}],
                }])

            elif event.type in ("agent.tool_use", "agent.mcp_tool_use") and event.evaluated_permission == "ask":
                ok = aprobar(f"herramienta integrada '{event.name}'")
                client.beta.sessions.events.send(session_id=session.id, events=[{
                    "type": "user.tool_confirmation",
                    "tool_use_id": event.id,
                    "result": "allow" if ok else "deny",
                }])

            elif event.type == "session.status_idle":
                if event.stop_reason.type == "requires_action":
                    continue  # espera una respuesta nuestra; seguir escuchando
                if not cfg.ENTREGABLE_UNICO and INTERACTIVO:
                    siguiente = input("\\n\\nTu respuesta (Enter vacío para terminar): ").strip()
                    if siguiente:
                        client.beta.sessions.events.send(session_id=session.id, events=[
                            {"type": "user.message", "content": [{"type": "text", "text": siguiente}]}
                        ])
                        continue
                break

            elif event.type == "session.status_terminated":
                print("\\nLa sesión terminó.")
                break

    print()
    descargar_salidas(client, session.id)

    if cfg.BORRAR_SESION_AL_TERMINAR and aprobar(f"borrar la sesión {session.id} y su registro"):
        client.beta.sessions.delete(session_id=session.id)
        print("Sesión borrada.")


if __name__ == "__main__":
    main()
'''


SESIONES = '''"""Gestión de sesiones guardadas.

Uso:
    python sesiones.py listar
    python sesiones.py borrar <session_id>

Borrar elimina la sesión y su registro. No se usa archive(), que es permanente.
"""

import sys

import anthropic


def main():
    client = anthropic.Anthropic()
    if len(sys.argv) >= 2 and sys.argv[1] == "listar":
        for s in client.beta.sessions.list():
            print(s.id, s.status, getattr(s, "title", "") or "")
    elif len(sys.argv) == 3 and sys.argv[1] == "borrar":
        confirm = input(f"¿Borrar la sesión {sys.argv[2]}? No se puede deshacer. [s/N] ").strip().lower()
        if confirm in ("s", "si", "sí"):
            client.beta.sessions.delete(session_id=sys.argv[2])
            print("Sesión borrada.")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
'''


def gen_readme(spec):
    herr = "\n".join(
        f"- `{h['nombre']}` ({h['tipo']}): conectar con **{h['sistema_origen']}**." for h in spec["herramientas"]
    ) or "- El agente no tiene herramientas propias."
    archivos = "\n".join(
        f"- `{i['archivo_local']}`: {i['nombre']}" for i in spec["informacion_necesaria"] if i.get("archivo_local")
    ) or "- No hay archivos declarados. Si el agente necesita documentos, agregalos en `agente.json` (campo `archivo_local`) y regenerá."
    return f"""# {spec['nombre']}

Código base generado con la skill `crear-agente-code-agesic` a partir de `FICHA_DISENO.md`.
Usa Claude Managed Agents (beta) con el SDK de Python de Anthropic.

**Estado:** base para desarrollo. Las herramientas devuelven datos de ejemplo y el código
no fue probado contra la API al generarse. No usar con datos reales hasta completar los
pendientes de la ficha.

## Estructura

| Archivo | Qué hace |
|---|---|
| `FICHA_DISENO.md` | Especificación aprobada por el área. Es la fuente de verdad del diseño. |
| `agente.json` | La misma especificación en formato estructurado; se usa para regenerar el proyecto. |
| `configuracion_agente.py` | Modelo, instrucciones, herramientas, acceso web, rúbrica. |
| `herramientas.py` | Implementación de las herramientas propias (completar los `TODO`). |
| `configurar.py` | Crea entorno y agente **una sola vez** y guarda los IDs en `ids_agente.json`. |
| `ejecutar.py` | Abre una sesión, muestra la actividad en vivo y pide aprobación para acciones. |
| `sesiones.py` | Lista y borra sesiones guardadas. |

## Puesta en marcha

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...        # o `ant auth login`
python configurar.py                # una sola vez
python ejecutar.py "pedido de prueba"
```

## Qué tiene que completar el equipo técnico

1. Conectar cada herramienta en `herramientas.py`:
{herr}
2. Cargar los documentos de referencia antes de `configurar.py`:
{archivos}
3. Probar con casos reales y medir contra la rúbrica de la ficha.
4. Resolver los pendientes de la sección 10 de la ficha.

## Decisiones de diseño aplicadas

- **Agente creado una vez.** `configurar.py` se niega a correr si ya existe `ids_agente.json`. Para cambiar el agente, actualizarlo (genera una versión nueva), no crear otro.
- **Internet:** {'habilitado solo para ' + ', '.join(spec['acceso_web']['sitios']) if spec['acceso_web'].get('habilitado') else 'apagado (red `limited` sin hosts, `web_search` y `web_fetch` desactivadas)'}.
- **Herramientas propias del lado de la organización.** Se declaran como `custom`: las ejecuta `ejecutar.py`, así las credenciales nunca entran al contenedor del agente.
- **Aprobación humana** para toda herramienta de tipo `accion` y para cualquier herramienta integrada que el servidor no pueda evaluar. Sin terminal interactiva, se rechaza por defecto.
- **Inicio de sesión:** {'`user.define_outcome` con la rúbrica, porque cada sesión produce un entregable único.' if spec['entregable_unico'] else '`user.message`, conversacional.'}
- **Datos:** sesiones guardadas en la nube del proveedor. {'Al terminar se ofrece borrarlas.' if spec['borrar_sesion_al_terminar'] else 'Se borran con `sesiones.py borrar`.'} Política de conservación: {spec['conservacion_datos']}

## Referencias

- Documentación de Managed Agents: https://platform.claude.com/docs
- Taller de origen: https://youtu.be/19HDQ9HppOA
"""


# ----------------------------------------------------------------------------
def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    forzar = "--forzar" in sys.argv
    if len(args) != 2:
        sys.exit("Uso: generar_proyecto.py agente.json carpeta_salida [--forzar]")
    ruta_spec, salida = args

    with open(ruta_spec, encoding="utf-8") as f:
        try:
            spec = json.load(f)
        except json.JSONDecodeError as e:
            sys.exit(f"agente.json no es JSON válido: {e}")

    errores = validar(spec)
    if errores:
        print("La especificación tiene problemas:")
        for e in errores:
            print(" -", e)
        sys.exit(1)
    spec = normalizar(spec)

    if os.path.exists(os.path.join(salida, "ids_agente.json")) and not forzar:
        print("AVISO: la carpeta ya tiene ids_agente.json (agente creado). Se regenera el código pero se conservan los IDs.")
    os.makedirs(os.path.join(salida, "datos"), exist_ok=True)

    archivos = {
        "FICHA_DISENO.md": gen_ficha(spec),
        "README.md": gen_readme(spec),
        "configuracion_agente.py": gen_configuracion(spec),
        "herramientas.py": gen_herramientas(spec),
        "configurar.py": CONFIGURAR,
        "ejecutar.py": EJECUTAR,
        "sesiones.py": SESIONES,
        "requirements.txt": "anthropic\n",
        ".gitignore": ".env\n.venv/\n__pycache__/\nsalidas/\n",
        "agente.json": json.dumps(spec, ensure_ascii=False, indent=2) + "\n",
    }
    for nombre, contenido in archivos.items():
        with open(os.path.join(salida, nombre), "w", encoding="utf-8") as f:
            f.write(contenido)

    # Validación de sintaxis del código generado
    import py_compile
    for nombre in archivos:
        if nombre.endswith(".py"):
            py_compile.compile(os.path.join(salida, nombre), doraise=True)

    print(f"Proyecto generado en {salida}/")
    for nombre in archivos:
        print("  -", nombre)
    if spec["pendientes"]:
        print(f"Pendientes registrados en la ficha: {len(spec['pendientes'])}")


if __name__ == "__main__":
    main()
