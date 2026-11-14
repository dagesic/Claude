# Ship your first Managed Agent — Transcripción traducida al español

- **Video:** https://youtu.be/19HDQ9HppOA
- **Canal:** Claude (Anthropic)
- **Duración:** 37:09
- **Oradora:** Isabella He, Member of Technical Staff, equipo de Applied AI de Anthropic
- **Contexto:** taller presentado en el evento "Code with Claude" de Londres

## Notas sobre esta transcripción

- La fuente son los subtítulos automáticos en inglés de YouTube; el video no tiene subtítulos cargados por el autor. Los subtítulos automáticos cometen errores sistemáticos con nombres propios, que se corrigieron en la traducción ("Cloud" → Claude, "Entropic" → Anthropic, "manage agents" → Managed Agents).
- En algunos tramos los subtítulos automáticos cortan frases, sobre todo mientras la oradora hace la demostración en pantalla. Esos cortes se marcan como **[frase incompleta en el original]**.
- Las marcas de tiempo son aproximadas, en bloques de unos 30 segundos.
- Se dejaron en inglés los términos técnicos de uso habitual (harness, agent loop, runbook, streaming, webhook, etc.). "SRE" es *site reliability engineering* (ingeniería de confiabilidad de sitios).
- La transcripción original en inglés está en `ship-your-first-managed-agent_en.md`.

---

## 1. Presentación y agenda

**[00:00:15]** [música] Bien. Hola a todos. Es un gusto verlos hoy acá en esta sesión sobre cómo poner en producción su primer Managed Agent. Empecemos. Mi nombre es Isabella He. Soy Member of Technical Staff en Anthropic, en el equipo de Applied AI. Ese equipo está en la intersección entre producto, investigación y clientes, lo que significa que contribuyo internamente a productos de Anthropic como Claude Code y nuestros harnesses de Claude, y también trabajo

**[00:00:45]** con clientes externos que construyen sobre Claude y sobre nuestros harnesses. Mi objetivo hoy es que trabajen de forma práctica construyendo sobre Managed Agents, que entiendan cómo funciona el harness por dentro y que queden preparados para poner en producción su primer agente de gestión de respuesta a incidentes. Un repaso rápido de la agenda. Primero vamos a hacer un breve repaso de Claude Managed Agents. Quiero explicarles un poco cómo funciona este harness por dentro y qué lo hace tan especial. Nuestro equipo pensó mucho el diseño arquitectónico de Claude Managed

**[00:01:16]** Agents para que funcione de forma confiable con agentes listos para producción. Así que quiero explicarles un poco cómo funciona, para que cuando pasemos a la segunda parte, que es el taller práctico, entiendan qué significa para sus agentes, por dentro, cada una de las primitivas que van a construir. Durante la mayor parte de la sesión quiero que tengan las laptops abiertas, construyendo a la par mía, trabajando dentro de un repositorio, para que puedan levantar un agente de respuesta a incidentes que funcione. Por último, vamos a hablar un poco de

**[00:01:47]** lo que hay más allá de lo básico. Esta es la primera de varias sesiones sobre Claude Managed Agents que van a construir sobre esta. En particular, justo después de esta creo que hay otra sesión sobre *dreaming*, que es una de mis funcionalidades nuevas favoritas de Claude Managed Agents, para agentes que se automejoran y con memoria integrada en el harness. Los invito a profundizar en todo lo demás que trae la herramienta después de que hoy los dejemos bien encaminados con esta introducción.

## 2. Cómo llegamos a Claude Managed Agents

Primero veamos un poco cómo llegamos a Claude Managed Agents. Cuando lanzamos el primer

**[00:02:18]** Claude, allá por 2023, lanzamos una Messages API junto con el acceso a Claude. Eso daba acceso directo a todos los modelos Claude. Fue la primera forma en que la gente pudo construir programáticamente sobre Claude; básicamente daba una forma de enviar tokens y recibir tokens de nuestros modelos. Eso también implicaba que quienes construían sobre los modelos Claude tenían que implementar ellos mismos todas las primitivas: gestión de contexto, el agent loop propiamente dicho, compactación, etc. Todas las

**[00:02:49]** primitivas necesarias para que el agente funcione. Cuando los modelos eran menos inteligentes, en los primeros tiempos, digamos 2023, algunas de esas primitivas eran mucho más simples, porque los agentes sencillamente podían hacer menos. Pero a medida que evolucionamos hasta hoy, con modelos más inteligentes y agentes capaces de encarar tareas más complejas, actuar dentro de entornos y llegar a hacer tareas completas para las personas, las primitivas asociadas a la gestión de contexto y a manejar la capacidad del agente de ejecutar llamadas a APIs y

