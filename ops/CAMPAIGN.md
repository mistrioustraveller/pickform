# Pickform Daily — guía de operación

Cada ejecución guarda campaign.json (borradores), references.json (metadatos externos para revisión), report.md y, si pasan las comprobaciones, Pickform.mp4. Descárgalos desde Actions → Pickform Daily → Artifacts. Los informes del repositorio público son públicos. Nunca incluyas credenciales ni datos de clientes en archivos.

El análisis de PeerTube utiliza hasta 40 resultados por consulta y selecciona hasta cinco coincidencias por vistas. Example señala una referencia manual de respaldo. Los titulares sugieren un formato. El texto se construye con consejos propios. No se descargan clips ni se mide retención. El video es un borrador ilustrativo sin audio.

En Settings → Secrets and variables → Actions, VIDEO_API_KEY es un secreto opcional de YouTube Data API v3. Limita la clave a esa API. Permite búsquedas públicas por vistas y revisar preguntas recientes del canal propio. No habilita publicaciones. Las propuestas son temáticas, se deben revisar en contexto. Ningún comentario se envía. TikTok y Facebook siguen como borradores. Los permisos de publicación de otros canales son independientes.

La variable CAMPAIGN_METRICS admite agregados propios por Facebook, YouTube, TikTok o Discourse. Ejemplo de estructura sin observaciones:

    {"YouTube":{"A":{"impressions":0,"clicks":0,"orders":0},"B":{"impressions":0,"clicks":0,"orders":0}}}

Actualizar con periodos y audiencias comparables. Contar clics únicos a la guía por utm_source y utm_content. Dejar orders en cero si no hay pedidos atribuibles de forma independiente. Los UTM no atribuyen por sí solos ventas de Amazon. Sin datos se alternan variantes, invirtiendo el orden al rotar las 18 guías. A partir de 500 impresiones por versión se comparan clics por impresión o pedidos por impresión cuando ambas registran al menos 5 pedidos. Se prefiere una versión cuando los intervalos de Wilson del 95 % no se solapan. Cada quinto día se prueba la otra. Es una heurística. Se evalúa el conjunto de apertura, texto y llamada a la acción, sin atribuir el efecto a una sola frase. No hay acceso automático a métricas privadas. Reinicia los agregados cuando cambie la definición de A y B.

## Aprendizaje editorial

A abre con una pregunta y cierra con una acción específica. B usa una instrucción, otra demostración y una invitación general. alternatives.json contiene las dos propuestas para revisión. Solo se selecciona una por canal. El MP4 usa cuatro segmentos de 4, 5, 5 y 4 segundos.

El archivo observations.json mantiene una ventana activa de 28 días de recuentos públicos de PeerTube con identificadores de video resumidos, sin cuentas ni textos. Las versiones antiguas permanecen en el historial de Git. Se conserva la primera observación del día. Al volver a encontrar los mismos videos, compara el crecimiento diario mediano en 2 a 14 días entre formatos del mismo tema. Exige dos formatos con al menos dos videos cada uno, una mediana de al menos una vista por día y una ventaja superior al 20 %. Si faltan datos se usa el formato de referencia o una lista de comprobación. Es una señal externa descriptiva, sin evidencia de ventas o rendimiento de Pickform.
