# Claude Managed Agents — llamadas usadas por el código generado (Python)

Verificadas contra la documentación del SDK de Anthropic vigente en noviembre de 2026.
Managed Agents está en beta: si una llamada falla, consultá la documentación oficial
(https://platform.claude.com/docs) o la skill `claude-api` si está disponible, en lugar de
adivinar. El SDK agrega solo el header beta `managed-agents-2026-04-01` en
`client.beta.{agents,environments,sessions}`.

## Flujo obligatorio

Agente y entorno se crean **una sola vez** (script de configuración) y se guardan sus IDs.
Cada ejecución crea una **sesión** que los referencia. Crear un agente por ejecución
acumula agentes huérfanos; para cambiar el agente se actualiza (nueva versión), no se crea
otro.

## Entorno

```python
environment = client.beta.environments.create(
    name="mi-entorno",
    config={
        "type": "cloud",
        "networking": {"type": "limited", "allowed_hosts": ["www.ejemplo.gub.uy"]},
    },
)
```

`limited` bloquea todo salvo `allowed_hosts`, `allow_package_managers`, `allow_mcp_servers`.
Con `limited` y sin hosts, las herramientas web no devuelven nada.

## Agente

```python
agent = client.beta.agents.create(
    name="Nombre",
    model="claude-opus-5-5",
    system="Instrucciones de base...",
    tools=[
        {
            "type": "agent_toolset_20260401",   # bash, read, write, edit, glob, grep, web_fetch, web_search
            "default_config": {"enabled": True, "permission_policy": {"type": "auto"}},
            "configs": [
                {"name": "web_fetch", "enabled": False},
                {"name": "web_search", "enabled": False},
            ],
        },
        {
            "type": "custom",                   # la ejecuta nuestro programa, no el contenedor
            "name": "buscar_normativa",
            "description": "...",
            "input_schema": {"type": "object", "properties": {...}, "required": [...]},
        },
    ],
)
# guardar agent.id y agent.version
```

## Archivos

```python
with open("datos/normativa.pdf", "rb") as f:
    archivo = client.beta.files.upload(file=f)
# en la sesión: {"type": "file", "file_id": archivo.id, "mount_path": "/normativa.pdf"}
# queda en /mnt/session/uploads/normativa.pdf, solo lectura
```

## Sesión, envío y streaming

```python
session = client.beta.sessions.create(
    agent={"type": "agent", "id": AGENT_ID, "version": AGENT_VERSION},
    environment_id=ENV_ID,
    title="...",
    resources=[...],
)

with client.beta.sessions.events.stream(session_id=session.id) as stream:
    client.beta.sessions.events.send(          # abrir el stream ANTES de enviar
        session_id=session.id,
        events=[{"type": "user.message", "content": [{"type": "text", "text": "..."}]}],
    )
    for event in stream:
        if event.type == "agent.message":
            ...  # event.content -> bloques con .type == "text"
        elif event.type == "agent.custom_tool_use":
            client.beta.sessions.events.send(session_id=session.id, events=[{
                "type": "user.custom_tool_result",
                "custom_tool_use_id": event.id,
                "content": [{"type": "text", "text": "resultado"}],
            }])
        elif event.type in ("agent.tool_use", "agent.mcp_tool_use") and event.evaluated_permission == "ask":
            client.beta.sessions.events.send(session_id=session.id, events=[{
                "type": "user.tool_confirmation", "tool_use_id": event.id, "result": "allow" | "deny",
            }])
        elif event.type == "session.status_idle":
            if event.stop_reason.type != "requires_action":
                break                           # no cortar en idle con requires_action
        elif event.type == "session.status_terminated":
            break
```

## Outcome (cuando la sesión produce un entregable único)

En lugar de `user.message`, enviar una sola vez:

```python
{"type": "user.define_outcome", "description": "...",
 "rubric": {"type": "text", "content": "- criterio 1\n- criterio 2"}, "max_iterations": 3}
```

## Archivos producidos y gestión de sesiones

```python
files = client.beta.files.list(scope_id=session.id, betas=["managed-agents-2026-04-01"])
client.beta.files.download(f.id).write_to_file(f.filename)

client.beta.sessions.list()
client.beta.sessions.retrieve(session_id=...)
client.beta.sessions.delete(session_id=...)     # borra la sesión
# archive() es permanente y no se usa como limpieza
```

Consola para ver una sesión: `https://platform.claude.com/workspaces/default/sessions/{session_id}`.