**[00:03:19]** llamadas a herramientas se vuelven mucho más complejas. Ahí pasamos al Agent SDK, un harness que permite invocar programáticamente Claude Code, uno de nuestros agentes en Anthropic. Claude Code es un agente que tiene acceso a una computadora y actúa dentro del sistema de archivos. El Agent SDK pasó a ser una forma de hacer a Claude mucho más potente, aprovechando la potencia de Claude Code dentro de un harness. Pero lo central es que con el Agent SDK los desarrolladores todavía tenían que gestionar por su cuenta el hosting

**[00:03:49]** y el escalado, y asegurarse de que el Agent SDK corriera de forma segura dentro de sus contenedores. Recién ahí se evolucionó hacia Claude Managed Agents, que es el primer harness en el que Anthropic se encarga del escalado y de los componentes de producción por ustedes. Ofrece un harness construido a medida, sandboxing, observabilidad y runtime de herramientas, todo dentro de una infraestructura gestionada. Esto significa que los desarrolladores pueden concentrarse en la configuración de la tarea y del agente y en la lógica de herramientas propias, que es lo que realmente importa para aportar

**[00:04:19]** conocimiento del dominio y personalización a sus agentes, y le delegan a Anthropic el resto de las primitivas y el cómputo central, es decir, la gestión de lo básico de la ejecución del agente. Eso me lleva a presentar Managed Agents como la forma más rápida de construir agentes listos para producción sobre Claude. Vimos que la gente llega a producción entre 10 y 15 veces más rápido con Claude Managed Agents, aprovechando nuestro harness construido a medida. Parte de la razón por la que construimos Claude Managed Agents es que

**[00:04:49]** los harnesses deberían evolucionar junto con los agentes. Por ejemplo, cuando nosotros mismos construíamos sobre modelos como Sonnet 4.5, notamos que Sonnet 4.5 mostraba un comportamiento particular que llamamos *ansiedad de contexto*: Claude empezaba a cerrar las tareas antes de tiempo, aun cuando le quedaba espacio libre en la ventana de contexto. Para manejarlo, agregamos en nuestro harness algunas mitigaciones contra ese comportamiento de detención temprana. Pero cuando salió Opus 4.5, vimos que ese comportamiento desaparecía,

**[00:05:19]** lo que dejó prácticamente obsoleto todo el trabajo que habíamos hecho dentro del harness, porque Claude había evolucionado más allá del comportamiento que el harness estaba diseñado para manejar. La conclusión es que mantener harnesses y asegurarse de que evolucionen junto con los agentes es mucho trabajo. Por eso, con Claude Managed Agents queremos que sea muy fácil delegar en Claude y en Anthropic toda la complejidad de la compactación, el caching, cosas como la ansiedad de contexto, todas esas primitivas necesarias para que un agente esté listo para producción y para sacarle el máximo provecho a Claude. Así,

**[00:05:50]** de nuevo, ustedes pueden concentrarse en las tareas, las herramientas y lo que realmente importa.

## 3. Los tres recursos: agente, entorno y sesión

Para construir sobre Claude Managed Agents se usan tres recursos principales. El primero es el endpoint del agente, que define la persona y las capacidades. Es el system prompt central que mueve al agente. Básicamente ahí se define el modelo, los servidores MCP, las skills, los distintos componentes que el agente puede aprovechar cuando corre en el agent loop. El segundo son los entornos (*environments*).

**[00:06:20]** Pueden pensarlo como las manos del agente: el recurso anterior es el cerebro, donde el agente razona qué ejecutar, y después usa un entorno para tener un espacio, un contenedor, donde actuar en nombre de ustedes. Las sesiones, por último, son la forma de unir agentes y entornos. Una sesión es una instancia del agente levantada dentro de un entorno. Así se conectan ambos, se pueden enviar eventos en streaming al usuario y empezar a actuar en nombre de las personas como parte de un agente impulsado por Claude.

**[00:06:53]** Un punto clave, como mencioné brevemente antes, es que en Claude Managed Agents el agent loop corre del lado del servidor. Eso significa que gran parte de la complejidad de gestionar el hosting y el escalado queda abstraída. Y cuando cierran la laptop o hacen un refresco forzado del agente que están construyendo sobre Claude Managed Agents, todo se mantiene, y no tienen que preocuparse por la durabilidad, la confiabilidad y todos esos aspectos que suelen complicarles cuando intentan pasar su agente de un **[frase incompleta en el original]**

## 4. Decisión de diseño: separar el cerebro de las manos

**[00:07:23]** Por último, antes de pasar a la parte práctica, quiero explicarles una decisión de diseño clave de Claude Managed Agents. Antes, en muchos harnesses de agentes, veíamos el agent loop fuertemente acoplado con la ejecución de herramientas. Ese patrón de diseño tenía sentido, y todavía lo tiene para algunos agentes, porque uno quiere darle al agente capacidades potentes para actuar dentro del entorno. Por ejemplo, con Claude Code queremos que el agente pueda acceder a distintos archivos de la computadora y actuar dentro de un sistema

