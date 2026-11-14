# Guía para diseñar agentes de IA — resumen de referencia

Resumen de la guía de Agesic (versión 1.0, 2026), basada en el taller
"Ship your first Managed Agent" de Isabella He (Anthropic). Video: https://youtu.be/19HDQ9HppOA

## Qué es un agente

Un asistente conversacional responde. Un agente además actúa: recibe un objetivo, decide
pasos, usa herramientas (consultar una base, leer un archivo, revisar un sistema) y sigue
hasta llegar a un resultado.

Ejemplo del taller: ante una falla de un sistema, el agente revisa métricas, registros y
cambios recientes, descarta causas y entrega un diagnóstico (agotamiento del pool de base
de datos por una consulta introducida en un commit) con acciones recomendadas. No corrige
por su cuenta; una persona decide.

Evolución según la presentación: acceso directo al modelo (todo lo demás lo resolvía quien
construía) → Agent SDK (lógica del agente resuelta, infraestructura a cargo de cada
organización) → agentes gestionados (el proveedor opera la infraestructura; la
organización define qué hace el agente). Consecuencia: el trabajo de valor se desplaza al
diseño.

## Las piezas

| Pieza | Qué es | Qué decide el área |
|---|---|---|
| Agente (cerebro) | Instrucciones de base, modelo, herramientas y habilidades | Rol, tarea, herramientas necesarias |
| Entorno (manos) | Espacio donde ejecuta acciones, con permisos de red | A qué sistemas y sitios accede |
| Datos y contexto | Archivos e información entregada | Qué necesita y qué no debe ver |
| Herramientas | Acciones concretas | Qué consulta, qué modifica, qué requiere aprobación |
| Sesión | Cada caso o conversación; une agente y entorno; queda guardada | Cuánto se conserva y cuándo se borra |
| Eventos | Cada paso queda registrado y se ve en vivo | Quién revisa el registro |

Separar cerebro y manos: el agente no accede directamente a credenciales (seguridad) y
responde antes (la oradora citó más de 90 % de reducción del tiempo hasta la primera
respuesta en el percentil 95; cifra del proveedor, no verificada). Lección de diseño:
separar qué tiene que *saber* el agente de qué tiene que *poder hacer*; la segunda lista,
lo más corta posible.

## Los ocho pasos

1. **Elegir el problema.** Repetitivo, con pasos conocidos, información digital accesible,
   errores detectables y corregibles. Evitar tareas de criterio político, negociación o
   con consecuencias legales directas sobre personas.
2. **Resultado esperado.** Rúbrica de criterios verificables (la función *outcomes* del
   servicio permite que el agente itere contra ella).
3. **Instrucciones de base.** Quién es, de qué se encarga, con qué cuenta. Empezar simple.
4. **Herramientas.** Separar consulta (lectura) de acción (modificación); las de acción
   concentran el riesgo.
5. **Información y contexto.** Darle lo mismo que a una persona nueva en el puesto
   (procedimientos, normativa, casos resueltos, runbooks). La ingeniería de contexto es
   donde más tiempo se invierte.
6. **Límites y permisos.** Lista de sitios habilitados (resto bloqueado), credenciales en
   bóvedas (vaults) o del lado de la organización, sistemas internos por red privada,
   acciones prohibidas explícitas.
7. **Supervisión humana.** En un primer agente, una persona aprueba antes de que el
   resultado tenga efecto. Más autonomía, solo con evidencia de desempeño.
8. **Datos.** Las sesiones quedan en la nube del proveedor. Se pueden borrar (según la
   presentación, también se borran sus registros). Definir conservación y quién borra.

## Funciones avanzadas (para más adelante)

- Subagentes: un coordinador reparte trabajo entre agentes con su propio contexto.
- Memoria y *dreaming*: recuerda preferencias y correcciones; revisa su propia memoria.
- *Outcomes*: trabaja hasta cumplir una rúbrica.
- Vaults: credenciales guardadas por separado y por usuario.
- Webhooks: se activa ante eventos externos.
- Constructor en la consola: definir agentes y ver su actividad desde la web (no verificado
  cuánto permite sin programar).

## Riesgos a revisar en el sector público

- **Datos personales**: análisis de cumplimiento de la Ley 18.331 con el área jurídica.
- **Dónde se procesa la información**: por defecto, infraestructura del proveedor. Existe
  la opción de ejecutar las acciones en infraestructura propia (entornos *self-hosted*).
- **Errores del modelo**: puede equivocarse con seguridad aparente; supervisión y medición
  no son opcionales al inicio.
- **Exceso de permisos**: empezar con herramientas de solo lectura.
- **Dependencia del proveedor**: el diseño (rol, información, herramientas, límites) es
  reutilizable; la implementación técnica, en general, no.
- **Cifras del proveedor**: las mejoras de velocidad y productividad del taller son
  informadas por Anthropic, no verificadas de forma independiente.

## Lista de verificación

- Problema descrito y tiempo actual conocido.
- Rúbrica de resultado esperado.
- Información necesaria y prohibida identificada.
- Herramientas separadas en consulta y acción.
- Supervisión definida (quién y cuándo).
- Consulta al área jurídica y de seguridad de la información.
- Indicadores para evaluar si funciona.
