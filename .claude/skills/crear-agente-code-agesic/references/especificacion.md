# Formato de `agente.json`

La especificación es el puente entre la entrevista y el código. `scripts/generar_proyecto.py`
la valida y genera todo a partir de ella. Campos marcados con * son obligatorios.

```json
{
  "nombre": "Asistente de consultas de licencias",          // * nombre legible
  "slug": "asistente-licencias",                             // * minúsculas, guiones, sin tildes; nombre de carpeta y del agente
  "area": "Gestión Humana",                                  // * área responsable
  "responsable": "Nombre de la persona",                     //   quien pidió el agente (opcional)
  "problema": "Las consultas ... demoran varios días.",      // * qué se resuelve y por qué hoy es un problema
  "situacion_actual": "Unas 40 consultas por semana...",     //   volumen o tiempo actual, si se conoce
  "disparador": "Una persona del área pega la consulta.",    //   qué inicia cada ejecución
  "resultado_esperado": "Respuesta correcta y clara...",     // * descripción breve de un trabajo bien hecho
  "rubrica": ["Cita la norma que aplica", "..."],            // * 3 a 10 criterios verificables
  "entregable_unico": false,                                 // * true: cada sesión produce un entregable (arranca con outcome); false: conversacional
  "rol": "Asistente de consultas sobre licencias.",          // * una línea
  "instrucciones": "Sos un asistente ... ",                  // * instrucciones de base (system prompt), 3 a 15 líneas
  "modelo": "claude-opus-5-5",                               //   por defecto claude-opus-5-5
  "informacion_necesaria": [                                 // * al menos un elemento
    {"nombre": "Normativa de licencias", "descripcion": "Texto vigente", "archivo_local": "datos/normativa.pdf"}
  ],                                                         //   archivo_local es opcional; si existe, el código lo sube y lo monta
  "informacion_prohibida": ["Legajos personales"],           //   lista de textos
  "herramientas": [                                          //   puede estar vacía
    {
      "nombre": "buscar_normativa",                          // * snake_case, sin tildes
      "descripcion": "Busca artículos de la normativa ...",  // * qué hace y cuándo usarla (la lee el modelo)
      "tipo": "consulta",                                    // * "consulta" o "accion"
      "sistema_origen": "Base normativa interna",            // * de dónde sale la información
      "parametros": [
        {"nombre": "consulta", "tipo": "string", "descripcion": "Texto a buscar", "requerido": true}
      ]                                                      //   tipo: string | integer | number | boolean
    }
  ],
  "acceso_web": {"habilitado": false, "sitios": []},         //   si habilitado, sitios es obligatorio (hostnames, ej. "www.impo.com.uy")
  "credenciales": ["Usuario de servicio para la base normativa"],
  "acciones_prohibidas": ["Enviar respuestas sin aprobación"],
  "supervision": "Una persona aprueba cada respuesta.",      // *
  "conservacion_datos": "A definir con jurídica.",           // *
  "borrar_sesion_al_terminar": false,                        //   si true, el script de ejecución ofrece borrar la sesión al final
  "datos_personales": true,                                  // *
  "indicadores": ["Tiempo de respuesta", "..."],             // * al menos uno
  "riesgos": ["..."],                                        //   riesgos específicos identificados en la entrevista
  "pendientes": ["Confirmar acceso a la base normativa"]     //   todo lo no confirmado
}
```

(Los comentarios `//` son solo explicativos: el archivo real debe ser JSON válido, sin comentarios.)

## Criterios

- `instrucciones` no repite la lista de herramientas: el código ya se las informa al modelo.
  Sí conviene que diga cuándo derivar a una persona.
- `acciones_prohibidas` e `informacion_prohibida` se agregan automáticamente al final de las
  instrucciones en el código generado, así que no hace falta duplicarlas.
- Si `datos_personales` es true, el script agrega un pendiente de revisión legal si no
  existe uno.