**[00:07:53]** de archivos, y por eso tiene sentido que el agente tenga acceso a todas esas herramientas, levantadas en cada contenedor. Pero también nos dimos cuenta de que eso tiene algunas limitaciones, sobre todo en agentes donde básicamente se quiere desacoplar las manos del cerebro del agente. Por ejemplo, las credenciales y la seguridad pasaron a ser una preocupación enorme. Si el agente puede acceder al sistema de archivos, se puede agregar un sandboxing bien diferenciado desacoplando esos dos componentes, de modo que

**[00:08:24]** el agente ya no pueda acceder a las credenciales reales sin cifrado, al separar las manos del sandbox del agente. El otro aspecto es que este desacople trae beneficios enormes en métricas como el *time to first token* (tiempo hasta el primer token) y la latencia. Antes, con el agent loop y la ejecución en la misma máquina, había que levantar contenedores para cada sesión del agente, lo que sumaba latencia en términos de tiempo hasta el primer token. Pero con esto desacoplado, nuestros equipos vieron reducciones en el tiempo hasta el primer

**[00:08:57]** token de más del 90 % en el TTFT del percentil 95 de latencia. Acá se empieza a ver la potencia de esta decisión de diseño en términos de seguridad, confiabilidad, latencia y todo lo demás que les importa cuando se trata de **[frase incompleta en el original]**

## 5. Taller práctico: preparación del entorno

Bien, ahora llega la parte más interesante de la sesión: quiero que abran las laptops y vayan a esta URL para clonar un repositorio, y

**[00:09:27]** empecemos a sentir en la práctica todo lo que les acabo de contar. Les doy un segundo para que vayan a esa URL y levanten el repositorio que preparamos. Bien, estos son algunos comandos adicionales que quiero que ejecuten para dejar todo configurado en sus computadoras. El primer paso muchos ya lo habrán hecho: tomar el repositorio, ir a la URL, hacer git clone, y después quiero que entren con cd al repositorio específico de esta sesión, que es *ship your first managed agent*.

**[00:09:57]** Después, si están en Mac, van a ver esos dos comandos al costado, el de Python y el de source. También hay un comando para Windows. Y hacen el resto: instalar los requerimientos y copiar la clave de entorno a su archivo .env. Ahí ponen la API key de Anthropic, que espero que todos hayan recibido antes con el código QR de créditos gratuitos. Por último, ejecutamos la app. Bien, arranquemos, pero como dije, primero les muestro dónde están estas instrucciones. Si entran al repositorio del

**[00:10:27]** enlace y después a *ship your first managed agents*, y bajan en el README, van a ver todas las instrucciones de configuración. Pueden hacerlo a medida que avanzamos o incluso más tarde por su cuenta, y seguir probando, pero como dije, todo se va a mostrar también en pantalla para que lo sigan. Así que no se preocupen si no les dio el tiempo para dejarlo funcionando en la laptop. Sin más preámbulo, arranquemos. Una vez que ejecutan `streamlit run app.py`, deberían ver una URL como esta y una página como esta.

## 6. El caso de uso: respuesta a incidentes

**[00:10:58]** Lo que vamos a hacer es simular una interacción con un agente en la que surge un incidente. Muchos de ustedes, si son ingenieros de software, conocen de cerca el padecimiento de la respuesta a incidentes. Si son ingenieros de software, quizás los despierten a las 3 o a las 2 de la mañana, o estando de vacaciones, cuando están de guardia, y esa suele ser una parte muy penosa de la vida de un ingeniero de software, porque estar de guardia significa que si se cae un servidor o un servicio, uno tiene que

**[00:11:28]** estar ahí de inmediato para responder y atender el incidente. Para una persona, eso normalmente implica meterse en métricas, logs y despliegues para investigar qué está pasando. Lo que vamos a hacer ahora es tener un agente corriendo sobre Claude Managed Agents que haga todo eso por nosotros. Así, cuando nos despierten a las 3 de la mañana, se lo podemos delegar a un agente, o quizás ni siquiera nos despierten si Claude puede hacerlo todo por nosotros. Bien, ahora vamos al código.

## 7. Paso 1: definir el agente

**[00:12:00]** Tenemos abierto el archivo `agent.py` a la izquierda y el archivo completo a la derecha. Si quieren desafiarse, por supuesto pueden intentar implementarlo todo ustedes mismos, o con Claude. Pero, por simplicidad, lo que vamos a hacer es copiar uno por uno los distintos elementos del archivo completo al incompleto. Así ven cómo estas primitivas van componiendo nuestro agente, pieza por pieza. Empecemos por la primera parte, que es el agente. Dijimos antes que el agente es el que define la persona y las capacidades.

**[00:12:30]** En nuestro caso, eso es el modelo, los system prompts y las herramientas del agente. Voy a copiar lo que ven en pantalla. Pueden ver que estamos definiendo el agente SRE. Vamos a usar Claude Opus 4.7, y ya configuré de antemano un system prompt y herramientas para el agente. Podemos echar un vistazo rápido a cómo son ese system prompt y esas herramientas. En el system prompt pueden ver que en realidad es extremadamente simple para el agente que definimos hoy.

**[00:13:00]** Por supuesto se puede agregar más complejidad y restricciones, pero vemos que un prompt muy simple funciona para el agente que construimos hoy. Solo le decimos que es un agente SRE, que es responsable de depurar incidentes y que tiene acceso a distintas herramientas, como métricas, despliegues recientes y obtener diffs. Son las herramientas que uno querría como desarrollador si estuviera gestionando la respuesta a un incidente, como poder obtener los logs para ver exactamente qué está fallando. Así que le damos al agente esas mismas herramientas y esas mismas instrucciones.

**[00:13:30]** Ya lo configuramos en pantalla. Los que pudieron levantarlo en sus laptops, sigan exactamente lo que hago, que es copiar esta parte de la derecha a la izquierda. Y cuando volvemos a la pantalla, vemos que esto no estaba hasta que lo agregué, pero ahora tenemos un identificador único asociado al agente que **[frase incompleta en el original]**. Bien, ese es el paso uno.

## 8. Paso 2: definir el entorno

Ahora pasemos al paso dos,

**[00:14:01]** que es el entorno donde el agente va a trabajar. Los que pudieron venir ayer a Code with Claude Londres tuvieron mucha suerte: ayer mismo lanzamos la posibilidad de traer sus propios contenedores y su propio cómputo a Claude Managed Agents. Eso significa que pueden ejecutar las herramientas del agente, y hacer que sus acciones funcionen, dentro de su propia infraestructura, y no solo en la infraestructura gestionada de Anthropic. Es una novedad importante que llegó con Code with Claude Londres. Para lo que necesitamos hoy, pueden ver que si

**[00:14:32]** copiamos esta configuración del entorno, estamos definiendo que nuestro agente SRE trabaje en la nube de Anthropic, y le damos acceso de red sin restricciones. Hicimos Claude Managed Agents muy componible y muy personalizable, así que esta lista de red es en realidad una lista de permitidos. Si quieren que su agente solo pueda acceder a sitios y URLs específicos, pueden restringirla tanto como quieran. También lanzamos los túneles MCP de Claude, que además dan la

**[00:15:02]** posibilidad de ejecutar servidores MCP dentro de un entorno privado en lugar de en la red pública. De nuevo, ofrecemos distintos componentes para ayudarlos a que sus agentes estén lo más listos para producción y lo más seguros posible. Ya definimos el entorno; volvamos a la pantalla y vemos que esa pieza del entorno también se incorporó a nuestro agente. Ahora tenemos un identificador único para un agente y otro para un entorno. Eso nos va a servir a medida que configuramos el resto del agente, cuando entremos en las sesiones.

## 9. Paso 3: cargar los datos (archivos)

**[00:15:34]** Lo siguiente que tenemos que hacer es darle al agente la capacidad de mirar logs. Con Claude Code fue una de las primeras veces en que nos dimos cuenta de la potencia de darle al agente acceso a archivos y a un sistema de archivos. Acá, con Claude Managed Agents, básicamente aprovechamos la Files API, subiendo las métricas y los logs para el agente. Así el agente puede empezar a ejecutar código y procesar esos archivos. Acá adjuntamos el log como un archivo para el agente, y vimos que se cargó y apareció. De nuevo,

**[00:16:05]** la conclusión clave es que cuantos más datos puedan darle al agente, más potente se vuelve. La ingeniería de contexto es una parte enorme de lo que hace potente a un agente. Y es donde vemos que los desarrolladores pasan la mayor parte de su tiempo cuando trabajan sobre primitivas como Claude Managed Agents: gestionando el contexto, qué tipos de archivos se suben y cómo el agente los procesa. Son componentes que ustedes mismos componen y que son muy personalizables sobre Claude Managed Agents, para que funcione con el alcance que quieran.

## 10. Paso 4: la sesión y los eventos

**[00:16:35]** Bien, ahora definamos la sesión. La sesión va a vincular el agente y el entorno y además montar el log. Pueden ver que le pasamos el ID del agente, el ID del entorno y los recursos que le damos al agente. Eso le va a dar la capacidad de empezar a actuar e interactuar **[frase incompleta en el original]**. Completemos el resto para que

**[00:17:05]** podamos empezar a ejecutar el agente. Lo que queremos ahora es darle también al agente la capacidad de **[frase incompleta en el original]**. Bien, y la parte clave es que cuando Claude Managed Agents corre dentro de una sesión, en lugar de responder en la lógica de tokens que entran y tokens que salen, en realidad trabaja en unidades de eventos. Los eventos son cosas como mensajes del usuario, llamadas a herramientas del agente,

**[00:17:35]** respuestas del agente, de modo que cada evento puede registrarse desde el punto de vista de la observabilidad, y también enviarse en streaming al usuario, para que vea al agente responder a medida que llama herramientas y va generando respuestas. Esto es crucial tanto para la experiencia de usuario, porque el usuario ve las cosas a medida que llegan y no solo cuando Claude termina una tarea completa, como para la observabilidad. Claude Managed Agents trae integrada una consola muy práctica para ver todo lo que hace el agente, y muchas funciones de observabilidad incorporadas.

**[00:18:05]** Bien, el último paso para terminar de armar el agente: pueden ver que el agente ya empieza a tomar forma. Podemos crear sesiones y empezar a hacer cosas. Pero lo que vamos a ver es que si le mando algo como "hola" al agente, puede responder, pero todavía no puede llamar a las distintas herramientas que queremos, porque no conectamos localmente qué queremos que haga cuando llama a herramientas como *get metrics*. El agente está listo. El agente

## 11. Paso 5: herramientas locales y borrado de sesiones

**[00:18:35]** ya está definido del lado del servidor. Lo que falta es, finalmente, darle nuestras herramientas locales para que pueda empezar a actuar acá en mi computadora o en mi infraestructura. Ya lo copiamos, así que el agente va a poder llamar a *get metrics*, *get recent deploys*, *get diffs*, y así empezar realmente a actuar para ayudarnos a depurar este incidente. Lo último que voy a hacer es asegurarme de darle a mi agente **[frase incompleta en el original]**

**[00:19:10]** Así, cuando entro, puedo usar este botón de borrar para eliminar sesiones mientras armo el agente. Esto también es crucial desde el punto de vista de la seguridad. Si quieren asegurarse de que no se retenga nada de sesiones que no quieren conservar en la nube o en su infraestructura, pueden gestionar de forma proactiva cómo se borran las sesiones. Y una vez borradas, también se eliminan de todos los registros, para que realmente se aseguren de que los datos que quieren gestionar se gestionen

**[00:19:40]** de forma activa y proactiva a través de Claude Managed Agents.

## 12. Demostración: el agente depura el incidente

Bien, con todo configurado, voy a hacer clic en "nueva sesión" y le voy a pedir **[frase incompleta en el original]**. Pueden ver que, como le dimos al agente acceso a herramientas como

**[00:20:10]** sandboxing y bash, y *get recent deploys*, el agente empieza a tomar acciones potentes en mi nombre. Entró, ejecutó el comando en el sandbox. Podemos abrirlo y ver cómo es. Vemos que está entrando a mirar a qué se agregaron los logs. Después llamó a esta herramienta, *get recent deploys*, que devuelve resultados como los despliegues recientes y las métricas. Podemos verlo desde la perspectiva del usuario haciendo clic en estas pestañas, pero básicamente son los

**[00:20:41]** datos que se le pasan al agente a través de las herramientas locales que definimos. Y de nuevo, se ve la magia del streaming que implementamos, porque vimos aparecer esas herramientas a medida que el agente las llamaba. Vimos aparecer el prompt del usuario apenas se lo envié al agente, y el agente me va enviando respuestas en streaming a medida que genera más tokens y salidas, y a medida que llama más **[frase incompleta en el original]**

**[00:21:12]** Bien, lo que vamos a ver es al agente ayudándonos a depurar qué está pasando. Vemos que el incidente es que algo anda mal con la latencia P99, que parece estar 10 veces por encima de la línea de base. El agente está depurando todo por nosotros. Parece que le lleva un segundo más. Algunas de las decisiones de diseño importantes cuando se diseña un agente real de confiabilidad o de respuesta a incidentes para sus sistemas son pensar a fondo los distintos componentes y los distintos

**[00:21:43]** servidores MCP y skills que le quieren dar al agente. Acá definimos, claro, un agente muy, muy simple, pero en muchos de los agentes SRE que construimos también pensamos cosas como darle al agente una skill para ejecutar runbooks. Los runbooks son documentos donde los equipos, cuando depuran incidentes, anotan y documentan cómo lo hicieron, para poder repetirlo en un incidente futuro. Hay que darle al agente el mismo acceso a los materiales que tendrían ustedes como desarrolladores humanos. Algo como una skill de runbooks, donde el agente pueda

**[00:22:15]** mirar runbooks de ejemplo u obtener postmortems de otras respuestas a incidentes, es algo muy potente para que el agente entienda cómo trabajar dentro de sus sistemas y depure incidentes con éxito. Bien, veamos el agente. Voy a iniciar una sesión nueva para asegurarme de que todo funcione bien.

**[00:22:46]** Digamos "depurá mi incidente". Bien, ojalá esta vez funcione. ¿Alguien logró que le funcione en su laptop mejor que en mi pantalla? Bien, hay algunos éxitos en la sala, así que ojalá esto funcione como **[frase incompleta en el original]**. Parece que estamos recibiendo el streaming. Está llegando todo. Dejemos trabajar al agente.

**[00:23:16]** El agente está revisando logs, depurando todo. Mientras trabaja, si miramos algunos de los datos, los datos que se le pasan al agente acá son todos locales, solo para los fines de la demo o taller de hoy. Pero con la posibilidad de ejecutar sus agentes dentro de un contenedor y de su infraestructura, se ve cómo cosas como la herramienta *get metrics*, que hoy lee de un JSON, pueden pasarse fácilmente a algo como Datadog u otros sistemas de producción de su

**[00:23:46]** infraestructura. Todo lo que ven acá, que hoy es local, puede trasladarse fácilmente a infraestructura **[frase incompleta en el original]**. Bien, crucemos los dedos y

**[00:24:19]** ahí está. Éxito. El agente terminó. Si recorremos todas las llamadas a herramientas, todo queda persistido en la nube como registro. Todo esto también va a quedar registrado en la consola de observabilidad. Y el agente volvió con la respuesta al incidente. Dice que parece ser causado por un agotamiento del pool de base de datos. Parece que un commit que alguien agregó, de Alice, para refactorizar el *order summary builder*, introdujo una consulta que

**[00:24:49]** agotó los recursos del pool. Está analizando y dándonos exactamente todo lo que salió mal a partir de todas las métricas que pudo consultar. Descartó otras causas posibles y también nos da acciones recomendadas. Otro componente clave en muchos otros agentes de gestión de incidentes que construimos es darle al agente la posibilidad de corregir todo lo que encontró. Si le damos acceso a algo como Claude Code, por ejemplo, pueden imaginar que este agente entra a su base de código, sugiere

**[00:25:19]** correcciones, abre un PR y básicamente hace todo lo necesario para llevarlos desde el incidente inicial hasta la corrección de la causa raíz. Acá, para la demo, nos quedamos en que el agente nos dé las acciones recomendadas, pero quiero que imaginen hasta dónde puede llegar si le damos más herramientas, más capacidad de acción, acceso a su base de código, capacidad de abrir PRs y de corregir incidentes, de modo que ustedes, como desarrolladores, pasen a ser solo la supervisión de los agentes mientras actúan, y ya no tengan

**[00:25:50]** que hacer pasos manuales, como seguir las instrucciones del agente para corregir la causa raíz del incidente.

## 13. Persistencia y estados de la sesión

Otro componente clave de lo que construimos sobre Claude Managed Agents es la persistencia de sesiones. Cuando hago un refresco forzado de la pantalla, vemos que el agente lista las sesiones y se conserva todo de las sesiones que acabamos de ejecutar. También tenemos las sesiones anteriores conservadas en la nube. Parece que esta también terminó. Y las sesiones anteriores donde

**[00:26:20]** solo dijimos "hola" también se conservan en la nube, y no tuvimos que ocuparnos de la base de datos ni del despliegue del agente ni de pasarlo de nuestras laptops a producción. Todo ya se mantiene del lado del servidor. También vemos funcionar el borrado de sesiones: ejecuté el borrado y ahora esa sesión desapareció de la lista. Otra cosa que quiero que noten, y de la que vamos a hablar en un segundo, son los estados de la sesión. Acá vemos que las sesiones ahora están inactivas (*idle*). Hace un momento,

**[00:26:50]** mientras se ejecutaban, estaban en estado *running*. Las sesiones se gestionan por estados, como parte de esa misma durabilidad, mantenimiento y confiabilidad de la sesión. Así, cuando le pregunto otra cosa al agente, como "¿quién sos?", pude retomar la sesión fácilmente y seguir ejecutando dentro de la misma ventana de sesión. La gestión de estados es muy importante para cómo funciona Managed Agents.

## 14. Recapitulación del taller

**[00:27:20]** Si damos un paso atrás y repasamos todo lo que logramos: empezamos con un agente vacío construido sobre unas pocas primitivas de Claude Managed Agents. Después definimos el agente: la persona y las capacidades. Le dimos un entorno. Le dimos datos y contexto sobre los cuales operar. Le dimos sesiones, que combinan la definición del agente con un entorno, para que el agente pueda razonar qué herramientas llamar dentro del agent loop. Y después puede llamar esas herramientas y

**[00:27:51]** actuar en nuestro nombre. Luego enviamos las respuestas al usuario en streaming y a nuestros logs, implementamos algunas herramientas locales y la posibilidad de borrar sesiones. Y en esta app de Streamlit vimos cómo, al sumar todas estas primitivas, eso se reflejaba en el front end, en la forma en que el agente se presenta a los usuarios. Ahora volvamos a las diapositivas para una recapitulación rápida y para repasar algunas lecciones sobre cómo funciona Claude Managed Agents por dentro. Espero que todos los que pudieron

## 15. Lecciones: cómo funciona por dentro

**[00:28:22]** construir en sus laptops hayan logrado armar un agente de confiabilidad de sitios. Felicitaciones a todos. Pero veamos un poco qué pasó realmente cuando juntamos todas esas piezas. Lo primero que vimos es que las sesiones hablan en eventos, y no en la lógica de solicitud y respuesta, de tokens que entran y tokens que salen, como vemos típicamente con la Messages API u otras APIs. Con Claude Managed Agents, en lugar de una solicitud y una respuesta, tenemos eventos que se agregan a los logs.

**[00:28:54]** Esa es una parte enorme de por qué Claude Managed Agents es tan confiable y seguro: los eventos llegan y simplemente se agregan a los logs de una sesión existente, lo que facilita retomar una sesión y seguir donde quedó, y también revisar todo desde los registros. Esto también es muy importante para la confiabilidad cuando separamos las manos del cerebro del agente. Si se cae un contenedor, simplemente lo volvemos a levantar, y no tenemos que reiniciar todo el agent loop junto con **[frase incompleta en el original]**

**[00:29:26]** Lo siguiente es que vimos la posibilidad de implementar herramientas locales. En el taller implementamos herramientas locales definidas en JSON y las cargamos desde nuestros archivos locales. Así pudimos ver cómo, con el harness de Claude Managed Agents, la ejecución del agente está completamente separada del agent loop. Todo lo que se ejecutaba lo definimos localmente, en nuestras laptops y scripts, y el agent loop corrió en la nube, dentro de la infraestructura gestionada de Anthropic. Y de nuevo, sobre todo con lo que acabamos

**[00:29:57]** de lanzar, que permite traer su propio cómputo y su propio sandboxing, pueden elegir dónde quieren que el agente ejecute sus herramientas: en su propia infraestructura, o en la infraestructura gestionada de Anthropic pero dentro de sus propios entornos y contenedores a medida que los levantan. Pueden pasar de cargar las herramientas desde un JSON a ejecutarlas donde quieran, como un cliente de Datadog, usando el mismo protocolo de comunicación. Eso hace muy fácil pasar de la construcción inicial del agente en Claude Managed Agents a llevarlo a producción y desplegarlo **[frase incompleta en el original]**

**[00:30:32]** Lo siguiente que vimos, al pensar cómo se envían las sesiones en streaming a los usuarios y qué se ve en el front end, es que cuando los eventos se enviaban a los usuarios, tenían la forma de cosas que nos importan como usuarios. Vimos llegar los eventos y vimos que el agente puede registrar todo en su consola de observabilidad. Otro punto clave, al pensar cómo se controlan las sesiones en Claude Managed Agents, es que el estado es algo muy potente cuando se puede

**[00:31:03]** actuar en función de eventos. Vimos algunos estados clave de las sesiones en CMA, o Claude Managed Agents: de *idle* a *running*, *rescheduling* si el agente necesita reintentar algo, o *terminated* si alguna sesión falla. Así el agente puede reiniciarse, lo que aporta confiabilidad y capacidad de reanudación, pero además permite cosas muy potentes. Por ejemplo, pueden tener un webhook, y cuando ocurre un evento desde ese webhook, el agente lo recibe

**[00:31:34]** y puede, por ejemplo, retomar una sesión o iniciar un estado específico según eventos externos. De nuevo, que los eventos y las sesiones sean los conceptos centrales del funcionamiento de Claude Managed Agents hace muy, muy fácil componer el agente como quieran, y que el agente esté atento a lo que pasa tanto interna como externamente, vía webhooks, para actuar **[frase incompleta en el original]**. Por último, algo que vimos en el agente

**[00:32:04]** de confiabilidad de sitios que construimos todos es que todo vive en la nube desde la perspectiva del agent loop. La conversación queda persistida. Cuando hicimos un refresco forzado de la página, vimos que las mismas sesiones se mantenían. Y vimos que si, por ejemplo, salíamos del agente y volvíamos, no teníamos que gestionar nada de base de datos ni configurar dónde se almacena el agente. Todo quedaba persistido en la nube, lo que de nuevo lo hace muy, muy fácil.

## 16. Más allá de lo básico: subagentes, memoria, outcomes, vaults

**[00:32:36]** Por último, quiero comentarles que lo que construimos es la forma más básica de Claude Managed Agents. Vimos lo que es posible solo con las primitivas más simples que usamos, el nivel básico de lo que se puede hacer con Claude Managed Agents. Y aun así logramos algo que normalmente nos llevaría mucho tiempo levantar para producción. Compactación, caching, llamadas a herramientas: todo eso lo resolvió Claude Managed Agents por nosotros. Y si quisiéramos ir más allá para hacer el agente mucho más potente,

**[00:33:06]** podemos agregar skills, subagentes, memoria, *outcomes*. Son componentes centrales que Claude Managed Agents ofrece a los desarrolladores de forma nativa. Les comento brevemente algunos de los principales, pero los invito a revisar nuestra documentación pública sobre Claude Managed Agents y a ir a la sesión siguiente sobre *dreaming* para profundizar en estos temas. Los subagentes, o multiagentes, permiten que un agente orquestador reparta contexto entre otros agentes, de modo que

**[00:33:37]** se pueda gestionar desde la ingeniería de contexto: los subagentes atienden tareas con sus propias ventanas de contexto y le devuelven resultados al agente principal, lo que lo hace mucho más potente tanto en paralelización como en gestión de contexto. La memoria siempre es muy importante al construir agentes. Me hacen muchas preguntas sobre cómo construir agentes que se automejoren, que aprendan de las correcciones del usuario, que empiecen a recordar sus preferencias. Para eso ofrecemos memoria y un servicio de *dreaming* para Claude Managed Agents, de forma nativa.

**[00:34:07]** Lo que significa *dreaming* en Managed Agents es que Claude puede revisar sus propios registros de memoria y decidir qué conservar, y cómo memorizar y gestionar el contexto de su propia memoria. Así puede recordar con mucha precisión qué partes de las preferencias del usuario importan y qué correcciones del usuario conviene retener para futuras sesiones de ese mismo agente. *Outcomes* es otra de mis favoritas: en Claude Managed Agents significa que pueden definir una rúbrica para los resultados del agente. Así pueden pensar las tareas del agente

**[00:34:38]** como algo en lo que quieren que el agente alcance un resultado deseado, en lugar de solo ejecutar llamadas y hacer cosas en su nombre sin asociarlas a un resultado buscado. Con *outcomes* definen una rúbrica de exactamente lo que quieren que el agente produzca, y el agente va resolviendo en el camino qué llamadas a herramientas necesita y qué tiene que hacer para llegar a ese resultado final. Los *vaults* (bóvedas) también aparecen mucho como tema de interés en Claude Managed Agents, porque gestionar credenciales de usuario es algo muy penoso desde la gestión de accesos,

**[00:35:08]** para asegurar que los agentes sean seguros de ejecutar. Con los vaults de Claude Managed Agents hay un cifrado entre el lugar donde se almacenan las credenciales, en un endpoint separado, y lo que el agente puede efectivamente acceder. Así pueden gestionar estas credenciales por usuario y por sesión, todo de forma muy segura. Esto se apoya en gran parte en la arquitectura que describí antes, en la que el cerebro y las manos del agente están separados, para que las credenciales puedan almacenarse de forma muy segura en estos vaults. Significa que no tienen que montar sus propios almacenes de secretos ni

**[00:35:39]** de credenciales, y pueden apoyarse en esta capacidad integrada. Hay algunas otras cosas que no voy a tener tiempo de ver en detalle, así que de nuevo los invito a revisarlas. Está la posibilidad de usar webhooks para que el agente funcione a partir de eventos externos, políticas de permisos detalladas y de granularidad fina, y los servidores MCP que mencioné, para los que acabamos de lanzar nuevos controles. Y algo que también me encanta y quiero mencionar brevemente es el constructor de agentes de la consola, donde incorporamos mucha capacidad y

## 17. Cierre

**[00:36:09]** funcionalidad a la consola de desarrollador por defecto, donde pueden ver un panel de observabilidad muy completo y otras formas de definir Claude Managed Agents directamente desde la consola. Para cerrar, un repaso rápido de lo que logramos hoy: espero que todos se vayan con un modelo mental de cómo funciona Managed Agents por dentro, y que estén orgullosos todos los que pudieron construir en sus laptops y poner en producción un agente de confiabilidad de sitios. Pueden irse muy contentos

**[00:36:40]** por haber logrado ahorrarles a futuros desarrolladores horas de que los despierten a las 3 o a las 2 de la mañana, resolviendo los incidentes por ellos. También aprendieron un poco sobre los próximos pasos para aprovechar realmente la potencia de Managed Agents y pensar cómo potenciar sus agentes con todas estas funcionalidades adicionales. Con esto termino por hoy. Muchas gracias a todos por venir. Voy a estar por acá al costado. [música y aplausos]
