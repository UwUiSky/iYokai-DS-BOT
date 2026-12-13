# Lista de comandos — iYokai

Archivo generado por `scripts/elenco_comandi_per_lingua.py` a partir del árbol real de comandos. Los nombres y las descripciones son los que Discord muestra con el cliente en este idioma. No se edita a mano: se regenera tras cada cambio en los comandos.

**Total: 1240 comandos en 63 grupos.**

## admin-ia

- **`/admin-ia activar`** — Enciende o apaga la IA en el servidor (requiere consentimiento).
- **`/admin-ia canal`** — Apaga o reactiva la IA en un canal.
- **`/admin-ia conocimiento añadir`** — Añade una entrada a la base de conocimiento.
- **`/admin-ia conocimiento lista`** — Las entradas de la base de conocimiento.
- **`/admin-ia conocimiento quitar`** — Quita una entrada de la base de conocimiento.
- **`/admin-ia construir`** — La IA propone roles y canales a partir de una descripción; tú confirmas.
- **`/admin-ia equipo buscar-registro`** — Busca en los registros con una pregunta (quién, qué, cuándo).
- **`/admin-ia equipo incidente`** — Resume los últimos eventos de seguridad del servidor.
- **`/admin-ia equipo primera-respuesta`** — Enciende o apaga la primera respuesta automática de la IA en un panel de tickets.
- **`/admin-ia equipo regla`** — Escribe lo que quieres de AutoMod: te propongo la regla y tú la activas.
- **`/admin-ia equipo resumen-ticket`** — Enciende o apaga el resumen de IA en el registro al cerrar un ticket.
- **`/admin-ia estado`** — Estado de la IA en el servidor: proveedores, elecciones y uso del mes.
- **`/admin-ia funciones`** — Activa las funciones automáticas: respuesta a la mención, banderas.
- **`/admin-ia interruptor`** — Apaga o reactiva una función de la IA, una por una.
- **`/admin-ia jefe configurar-valor`** — Canal, días, hora y premios del World Boss.
- **`/admin-ia jefe iniciar`** — Hace aparecer el World Boss al instante.
- **`/admin-ia limites`** — Tope de gasto y cuotas: por usuario, función, imágenes.
- **`/admin-ia lore`** — Tono y ambientación del servidor para cada texto de la IA.
- **`/admin-ia mazmorra historias`** — Cuántas historias de mazmorra hay listas para el tema del servidor.
- **`/admin-ia mazmorra iniciar`** — Inicia una mazmorra en grupo en un canal.
- **`/admin-ia misterio crear`** — Oculta un misterio con un código y un premio para el servidor.
- **`/admin-ia misterio lista`** — Los misterios del servidor (el código sigue secreto).
- **`/admin-ia misterio quitar`** — Quita un misterio.
- **`/admin-ia moderación`** — La IA avisa al equipo de los mensajes sospechosos de un canal.
- **`/admin-ia personaje`** — Instala, quita o borra un personaje de IA del servidor.
- **`/admin-ia privacidad`** — Mensajes de los usuarios a la IA, memoria y longitud de las respuestas.
- **`/admin-ia prohibidas`** — Palabras o temas que la IA debe rechazar.
- **`/admin-ia resumen configurar-valor`** — Resumen del servidor: canal, hora, frecuencia y canales a leer.
- **`/admin-ia resumen vista-previa`** — Te muestra el resumen de ahora, sin publicarlo.
- **`/admin-ia traducción`** — Traduce automáticamente cada mensaje de un canal a un idioma.
- **`/admin-ia voz-ia configurar-valor`** — Voz de Yokai: encendida o apagada, tono y canales de saludos.
- **`/admin-ia voz-ia hablar`** — Yokai dice un anuncio en voz alta en un canal.

## admin-avisos

- **`/admin-avisos bluesky`** — Avisa de las nuevas publicaciones de un perfil de Bluesky.
- **`/admin-avisos directo`** — Comprueba ahora si un canal de Twitch, Kick o YouTube está en directo.
- **`/admin-avisos eventos-twitch`** — Crea eventos de Discord desde el calendario de un canal de Twitch.
- **`/admin-avisos feed-conocido`** — Noticias de anime y manga o juegos gratis, de feeds ya elegidos.
- **`/admin-avisos formato`** — Texto o embed, embed guardado como plantilla, Shorts de YouTube.
- **`/admin-avisos mensaje`** — Cambia el texto de un aviso (también Twitch, YouTube, Kick).
- **`/admin-avisos mover`** — Mueve un aviso a otro canal.
- **`/admin-avisos parar-todo`** — Borra todos los avisos del servidor o de un canal (con confirmación).
- **`/admin-avisos picarto`** — Avisa cuando un canal de Picarto entra en directo.
- **`/admin-avisos plataformas eliminar-elemento`** — Quita un aviso o un webhook.
- **`/admin-avisos plataformas expulsion`** — Avisa cuando un canal de Kick entra en directo.
- **`/admin-avisos plataformas feed`** — Sigue un feed RSS/Atom.
- **`/admin-avisos plataformas guía-social`** — Avisos de TikTok, Instagram y X.
- **`/admin-avisos plataformas lista`** — Lista los avisos del servidor.
- **`/admin-avisos plataformas opciones`** — Opciones de un aviso: rol, fin del directo, botón.
- **`/admin-avisos plataformas rol-directo`** — Rol dado a quien está en directo.
- **`/admin-avisos plataformas twitch`** — Avisa cuando un streamer de Twitch se pone en directo.
- **`/admin-avisos plataformas webhook`** — Crea un webhook para publicar desde servicios externos.
- **`/admin-avisos plataformas youtube-directo`** — Avisa cuando un canal de YouTube se pone en directo.
- **`/admin-avisos podcast`** — Busca un podcast por nombre y avisa de los nuevos episodios.
- **`/admin-avisos rol-directo anuncio`** — Anuncia en un canal quién entra en directo.
- **`/admin-avisos rol-directo añadir`** — Nueva regla: da un rol a quien entra en directo.
- **`/admin-avisos rol-directo eliminar-elemento`** — Quita una regla del rol «en directo».
- **`/admin-avisos rol-directo excepciones`** — Miembros que reciben el rol aunque no tengan las palabras o el juego.
- **`/admin-avisos rol-directo excluidos`** — Miembros o roles que nunca reciben el rol de una regla.
- **`/admin-avisos rol-directo filtros`** — Palabras del título, juegos y rol requerido de una regla.
- **`/admin-avisos rol-directo lista`** — Las reglas del rol «en directo» del servidor.
- **`/admin-avisos subreddit`** — Avisa de las nuevas publicaciones de un subreddit, como texto o embed.
- **`/admin-avisos youtube`** — Añade un canal de YouTube desde cualquier enlace: vídeo, Short, @nombre, lista.

## admin-automatizaciones

- **`/admin-automatizaciones disparadores añadir`** — Hace salir un tag solo: reacción, intervalo, hora, botón, rol.
- **`/admin-automatizaciones disparadores iniciar-ya`** — Lanza un disparador al instante, para probarlo.
- **`/admin-automatizaciones disparadores lista`** — Los disparadores del servidor.
- **`/admin-automatizaciones disparadores quitar`** — Quita un disparador.
- **`/admin-automatizaciones programar`** — Programa una acción segura para más tarde (rol, mensaje, desbloqueo de canal): hasta 5.
- **`/admin-automatizaciones respuestas crear`** — Crea una respuesta automática.
- **`/admin-automatizaciones respuestas editar`** — Cambia respuesta, modo o límites de una respuesta automática.
- **`/admin-automatizaciones respuestas eliminar`** — Elimina una respuesta automática.
- **`/admin-automatizaciones respuestas excluir`** — Usuarios, canales y roles que no activan una respuesta (10 por lista).
- **`/admin-automatizaciones respuestas globales`** — Enciende o apaga las respuestas automáticas del owner en este servidor.
- **`/admin-automatizaciones respuestas lista`** — Muestra las respuestas automáticas del servidor.
- **`/admin-automatizaciones respuestas mostrar`** — Detalle de una respuesta automática, también el texto en bruto.
- **`/admin-automatizaciones respuestas vaciar`** — Elimina todas las respuestas automáticas del servidor.
- **`/admin-automatizaciones script errores`** — Los últimos 10 errores del script de un tag.
- **`/admin-automatizaciones slash lista`** — Los comandos y menús del servidor.
- **`/admin-automatizaciones slash menu`** — Entradas del menú del botón derecho (sobre un usuario o un mensaje) que responden con un tag.
- **`/admin-automatizaciones slash publicar`** — Crea un comando del servidor que responde con un tag.
- **`/admin-automatizaciones slash quitar`** — Quita un comando del servidor.

## admin-automod

- **`/admin-automod aviso`** — Avisa a quien ve borrado un mensaje por AutoMod.
- **`/admin-automod calor`** — Calor: las reglas dan puntos que bajan con el tiempo; al llegar al umbral salta una sanción.
- **`/admin-automod canal-registro`** — Define el canal donde se publica el registro de las acciones avanzadas de AutoMod.
- **`/admin-automod exenciones canal-añadir`** — Exime un canal de todos los filtros avanzados de AutoMod.
- **`/admin-automod exenciones canal-quitar`** — Quita la exención de un canal.
- **`/admin-automod exenciones rol-añadir`** — Exime un rol de todos los filtros avanzados de AutoMod.
- **`/admin-automod exenciones rol-quitar`** — Quita la exención de un rol.
- **`/admin-automod grupo`** — Enciende o apaga todas las reglas de un grupo.
- **`/admin-automod imágenes`** — Ajustes del filtro de imágenes sospechosas.
- **`/admin-automod infraccion-quitar`** — Quita una infracción del registro de AutoMod.
- **`/admin-automod infracciones`** — Muestra las infracciones de AutoMod de un usuario, por páginas.
- **`/admin-automod limpieza`** — Limpia un canal de vez en cuando, por tipo de mensaje.
- **`/admin-automod listas`** — Abre el panel de listas con nombre: palabras y dominios.
- **`/admin-automod odio advertencias`** — Advertencias por palabras de odio antes del aislamiento.
- **`/admin-automod odio base`** — Enciende o apaga la lista base de insultos de odio.
- **`/admin-automod odio bloqueo`** — Bloqueo preventivo de frases de odio.
- **`/admin-automod odio estado`** — Muestra cómo están configuradas las palabras prohibidas.
- **`/admin-automod odio nombres`** — Comprueba apodos y nombres visibles al entrar y al cambiarlos.
- **`/admin-automod odio palabra`** — Añade o quita una palabra propia o una palabra permitida.
- **`/admin-automod odio probar`** — Prueba un texto contra las palabras prohibidas, sin actuar.
- **`/admin-automod palabras añadir`** — Añade una palabra prohibida.
- **`/admin-automod palabras lista-datos`** — Muestra las palabras prohibidas configuradas.
- **`/admin-automod palabras quitar`** — Quita una palabra prohibida.
- **`/admin-automod reglas`** — Abre el panel de reglas de AutoMod: condiciones y acciones.
- **`/admin-automod reiniciar`** — Reinicia un contador de las reglas de AutoMod.
- **`/admin-automod resumen`** — Resumen de las infracciones de AutoMod del servidor, por páginas.
- **`/admin-automod silencio-duración`** — Define la duración del aislamiento usado por la acción 'mute' de AutoMod.
- **`/admin-automod situación`** — Muestra la configuración actual de los filtros avanzados de AutoMod.
- **`/admin-automod sync`** — Fuerza una sincronización manual de las reglas de AutoMod.

## admin-automod-filtros

- **`/admin-automod-filtros acciones-definir`** — Configura qué acciones se ejecutan cuando salta un filtro avanzado.
- **`/admin-automod-filtros anti-adjuntos`** — Configura el anti-spam de adjuntos (demasiados adjuntos en poco tiempo).
- **`/admin-automod-filtros anti-enlace-dominio`** — Añade o quita un dominio de la lista blanca/negra de enlaces.
- **`/admin-automod-filtros anti-enlace-modo`** — Define el modo del filtro de enlaces.
- **`/admin-automod-filtros anti-mayúsculas`** — Configura el anti-mayúsculas (demasiadas mayúsculas).
- **`/admin-automod-filtros anti-mención`** — Configura el anti-menciones masivas (demasiados usuarios mencionados en un mensaje).
- **`/admin-automod-filtros anti-spam-emoji`** — Configura el anti-spam de emojis (demasiados emojis en un mensaje).
- **`/admin-automod-filtros anti-spam-mensajes`** — Configura el anti-spam de mensajes (demasiados mensajes en poco tiempo).
- **`/admin-automod-filtros anti-spam-sticker`** — Configura el anti-spam de stickers (demasiados stickers en poco tiempo).
- **`/admin-automod-filtros anti-zalgo`** — Activa o desactiva el anti-zalgo (texto con signos diacríticos anómalos).
- **`/admin-automod-filtros canal-multimedia`** — Canal solo multimedia, sin adjuntos o normal.
- **`/admin-automod-filtros contenido`** — Embeds y reenvíos revisados por los filtros; tipos de archivo prohibidos.
- **`/admin-automod-filtros emergencia`** — Bloqueo de canales por demasiadas menciones y modo pánico de AutoMod.
- **`/admin-automod-filtros forma-texto`** — Límites de forma del mensaje: saltos de línea, longitud, spoilers (0 = apagado).
- **`/admin-automod-filtros invitaciones-lista`** — Activa o desactiva el bloqueo automático de invitaciones de Discord.
- **`/admin-automod-filtros mensajes`** — Repetidos, demasiado cortos, enlaces y menciones contados en el tiempo (0 = apagado).
- **`/admin-automod-filtros phishing`** — Activa o desactiva el bloqueo de enlaces de phishing (falsos regalos, falsos inicios de sesión).

## admin-copias

- **`/admin-copias ascender`** — Asciende ESTE servidor (hasta ahora copia) a nuevo main, si el main original se ha perdido.
- **`/admin-copias cancelar`** — Detiene la carga en curso (lo ya hecho se queda).
- **`/admin-copias cargar`** — Recarga en este servidor una copia guardada, eligiendo las partes.
- **`/admin-copias chat cargar`** — Recarga un chat guardado en un canal, también distinto.
- **`/admin-copias chat guardar`** — Guarda los últimos mensajes de un canal (hasta 1000) para recargarlos después.
- **`/admin-copias colección-publica`** — Colección pública de plantillas: lista, voto, uso y propuesta.
- **`/admin-copias copiar canal`** — Copia un canal con sus permisos; una categoría con sus canales.
- **`/admin-copias copiar rol`** — Copia un rol con sus permisos y, a elección, los permisos en los canales.
- **`/admin-copias crear`** — Prepara la copia: código de enlace y enlace para el servidor nuevo.
- **`/admin-copias eliminar`** — Elimina una copia guardada, o todas (con confirmación).
- **`/admin-copias estado`** — Progreso de la última carga en este servidor.
- **`/admin-copias exportar`** — Exporta estructura, canales, roles, vetos o reacciones a un archivo.
- **`/admin-copias guardar`** — Guarda una copia con fecha de la estructura de este servidor.
- **`/admin-copias importar`** — Importa la estructura desde un archivo JSON, eligiendo qué aplicar.
- **`/admin-copias libro`** — Quién ha usado copias, plantillas y sincronías (últimos 20, 365 días).
- **`/admin-copias listado`** — Las copias guardadas, con fecha; con un número, qué contiene una copia.
- **`/admin-copias plantilla`** — Plantillas: listas, tuyas o de Discord. Lista, ficha, uso y compartir.
- **`/admin-copias principal`** — Registra este servidor como 'main' del Backup System.
- **`/admin-copias restauración modo`** — Elige cómo gestiona este servidor la restauración de usuarios vía OAuth2.
- **`/admin-copias restauración usuarios`** — Restaura en ESTE servidor a los usuarios del último snapshot de otro servidor.
- **`/admin-copias vincular`** — Vincula ESTE servidor como copia, con el código recibido del servidor principal.

## admin-bienvenida

- **`/admin-bienvenida aviso-tema`** — Avisa en un canal cuando cambia el tema de un canal.
- **`/admin-bienvenida boost`** — Configura el mensaje de boost.
- **`/admin-bienvenida despedida`** — Configura el mensaje de despedida.
- **`/admin-bienvenida embed`** — Usa un embed guardado para la bienvenida, el MD o la despedida.
- **`/admin-bienvenida extra`** — Bienvenida: MD, variantes, reacciones; mensajes de veto y despedida.
- **`/admin-bienvenida imagen`** — Añade a la bienvenida una imagen con avatar, nombre y número del miembro.
- **`/admin-bienvenida imágenes`** — Imágenes propias de la bienvenida (como máximo 10): en cada entrada se elige una al azar.
- **`/admin-bienvenida mensaje`** — Configura el mensaje de bienvenida.
- **`/admin-bienvenida vista-previa`** — Muestra una vista previa de cómo se vería un mensaje.

## admin-bot

- **`/admin-bot alias añadir`** — Crea o cambia un alias: un nombre corto para un comando.
- **`/admin-bot alias lista`** — Muestra los alias del servidor.
- **`/admin-bot alias prefijo`** — Muestra o añade un prefijo junto a «!» para alias y comandos personalizados.
- **`/admin-bot alias quitar`** — Quita un alias (uno base solo se apaga aquí).
- **`/admin-bot configuración activar`** — Activa o desactiva los módulos del bot, por categoría.
- **`/admin-bot configuración asistente-config`** — Configura paso a paso roles y módulos del bot, una categoría cada vez.
- **`/admin-bot configuración guiado`** — Primera configuración o cambio de la configuración, paso a paso y con resumen.
- **`/admin-bot configuración identidad-bot`** — Nombre y logo de los demás bots de iYokai en este servidor.
- **`/admin-bot idioma definir`** — Define el idioma de este servidor.
- **`/admin-bot idioma ver`** — Muestra el idioma configurado para este servidor.
- **`/admin-bot política canales`** — Dónde responde el bot a los comandos.
- **`/admin-bot política comando`** — Apaga o reactiva un comando concreto.
- **`/admin-bot política diagnóstico`** — Descubre por qué un comando no funciona aquí.
- **`/admin-bot política ignorar`** — El bot ignora un rol o un usuario.
- **`/admin-bot política lista`** — Muestra la política de comandos y, si quieres, vacía una lista.
- **`/admin-bot política rol-requerido`** — Quien usa un comando debe tener cierto rol.
- **`/admin-bot premium apariencia`** — Avatar, banner y descripción del bot en este servidor (premium).
- **`/admin-bot premium asignar`** — Pon una de tus plazas premium en este servidor.
- **`/admin-bot premium canjear`** — Canjea un código premium para este servidor.
- **`/admin-bot premium clave`** — Usa tu clave de API para los servicios de IA: da el nivel VIP.
- **`/admin-bot premium desbloquear`** — Desbloquea un módulo premium durante 30 días con las monedas de la caja del servidor.
- **`/admin-bot premium estado`** — Muestra cómo está desbloqueado el premium en este servidor.
- **`/admin-bot premium marca`** — Usa un bot con tu nombre y tu avatar (premium).
- **`/admin-bot premium quitar-plaza`** — Quita tu plaza premium de este servidor.

## admin-bot-config

- **`/admin-bot-config apodo-bot`** — Cambia el nombre del bot en este servidor.
- **`/admin-bot-config canal-reportes`** — Define el canal de los reportes.
- **`/admin-bot-config canal-sugerencias`** — Define el canal de sugerencias.
- **`/admin-bot-config equipo`** — Roles admin, mod y veto del bot: lista y elección.
- **`/admin-bot-config exportar-datos`** — Exporta la configuración de este servidor a un archivo.
- **`/admin-bot-config historial`** — Muestra los últimos cambios de la configuración.
- **`/admin-bot-config importar-datos`** — Importa una configuración desde un archivo exportado con /admin-bot-config exportar-datos.
- **`/admin-bot-config limpiar-canal`** — Canales y roles borrados: qué se limpiará de la configuración y cuándo (tras 7 días).
- **`/admin-bot-config permisos`** — Muestra el nivel de permiso de un miembro y por qué.
- **`/admin-bot-config respuestas`** — Respuestas del bot: privadas, borradas tras un rato, colores.
- **`/admin-bot-config restablecer`** — Reinicia la configuración de este servidor (y, si se pide, todos los datos tras 30 días).
- **`/admin-bot-config revertir`** — Restaura el valor anterior de un cambio.
- **`/admin-bot-config sincronizar`** — Reescribe los permisos de los comandos de este servidor.

## admin-economía

- **`/admin-economía anuncios clan-definir`** — Define el canal donde anunciar el top 3 de gremios del mes.
- **`/admin-economía anuncios clan-off`** — Desactiva el anuncio automático del top 3 de gremios.
- **`/admin-economía anuncios ganadores-definir`** — Define el canal donde anunciar los ganadores del mes.
- **`/admin-economía anuncios ganadores-off`** — Desactiva el anuncio de los ganadores del mes.
- **`/admin-economía asignar-ganador`** — Premio de ganador: da monedas a un miembro, desde la caja del servidor.
- **`/admin-economía asignar-sala`** — Premio de participación: da monedas a quien está AHORA en voz, desde la caja del servidor.
- **`/admin-economía caja-premium`** — Desbloquea un mes de bot premium gastando de la caja.
- **`/admin-economía cofre`** — Hace aparecer cofres de monedas en un canal.
- **`/admin-economía drop`** — Drops aleatorios: probabilidad, importes, pausa y canal.
- **`/admin-economía estado`** — Todas las reglas de la economía de una vez.
- **`/admin-economía estadísticas`** — Monedas en circulación en el servidor y cómo se reparten.
- **`/admin-economía limites`** — Saldo inicial, tope de saldo, apuestas de los juegos y saldo de quien se va.
- **`/admin-economía monedas`** — Modifica el saldo de un miembro.
- **`/admin-economía premios`** — Premio diario, racha de días, semanal, mensual y trabajo.
- **`/admin-economía regalable`** — Decide si un objeto de la tienda se puede regalar.
- **`/admin-economía reiniciar`** — Reinicia los saldos de todo el servidor (escribe el nombre del servidor).
- **`/admin-economía rol`** — Añade o quita monedas a todos los miembros de un rol.
- **`/admin-economía tienda-añadir`** — Añade un objeto a la tienda.
- **`/admin-economía tienda-editar`** — Cambia un objeto de la tienda (precio, existencias, rol requerido...).
- **`/admin-economía tienda-quitar`** — Quita un objeto de la tienda.
- **`/admin-economía vaciar-inventarios`** — Vacía los inventarios de todo el servidor (escribe el nombre del servidor).

## admin-economía-tienda

- **`/admin-economía-tienda evento aleatorios`** — Enciende o apaga los eventos aleatorios del servidor en un canal.
- **`/admin-economía-tienda evento bonus`** — Deja en el chat un bonus por tiempo: el primero que lo coge gana más durante un rato.
- **`/admin-economía-tienda evento cerrar`** — Cierra el evento de monedas en curso.
- **`/admin-economía-tienda evento código`** — Lanza un código en el chat: quien lo escriba primero gana las monedas.
- **`/admin-economía-tienda evento iniciar`** — Inicia el evento: quien escribe en el canal recibe monedas.
- **`/admin-economía-tienda evento rifa`** — Una rifa pagada por la caja del servidor: quien pulsa puede ganar el premio.
- **`/admin-economía-tienda evento servidor`** — Bonus por tiempo para todo el servidor, al instante (trabajo y premio).
- **`/admin-economía-tienda fondo dar`** — Da a un miembro un objeto donado al fondo de premios.
- **`/admin-economía-tienda ganancia crear`** — Crea un comando de ganancia: quien lo usa recibe monedas, con una pausa.
- **`/admin-economía-tienda ganancia eliminar`** — Elimina un comando de ganancia del servidor.
- **`/admin-economía-tienda objeto-acción`** — Qué hace un objeto de la tienda al usarlo: monedas, un rol o una criatura.
- **`/admin-economía-tienda oferta cerrar`** — Cierra al instante la oferta relámpago de un objeto.
- **`/admin-economía-tienda oferta relámpago`** — Lanza una oferta relámpago por tiempo con botón para comprar.
- **`/admin-economía-tienda receta crear`** — Crea una receta: ciertos objetos se convierten en otro objeto.
- **`/admin-economía-tienda receta eliminar`** — Elimina una receta.
- **`/admin-economía-tienda rotacion cuántos`** — Cuántos objetos rotativos hay en el escaparate cada día (0 = apagado).
- **`/admin-economía-tienda rotacion objeto`** — Pone un objeto entre los que rotan (o lo quita).
- **`/admin-economía-tienda salarios coche`** — Paga los sueldos solo a una hora (UTC) y elige las monedas por mensaje.
- **`/admin-economía-tienda salarios configurar-valor`** — Sueldo (positivo) o impuesto (negativo) para un rol.
- **`/admin-economía-tienda salarios elimina`** — Quita el sueldo o el impuesto de un rol.
- **`/admin-economía-tienda salarios lista`** — Los sueldos e impuestos por rol, y las reglas de los mensajes.
- **`/admin-economía-tienda salarios loteria`** — Precio de la lotería y cuota de pérdidas reembolsada.
- **`/admin-economía-tienda voto`** — El premio que da el servidor a quien vota al bot (sin valores: el estado).

## admin-juegos

- **`/admin-juegos cartas paquetes`** — Qué paquetes de cartas están activados en el servidor.
- **`/admin-juegos coche quitar-foto`** — Quita la foto de un coche de un miembro (una o todas).
- **`/admin-juegos conteo canal`** — Elige los canales donde se cuenta (hasta 10) y cómo.
- **`/admin-juegos conteo hito`** — Rol o mensaje cuando el conteo toca un número.
- **`/admin-juegos conteo importar`** — Lleva a un canal las puntuaciones de un archivo CSV o JSON.
- **`/admin-juegos conteo reglas`** — Castigo tras un fallo y rol de quien contó último.
- **`/admin-juegos lienzo ajustes`** — Pausa, coste de saltarla y página pública del lienzo.
- **`/admin-juegos lienzo bloquear`** — Bloquea a una persona del lienzo de píxeles.
- **`/admin-juegos lienzo desbloquear`** — Quita el bloqueo del lienzo de píxeles a una persona.
- **`/admin-juegos lienzo quitar-usuario`** — Quita del lienzo todos los píxeles puestos por una persona.
- **`/admin-juegos lienzo reiniciar`** — Vacía todo el lienzo de píxeles del servidor.
- **`/admin-juegos mecanografía añadir`** — Añade un texto para la mecanografía (ventana).
- **`/admin-juegos mecanografía eliminar-elemento`** — Quita un texto de mecanografía.
- **`/admin-juegos mecanografía listar`** — Los textos de mecanografía del servidor.
- **`/admin-juegos puntuaciones reiniciar`** — Reinicia las puntuaciones de una competición (con confirmación).
- **`/admin-juegos quiz cargar`** — Carga preguntas para el quiz desde un archivo CSV o JSON.
- **`/admin-juegos quiz eliminar-elemento`** — Quita una pregunta cargada por el servidor.
- **`/admin-juegos quiz listar`** — Las preguntas del quiz cargadas por el servidor.
- **`/admin-juegos quiz reglas`** — Reglas del quiz: puntos, tiempo, respuesta mostrada, el bot juega.
- **`/admin-juegos servicios`** — Enciende o apaga los servicios externos: imágenes de Lemmy y búsqueda de GIF.
- **`/admin-juegos suspensión`** — Suspende a una persona del juego, rehabilítala o decide sobre su solicitud de revisión.
- **`/admin-juegos teléfono bloquear`** — Bloquea o desbloquea a una persona u otro servidor del teléfono.
- **`/admin-juegos teléfono canal`** — El canal del teléfono del servidor.
- **`/admin-juegos teléfono consentimiento`** — Enciende o apaga el teléfono: apagado por defecto.
- **`/admin-juegos teléfono libro`** — Las últimas llamadas del servidor: solo servidor, hora y duración.

## admin-sorteos

- **`/admin-sorteos cancelar`** — Cancela un sorteo en curso, sin ganadores.
- **`/admin-sorteos cerrar`** — Cierra un sorteo antes de tiempo y sortea los ganadores.
- **`/admin-sorteos editar`** — Cambia duración, ganadores, premio o imagen de un sorteo.
- **`/admin-sorteos guiado`** — Crea un sorteo paso a paso: premio, duración, canal y requisitos.
- **`/admin-sorteos iniciar`** — Inicia un sorteo.
- **`/admin-sorteos lista`** — Los sorteos en curso en el servidor.
- **`/admin-sorteos opciones`** — Aspecto, mensajes, registro y roles excluidos de los sorteos.
- **`/admin-sorteos participantes`** — Quién participa en un sorteo, en páginas de 20.
- **`/admin-sorteos plantilla`** — Plantillas de sorteo: guarda, lista, elimina, inicia.
- **`/admin-sorteos programados`** — Sorteos programados: lista (también los fallidos) o cancela.

## admin-invitaciones

- **`/admin-invitaciones ajustes`** — Registro de invitaciones, enlace personal y entradas no contadas.
- **`/admin-invitaciones bonus`** — Añade o quita invitaciones a un miembro (puntos del equipo).
- **`/admin-invitaciones borrar`** — Borra invitaciones: una, las poco usadas o las de un canal.
- **`/admin-invitaciones crear`** — Crea una invitación sin caducidad, con nombre y rol.
- **`/admin-invitaciones códigos`** — Los códigos de invitación creados por un miembro, en páginas de 10.
- **`/admin-invitaciones estadísticas`** — Cuántos miembros traídos por invitaciones se quedan y siguen activos.
- **`/admin-invitaciones etiqueta`** — Pon nombre a un código, con un rol para quien entra.
- **`/admin-invitaciones excluir`** — Oculta miembros o roles del ranking de invitaciones.
- **`/admin-invitaciones exportar`** — Exporta entradas, ranking o códigos a un archivo.
- **`/admin-invitaciones realinear`** — Relee las invitaciones de Discord y las compara con las entradas guardadas.
- **`/admin-invitaciones reiniciar`** — Borra el historial de invitaciones y los bonus del servidor.

## admin-niveles

- **`/admin-niveles anuncio`** — Dónde y cuándo anunciar las subidas de nivel.
- **`/admin-niveles diagnóstico`** — Explica por qué un miembro no gana XP en un canal.
- **`/admin-niveles excluir`** — Un canal, una categoría o un rol no da XP (repítelo para quitarlo).
- **`/admin-niveles miembro`** — Modifica la XP y el nivel de un miembro.
- **`/admin-niveles mostrar`** — Muestra los ajustes de niveles de este servidor.
- **`/admin-niveles multiplicador`** — XP multiplicada en un canal o para un rol (factor 1 = quita la regla).
- **`/admin-niveles premios añadir`** — Asigna un rol a quien alcanza un nivel.
- **`/admin-niveles premios lista`** — Muestra los roles de premio configurados en este servidor.
- **`/admin-niveles premios modo`** — Roles de premio: consérvalos todos o solo el más alto.
- **`/admin-niveles premios quitar`** — Quita un rol de premio configurado.
- **`/admin-niveles progresos`** — Enciende o apaga misiones, rachas, hitos y pases, y fija el objetivo del servidor.
- **`/admin-niveles ranking-roles`** — Un rol al primero del ranking de XP, a los 3 primeros o a los 10 primeros (se actualiza cada hora).
- **`/admin-niveles reiniciar coche`** — Reinicia a quien se va o es vetado; bloquea XP y reinicios al propietario.
- **`/admin-niveles reiniciar importar`** — Carga XP desde un archivo JSON o CSV exportado de otro bot.
- **`/admin-niveles reiniciar restaurar`** — Restaura la XP de una copia de seguridad (válida 30 días).
- **`/admin-niveles reiniciar servidor`** — Reinicia la XP de todo el servidor (antes hace una copia de seguridad).
- **`/admin-niveles tarjeta`** — Muestra u oculta en este servidor los fondos con imagen de tarjetas y perfiles.
- **`/admin-niveles tienda`** — Pide confirmación antes de cada compra en la tienda (se puede apagar).
- **`/admin-niveles xp`** — Cuánta XP y monedas se ganan, y cómo se suman los multiplicadores.

## admin-niveles-ganancia

- **`/admin-niveles-ganancia canales`** — Da XP en todos los canales salvo los excluidos, o solo en los de la lista.
- **`/admin-niveles-ganancia comandos`** — Enciende o apaga la XP por usar comandos slash (apagado por defecto).
- **`/admin-niveles-ganancia contextos`** — Si hilos, publicaciones de foros y chats de canales de voz dan XP.
- **`/admin-niveles-ganancia formula`** — Elige la curva de niveles y recalcula los niveles de todos.
- **`/admin-niveles-ganancia mensajes`** — XP por mensaje: fija o por palabra, más el bonus por mensajes largos o con imágenes.
- **`/admin-niveles-ganancia prefijos`** — Prefijos de otros bots: los mensajes que empiezan así no dan XP.
- **`/admin-niveles-ganancia reacciones`** — XP por las reacciones puestas y recibidas (apagado por defecto).
- **`/admin-niveles-ganancia voz`** — XP en voz: personas mínimas en el canal y control anti-farmeo.

## admin-niveles-rep

- **`/admin-niveles-rep ajustes`** — Enciende la reputación y elige nombre, pausa, límites, roles y «gracias».
- **`/admin-niveles-rep borrar`** — Pone a cero la reputación de un miembro.
- **`/admin-niveles-rep configurar-valor`** — Fija los puntos de reputación de un miembro.
- **`/admin-niveles-rep premio`** — Roles dados al llegar a un umbral de reputación (sin umbral: la lista).
- **`/admin-niveles-rep reiniciar`** — Reinicia la reputación de todo el servidor (hace falta la palabra de confirmación).

## admin-registro

- **`/admin-registro archivo-canal`** — Descarga en un archivo los últimos mensajes de un canal, también los recién borrados.
- **`/admin-registro buscar canal`** — Muestra el historial de eventos de un canal.
- **`/admin-registro buscar rol`** — Muestra el historial de eventos de un rol.
- **`/admin-registro buscar usuario`** — Muestra el historial de eventos de un usuario.
- **`/admin-registro canal`** — Define el canal (o el foro) de los registros del servidor.
- **`/admin-registro crear-canales`** — Crea una categoría privada con un canal por cada tipo de registro.
- **`/admin-registro crear-foro`** — Crea un foro privado para los registros: una publicación por cada tipo.
- **`/admin-registro estado`** — Muestra adónde van los registros del servidor.
- **`/admin-registro eventos`** — Enciende o apaga cada evento de los registros.
- **`/admin-registro exportar`** — Exporta el historial de eventos completo del servidor como archivo JSON.
- **`/admin-registro formato`** — Escribe tú el texto de un evento de registro, con marcadores. Sin texto, vuelve al de antes.
- **`/admin-registro ignorar`** — Qué no registran los registros (canales, usuarios, roles; textos solo en los mensajes).
- **`/admin-registro instantanea`** — Un canal en una página web privada que caduca. Crea, lista o quita.
- **`/admin-registro ruta`** — Manda un solo tipo de evento a un canal propio. Sin canal, vuelve al canal del grupo.
- **`/admin-registro vista-foro`** — Un foro con una publicación por canal o por caso. Sin foro, la vista se apaga.
- **`/admin-registro webhook`** — Manda los registros por un webhook del canal, agrupados, con límites propios.

## admin-mensajes

- **`/admin-mensajes coche`** — Automatismos: citas, corrección de enlaces, publicación de anuncios, acortador.
- **`/admin-mensajes embed botones`** — Añade o quita los botones de un embed (enlace o mostrar tag).
- **`/admin-mensajes embed color`** — El color predeterminado de tus embeds (vacío para quitarlo).
- **`/admin-mensajes embed crear`** — Crea un embed y mira la vista previa.
- **`/admin-mensajes embed editar`** — Cambia un embed guardado (y el mensaje ya publicado).
- **`/admin-mensajes embed eliminar`** — Elimina un embed guardado (el mensaje publicado se queda).
- **`/admin-mensajes embed json`** — Importa un embed desde un JSON o expórtalo a un archivo.
- **`/admin-mensajes embed lista`** — Muestra los embeds guardados.
- **`/admin-mensajes embed publicar`** — Envía un embed guardado a un canal.
- **`/admin-mensajes escribir`** — Haz que el bot escriba un mensaje en un canal.
- **`/admin-mensajes fijos configurar-valor`** — Define el mensaje sticky de un canal.
- **`/admin-mensajes fijos lista`** — Lista los mensajes fijos del servidor.
- **`/admin-mensajes fijos quitar`** — Quita el mensaje sticky de un canal.
- **`/admin-mensajes programados cancelar`** — Cancela un mensaje programado.
- **`/admin-mensajes programados crear`** — Programa un mensaje.
- **`/admin-mensajes programados lista`** — Muestra los mensajes programados de este servidor.
- **`/admin-mensajes programados saltar`** — Salta la próxima vuelta de un mensaje que se repite.
- **`/admin-mensajes recordatorio`** — Para el equipo: los recordatorios configurados en este servidor.

## admin-mensajes-tags

- **`/admin-mensajes-tags acciones`** — Acciones seguras de un tag: rol, mensaje, reacción (hasta 3).
- **`/admin-mensajes-tags alias`** — Nombres alternativos de un tag (como máximo 3).
- **`/admin-mensajes-tags creadores`** — Elige el rol de quien puede crear tags propios con /utilidades-servidor tag crear.
- **`/admin-mensajes-tags crear`** — Crea un comando personalizado.
- **`/admin-mensajes-tags editar`** — Cambia un comando personalizado.
- **`/admin-mensajes-tags eliminar`** — Elimina un comando personalizado.
- **`/admin-mensajes-tags exportar`** — Exporta los tags del servidor a un código o a un archivo.
- **`/admin-mensajes-tags grupos`** — Reglas por grupo de tags: un solo canal y/o un rol requerido.
- **`/admin-mensajes-tags importar`** — Importa tags desde un código o un archivo JSON.
- **`/admin-mensajes-tags info`** — Ficha de un tag: autor, usos, nombres alternativos y texto en bruto.
- **`/admin-mensajes-tags lista`** — Muestra los comandos personalizados del servidor.
- **`/admin-mensajes-tags opciones`** — Cómo se comporta un tag: permiso, objetivo, dónde responde.
- **`/admin-mensajes-tags prefijo`** — Añade un prefijo junto a «!» para usar comandos escribiendo en el canal.
- **`/admin-mensajes-tags prohibiciones`** — Prohíbe un tag a un rol, un canal o un usuario (como máximo 10 por lista).
- **`/admin-mensajes-tags reemplazar`** — Cambia un texto en todos los tags, tras la vista previa.
- **`/admin-mensajes-tags respuestas`** — Dale a un tag hasta 5 respuestas, cada una con su peso.

## admin-módulos

- **`/admin-módulos candidaturas crear`** — Crea un formulario o una candidatura.
- **`/admin-módulos candidaturas eliminar`** — Elimina un formulario y sus respuestas.
- **`/admin-módulos candidaturas lista`** — Los formularios de este servidor.
- **`/admin-módulos citas acción`** — Exporta, importa o elimina las citas (JSON).
- **`/admin-módulos contadores categoría`** — Crea una categoría con los contadores más usados.
- **`/admin-módulos contadores crear`** — Crea un canal que muestra un número.
- **`/admin-módulos contadores editar`** — Cambia la etiqueta o el objetivo de un contador.
- **`/admin-módulos contadores eliminar`** — Deja de actualizar un contador (el canal se queda).
- **`/admin-módulos contadores lista`** — Muestra los contadores del servidor.
- **`/admin-módulos contadores reiniciar`** — Deja de actualizar todos los contadores (los canales se quedan).
- **`/admin-módulos cumpleaños canal`** — Elige el canal de las felicitaciones (vacío para apagarlas).
- **`/admin-módulos cumpleaños estado`** — Cómo están configuradas las felicitaciones de cumpleaños.
- **`/admin-módulos cumpleaños miembro`** — Registra el cumpleaños de un miembro (solo día y mes).
- **`/admin-módulos cumpleaños rol`** — Un rol durante 24 horas para quien cumple años (vacío para quitarlo).
- **`/admin-módulos destacados configurar-valor`** — Elige el canal del tablón y el umbral de estrellas.
- **`/admin-módulos destacados desactivar`** — Apaga el tablón.
- **`/admin-módulos destacados estado`** — Cómo está configurado el tablón.
- **`/admin-módulos destacados excluidos`** — Canales que nunca llegan al tablón (como máximo 25).
- **`/admin-módulos destacados umbral`** — Cambia cuántas estrellas hacen falta para entrar en el tablón.
- **`/admin-módulos encuestas pesos`** — Da un peso al voto de un rol en las encuestas (máx. 25 roles).
- **`/admin-módulos estadísticas ajustes`** — Filtros de las estadísticas: canales, miembros, roles, quién las ve.
- **`/admin-módulos estadísticas diagnóstico`** — ¿Por qué no se cuentan las estadísticas?
- **`/admin-módulos estadísticas exportar`** — Exporta en un archivo ZIP las estadísticas, los contadores y las reglas del servidor.
- **`/admin-módulos estadísticas lista`** — Muestra reglas y exclusiones de las estadísticas.
- **`/admin-módulos estadísticas rol-asignar`** — Da un rol a quien está activo y quítalo a quien deja de estarlo.
- **`/admin-módulos estadísticas rol-eliminar`** — Elimina una regla de los roles por actividad.

## admin-música

- **`/admin-música ajustes`** — Cambia los ajustes de música del servidor.
- **`/admin-música canal-solicitudes`** — Canal donde se escribe un título para ponerlo en cola, con el reproductor.
- **`/admin-música resumen`** — Muestra todos los ajustes de música del servidor.
- **`/admin-música sonido-compartir`** — Elige si los sonidos del servidor se usan en otros servidores y viceversa.
- **`/admin-música sonido-roles`** — Quién puede usar un sonido: roles permitidos o prohibidos.

## admin-roles

- **`/admin-roles coche añadir`** — Añade un rol que se da automáticamente a quien entra.
- **`/admin-roles coche lista`** — Muestra los roles automáticos del servidor.
- **`/admin-roles coche quitar`** — Quita un rol que se da automáticamente a quien entra.
- **`/admin-roles coche recordar-roles-salida`** — Elige qué roles se devuelven a quien vuelve y cuáles nunca.
- **`/admin-roles coche recordar-roles`** — Devuelve los roles a quien se va y vuelve en un tiempo determinado.
- **`/admin-roles coche sincronizar`** — Da los roles automáticos también a los miembros que ya están en el servidor.
- **`/admin-roles crear`** — Crea un rol nuevo.
- **`/admin-roles dar`** — Da uno o más roles a un miembro, también por un tiempo.
- **`/admin-roles diagnóstico`** — Descubre por qué el bot no puede dar un rol.
- **`/admin-roles editar`** — Cambia nombre, color y opciones de un rol.
- **`/admin-roles elección`** — Roles que los miembros se toman solos con /utilidades rol.
- **`/admin-roles masivo-parar`** — Detiene la operación masiva en curso.
- **`/admin-roles masivo`** — Da o quita un rol a muchos miembros a la vez, con filtros.
- **`/admin-roles quitar`** — Quita uno o más roles a un miembro, también por un tiempo.
- **`/admin-roles reiniciar`** — Quita todos los roles a un miembro, con confirmación.
- **`/admin-roles voz`** — Un rol para quien está en un canal de voz.

## admin-roles-menu

- **`/admin-roles-menu acceso`** — Limita un menú a ciertos roles o excluye otros.
- **`/admin-roles-menu añadir-varios`** — Añade a un menú varias parejas emoji-rol de una vez.
- **`/admin-roles-menu añadir`** — Añade una opción a un menú de roles.
- **`/admin-roles-menu canal`** — Crea un canal para los menús de roles: todos leen, solo escribe el bot.
- **`/admin-roles-menu colores`** — Usa los roles de un menú «unique» como paleta de colores del nombre.
- **`/admin-roles-menu crear`** — Crea un nuevo menú de roles.
- **`/admin-roles-menu editar`** — Cambia título, descripción o comportamiento de un menú ya publicado.
- **`/admin-roles-menu eliminar`** — Elimina un menú de roles.
- **`/admin-roles-menu grupo`** — Une varios menús: entre todos se conserva un solo rol. Nombre vacío: desvincula.
- **`/admin-roles-menu guiada`** — Crea un menú de roles por pasos: tipo, texto, canal, roles y emojis.
- **`/admin-roles-menu imagen`** — Pon una imagen dentro del mensaje del menú (adjunto o dirección).
- **`/admin-roles-menu lista`** — Muestra los menús de roles del servidor, con los ID.
- **`/admin-roles-menu mover`** — Engancha o mueve un menú de reacciones a un mensaje ya escrito.
- **`/admin-roles-menu opción`** — Cambia emoji, etiqueta, descripción, color o lugar de una opción de un menú.
- **`/admin-roles-menu personal`** — Concede o quita a un miembro el rol personal (nombre y color elegidos por él).
- **`/admin-roles-menu plantilla`** — Crea un menú desde una plantilla lista: verificación, notificaciones, colores, intereses.
- **`/admin-roles-menu quitar`** — Quita una opción de un menú de roles.
- **`/admin-roles-menu reparar`** — Vuelve a poner las reacciones del bot en un menú de reacciones si alguien las quitó.
- **`/admin-roles-menu roles-extra`** — Una opción de un menú da también otros roles (como máximo 5 en total).
- **`/admin-roles-menu vaciar`** — Elimina todos los menús de roles del servidor, o de un canal.

## admin-seguridad

- **`/admin-seguridad alt lista`** — Las cuentas duplicadas halladas por la verificación web.
- **`/admin-seguridad escalada activar`** — Activa la escalera de escalada.
- **`/admin-seguridad escalada definir-paso`** — Configura la acción de un nivel de la escalera.
- **`/admin-seguridad escalada desactivar`** — Desactiva la escalera de escalada.
- **`/admin-seguridad escalada días-reinicio`** — Días de buena conducta para reiniciar el recuento.
- **`/admin-seguridad escalada quitar-paso`** — Quita un nivel de la escalera personalizada.
- **`/admin-seguridad escalada restablecer`** — Reinicia el recuento de infracciones de un miembro.
- **`/admin-seguridad escalada situación`** — Muestra la escalera de escalada configurada.
- **`/admin-seguridad mapa-calor`** — Muestra qué roles tienen permisos críticos y quién los tiene.
- **`/admin-seguridad puntos`** — Calcula la puntuación de seguridad del servidor con consejos.
- **`/admin-seguridad pánico activar`** — Activa el pánico: bloqueo total con las reglas de emergencia.
- **`/admin-seguridad pánico configurar`** — Ajustes del pánico: roles avisados, categorías excluidas, desbloqueo, reglas.
- **`/admin-seguridad pánico estado`** — Muestra si el servidor está bloqueado y los ajustes del pánico.
- **`/admin-seguridad pánico quitar`** — Apaga el pánico y reabre el servidor como estaba.
- **`/admin-seguridad red aislamiento-quitar`** — Quita el aislamiento puesto por la red a una cuenta comprometida.
- **`/admin-seguridad red ajustes`** — Red de protección: avisos de otros servidores y aislamientos de seguridad.
- **`/admin-seguridad red vetar`** — Red opcional de vetos: únete, elige propuesta o automático, anula.
- **`/admin-seguridad trampa-spam`** — Configura los canales trampa y de registro de la Spam Trap.
- **`/admin-seguridad veto-global activar`** — Únete a la red de vetos globales (propaga y recibe).
- **`/admin-seguridad veto-global comprobar`** — En cuántos servidores de la red este usuario fue vetado por la Spam Trap.
- **`/admin-seguridad veto-global desactivar`** — Abandona la red de vetos globales.
- **`/admin-seguridad veto-global situación`** — Muestra el estado y la historia reciente del veto global.

## admin-seguridad-antinuke

- **`/admin-seguridad-antinuke acción-castigo`** — Qué hacer con el autor de una acción destructiva masiva.
- **`/admin-seguridad-antinuke activar`** — Activa o desactiva el Anti-Nuke.
- **`/admin-seguridad-antinuke canal-alarmas`** — Elige adónde llegan las alarmas del Anti-Nuke (canal o foro).
- **`/admin-seguridad-antinuke casos`** — Registro de los ataques detenidos: lista o detalle de un caso.
- **`/admin-seguridad-antinuke confiables-añadir`** — Exime a un usuario, bot o webhook de los controles Anti-Nuke.
- **`/admin-seguridad-antinuke confiables-lista`** — Lista quién está exento de los controles Anti-Nuke y con qué límites.
- **`/admin-seguridad-antinuke confiables-quitar`** — Quita a un usuario, bot o webhook de la lista de confiables Anti-Nuke.
- **`/admin-seguridad-antinuke guardias`** — Protecciones sobre acciones sueltas: permisos de roles, roles a miembros, enlaces, bots.
- **`/admin-seguridad-antinuke limites-valor`** — Configura el umbral de detección de una categoría.
- **`/admin-seguridad-antinuke recuperación`** — Activa/desactiva la recreación automática de canales/roles borrados durante un ataque.
- **`/admin-seguridad-antinuke situación`** — Muestra la configuración actual del Anti-Nuke.
- **`/admin-seguridad-antinuke soltar`** — Quita la cuarentena al autor de un caso y le devuelve los roles.

## admin-seguridad-antiraid

- **`/admin-seguridad-antiraid activar`** — Activa o desactiva el Anti-Raid.
- **`/admin-seguridad-antiraid avatar-control`** — Activa/desactiva la detección de avatar ausente.
- **`/admin-seguridad-antiraid canal-avisos`** — Canal donde recibir las alertas de seguridad (Anti-Raid + Anti-Nuke).
- **`/admin-seguridad-antiraid cierre-acción`** — Qué hacer cuando se detecta un raid.
- **`/admin-seguridad-antiraid control-usuario`** — Activa/desactiva la detección de patrones de nombre de usuario sospechosos.
- **`/admin-seguridad-antiraid cuarentena-retener`** — Impide que quien no es de confianza quite la cuarentena a mano.
- **`/admin-seguridad-antiraid denunciar`** — Avisa a quien gestiona el bot de un raid que no se reconoció.
- **`/admin-seguridad-antiraid edad-cuenta`** — Edad mínima de la cuenta para no ser considerada sospechosa.
- **`/admin-seguridad-antiraid filtro-entrada`** — Acción para un filtro de entrada (vale también fuera de un raid).
- **`/admin-seguridad-antiraid lista`** — Archivo con todas las cuentas de los raids de las últimas horas.
- **`/admin-seguridad-antiraid nivel-actual`** — Niveles de alerta: normal, alerta, alto, bloqueo.
- **`/admin-seguridad-antiraid nombres-prohibidos`** — Lista de palabras o patrones (con *) prohibidos en los nombres de quien entra.
- **`/admin-seguridad-antiraid ping-roles`** — Roles del equipo mencionados en la primera alarma de un raid (vacío: ninguno).
- **`/admin-seguridad-antiraid señales`** — Señales de raid en las últimas entradas y acción sobre quien entró antes.
- **`/admin-seguridad-antiraid situación`** — Muestra la configuración actual del Anti-Raid.
- **`/admin-seguridad-antiraid soltar`** — Quita la cuarentena a un miembro (la forma correcta, con el bloqueo activo).
- **`/admin-seguridad-antiraid tasa-ingresos`** — Configura el límite de entradas en un intervalo de tiempo.

## admin-seguridad-verificación

- **`/admin-seguridad-verificación configuración`** — Configura el Verify.
- **`/admin-seguridad-verificación enviar`** — Reenvía a un miembro el mensaje para verificarse.
- **`/admin-seguridad-verificación estadísticas`** — Entradas, salidas, captchas y verificaciones.
- **`/admin-seguridad-verificación intentos`** — Intentos de verificación de un usuario.
- **`/admin-seguridad-verificación lista-blanca-añadir`** — Añade un usuario a la lista blanca.
- **`/admin-seguridad-verificación lista-blanca-quitar`** — Quita un usuario de la lista blanca.
- **`/admin-seguridad-verificación lista-negra-añadir`** — Añade un usuario a la lista negra.
- **`/admin-seguridad-verificación lista-negra-quitar`** — Quita un usuario de la lista negra.
- **`/admin-seguridad-verificación manual`** — Verifica a mano a un miembro, sin controles.
- **`/admin-seguridad-verificación opciones`** — Rol «no verificado» y roles extra.
- **`/admin-seguridad-verificación panel`** — Publica el panel de verificación.
- **`/admin-seguridad-verificación tiempos`** — Recordatorio, tiempo máximo, acción a quien falla, verificación solo a sospechosos.

## admin-ticket

- **`/admin-ticket archivo`** — Canal donde el bot archiva la transcripción de cada ticket cerrado.
- **`/admin-ticket bloxlink`** — Pon o quita la clave de Bloxlink del servidor (para el perfil de Roblox en los tickets).
- **`/admin-ticket categoría añadir`** — Añade (o actualiza) una categoría de tickets.
- **`/admin-ticket categoría lista`** — Lista las categorías de tickets configuradas.
- **`/admin-ticket categoría quitar`** — Quita una categoría de tickets.
- **`/admin-ticket cerrar-todos`** — Cierra los tickets abiertos (hasta 25 a la vez).
- **`/admin-ticket cierre-auto`** — Cierra los tickets parados desde hace N minutos (0 = apagado).
- **`/admin-ticket configuración`** — Configura la categoría (y opcionalmente el rol de soporte) de los tickets.
- **`/admin-ticket etiquetas añadir`** — Crea una etiqueta de color para los tickets (máx. 25).
- **`/admin-ticket etiquetas lista`** — Lista las etiquetas de los tickets.
- **`/admin-ticket etiquetas quitar`** — Quita una etiqueta (desaparece de los tickets que la tienen).
- **`/admin-ticket limite`** — Cuántos tickets abiertos a la vez puede tener cada usuario (por defecto 1).
- **`/admin-ticket lista-negra-es`** — Usuarios y roles que no pueden abrir tickets.
- **`/admin-ticket modmail activar`** — Enciende o apaga el ModMail (tickets por MD).
- **`/admin-ticket modmail bloquear`** — Bloquea o desbloquea a un usuario del ModMail.
- **`/admin-ticket modmail opciones`** — Opciones del ModMail: respuestas anónimas, reenvío, confirmación.
- **`/admin-ticket panel`** — Publica el panel de apertura de tickets en este canal.
- **`/admin-ticket recordatorio-ticket`** — Recordatorio tras N minutos sin equipo (0 = apagado).
- **`/admin-ticket registro`** — Qué acciones de los tickets van al registro y a qué canal.
- **`/admin-ticket respuestas articulo`** — Base de conocimiento: nuevo artículo, corrígelo o elimínalo.
- **`/admin-ticket respuestas editar`** — Corrige una respuesta estándar.
- **`/admin-ticket respuestas eliminar`** — Elimina una respuesta estándar.
- **`/admin-ticket respuestas estandar`** — Respuestas estándar aprendidas por el equipo.
- **`/admin-ticket respuestas lista`** — Lista las respuestas estándar del servidor.
- **`/admin-ticket rol añadir`** — Añade un rol de soporte.
- **`/admin-ticket rol lista`** — Lista los roles de soporte configurados.
- **`/admin-ticket rol quitar`** — Quita un rol de soporte.
- **`/admin-ticket stats`** — Estadísticas del sistema de tickets.
- **`/admin-ticket suspender`** — Suspende la apertura de tickets (sin motivo: reanuda).
- **`/admin-ticket voto`** — Voto con estrellas por MD al cerrar.

## admin-ticket-opciones

- **`/admin-ticket-opciones acceso`** — Quién puede abrir: reglas por rol, leídas de arriba abajo.
- **`/admin-ticket-opciones avisos`** — A quién avisar al abrir y primer mensaje fijado.
- **`/admin-ticket-opciones canal`** — Nombre del canal, categorías de reserva y tickets como hilos privados.
- **`/admin-ticket-opciones cierre`** — Confirmación, cierre en dos pasos, cerrados, nombres.
- **`/admin-ticket-opciones espera`** — Mueve a una categoría los tickets que esperan al usuario.
- **`/admin-ticket-opciones horarios`** — Horarios de apertura y qué pasa fuera de horario.
- **`/admin-ticket-opciones limites`** — Tope de tickets abiertos, pausa y roles exentos.
- **`/admin-ticket-opciones mensajes`** — MD al usuario y textos de toma y suelta.
- **`/admin-ticket-opciones mostrar`** — Todas las opciones de un panel.
- **`/admin-ticket-opciones permisos`** — Permisos del usuario, observadores, roles durante, equipo.
- **`/admin-ticket-opciones reglas`** — Reglas: si nadie escribe en N minutos, cierra, elimina o escribe.
- **`/admin-ticket-opciones toma`** — Toma a cargo: categoría, exclusiva, asignación automática.

## admin-ticket-paneles

- **`/admin-ticket-paneles apariencia`** — Color del botón, texto del menú y mensaje de apertura de un panel.
- **`/admin-ticket-paneles crear`** — Crea un panel de tickets.
- **`/admin-ticket-paneles duplicar`** — Duplica un panel ya configurado, o copia una respuesta guardada a otro panel.
- **`/admin-ticket-paneles eliminar-elemento`** — Elimina un panel y su formulario.
- **`/admin-ticket-paneles formulario-añadir`** — Añade una pregunta al formulario (máx. 5).
- **`/admin-ticket-paneles formulario-copiar`** — Copia el formulario de un panel a otro (sustituye sus preguntas).
- **`/admin-ticket-paneles formulario-mostrar`** — Muestra las preguntas del formulario de un panel.
- **`/admin-ticket-paneles formulario-quitar`** — Quita una pregunta del formulario.
- **`/admin-ticket-paneles lista`** — Lista los paneles de tickets del servidor.
- **`/admin-ticket-paneles motivo-añadir`** — Añade un motivo guardado al panel (máx. 24).
- **`/admin-ticket-paneles motivo-quitar`** — Quita un motivo guardado del panel (sin número: los lista).
- **`/admin-ticket-paneles plantilla`** — Importa una plantilla de panel lista (formulario, motivos, respuestas).
- **`/admin-ticket-paneles publicar`** — Publica aquí los botones de uno o más paneles.

## admin-torneo

- **`/admin-torneo abrir`** — Abre el torneo: los jugadores pueden inscribirse.
- **`/admin-torneo ajustes`** — Regla del micrófono y días de revisión de las grabaciones.
- **`/admin-torneo cerrar`** — Cierra el torneo.
- **`/admin-torneo crear`** — Crea un torneo (borrador hasta que lo abras).
- **`/admin-torneo código`** — Genera el código del torneo para dar a los jugadores en el briefing.
- **`/admin-torneo documento`** — Define EULA, contratos, privacidad o reglas de este torneo.
- **`/admin-torneo equipo`** — Canal del equipo del torneo para avisos anti-trampas
- **`/admin-torneo espacio`** — El espacio S3 del servidor para grabaciones: configurar, estado o quitar.
- **`/admin-torneo lista`** — Todos los torneos del servidor.
- **`/admin-torneo partida crear`** — Crea una partida con los jugadores esperados.
- **`/admin-torneo partida decidir`** — Decide un resultado como moderador (con motivo escrito).
- **`/admin-torneo partida generar`** — Crea las partidas con las inscripciones: liguilla o eliminación.
- **`/admin-torneo partida iniciar`** — Inicia la partida: solo si todos dieron su consentimiento.
- **`/admin-torneo partida terminar`** — Termina la partida: iYokai AC se detiene.
- **`/admin-torneo partida ver`** — Enlaces temporales (15 minutos) a los fragmentos subidos por un jugador.
- **`/admin-torneo partida veredictos`** — Los veredictos de una partida (primero los sospechosos).
- **`/admin-torneo ranking`** — Publica la clasificación en vivo en este canal (se actualiza con cada resultado).
- **`/admin-torneo variante añadir`** — Añade una variante del programa válida para el torneo.
- **`/admin-torneo variante lista`** — Las variantes del programa válidas para el torneo.
- **`/admin-torneo variante quitar`** — Quita una variante del programa del torneo.

## admin-voz

- **`/admin-voz configuración`** — Configura el canal generador y la categoría de los canales de voz temporales.
- **`/admin-voz crear`** — Crea la categoría y el canal generador y lo configura todo de golpe.
- **`/admin-voz generador`** — Otros canales generadores con reglas propias.
- **`/admin-voz limite`** — Define el número máximo de canales de voz temporales por categoría.
- **`/admin-voz opciones`** — Nombre de los canales nuevos, bloqueo, registro, copia, panel.
- **`/admin-voz panel`** — Publica el panel para la creación manual de un canal de voz.
- **`/admin-voz plataformas`** — Configura los roles informativos PC/Consola/Móvil de los canales de voz temporales.

## ia

- **`/ia ampliar`** — Amplía y limpia una imagen que subes.
- **`/ia aviso`** — Sigue hasta 3 palabras: te aviso cuando se hable mucho de ellas.
- **`/ia crear-personaje`** — Crea un personaje de IA con el que charlar.
- **`/ia escribir`** — Escribe un texto que pidas: un poema, una explicación, una respuesta.
- **`/ia espíritu`** — Tu espíritu Yokai: crece con tu actividad.
- **`/ia estilo`** — Un mensaje nuevo escrito como escribes tú (o quien lo permita).
- **`/ia explicar`** — Explica con palabras sencillas un mensaje (desde su enlace).
- **`/ia fragmentos`** — Los fragmentos de lore que has reunido.
- **`/ia hablar`** — Yokai dice una frase en voz alta en este canal o en privado.
- **`/ia imaginar`** — Genera una imagen a partir de una descripción.
- **`/ia lore`** — Ficha de lore sobre un nombre, un lugar o un yokai.
- **`/ia misterio`** — Responde a un misterio del servidor con el código.
- **`/ia paquete`** — Compra 5 imágenes de IA más con las monedas del servidor.
- **`/ia personaje`** — Habla con un personaje de IA del servidor.
- **`/ia preferencia`** — Tus ajustes de IA: respuestas para ti y estilo imitable por otros.
- **`/ia resumir`** — Resumen de los últimos mensajes de un canal.
- **`/ia traducir`** — Traduce un texto al idioma que elijas.

## founder

- **`/founder copia automatico`** — Copias automáticas de la estructura a intervalos.
- **`/founder copia permisos`** — Quién puede crear y quién puede cargar copias (solo el owner).
- **`/founder copia sincronización-canales`** — Copia mensajes entre dos canales tuyos, en una o en dos direcciones.
- **`/founder copia sincronización`** — Mantén iguales vetos y roles con otro servidor tuyo.
- **`/founder moderación inmunes`** — Roles que la moderación manual no toca (solo el propietario).

## diversión-general

- **`/diversión-general aleatorio`** — ¿Qué preferirías?, tema, consejo, objeto mágico, clase.
- **`/diversión-general bola8`** — Hazle una pregunta a la bola mágica 8.
- **`/diversión-general broma-pesada`** — Una broma inofensiva hacia un usuario.
- **`/diversión-general broma`** — Cuenta un chiste al azar.
- **`/diversión-general citas añadir`** — Guarda una cita del servidor.
- **`/diversión-general citas buscar`** — Busca una palabra entre las citas del servidor.
- **`/diversión-general citas caso`** — Muestra una cita al azar: del servidor o entre las famosas.
- **`/diversión-general citas eliminar`** — Borra una cita que guardaste tú.
- **`/diversión-general dados`** — Tira un dado.
- **`/diversión-general dato`** — Muestra una curiosidad al azar.
- **`/diversión-general elegir`** — Elijo al azar entre las opciones que escribas.
- **`/diversión-general medir`** — Mide de 0 a 100 % cuánto hay de una cosa a tu elección.
- **`/diversión-general moneda`** — Lanza una moneda: cara o cruz.
- **`/diversión-general número`** — Un número al azar en un intervalo.
- **`/diversión-general ship`** — Calcula la compatibilidad entre dos usuarios.
- **`/diversión-general teléfono colgar`** — Corta la llamada en curso.
- **`/diversión-general teléfono denunciar`** — Denuncia la llamada, bloquea al otro servidor y cuelga.
- **`/diversión-general teléfono llamar`** — Llama a otro servidor al azar (apagado por defecto).
- **`/diversión-general texto`** — Escribe un texto en un estilo especial.
- **`/diversión-general valorar`** — Valora algo de 0 a 10.

## juegos

- **`/juegos acrónimos`** — Inventa frases que sigan las letras dadas y vota la mejor.
- **`/juegos adivina-canción`** — Adivina la canción por un fragmento breve, en voz.
- **`/juegos baraja`** — Una baraja de 52 cartas para el servidor: roba, baraja, comprueba.
- **`/juegos buscaminas`** — Buscaminas: toca los spoilers y evita las minas.
- **`/juegos carta`** — Adivina la carta sacada: color, palo o valor.
- **`/juegos cartas iniciar`** — Juego de cartas: completa la frase con la carta más divertida.
- **`/juegos conteo avisame`** — Te aviso en el canal cuando el conteo llega a un número.
- **`/juegos conteo ranking`** — Quién ha contado más números correctos.
- **`/juegos dado-del-día`** — Una tirada al día de 1 a 100 y el ranking del servidor.
- **`/juegos desafios batalla`** — Batalla por turnos contra un miembro: ataque, defensa y habilidades, también con apuesta.
- **`/juegos desafios batallas`** — Las batallas ganadas y perdidas de un miembro y los mejores del servidor.
- **`/juegos desafios blackjack`** — Blackjack contra la banca: carta, plantarse, doblar, rendirse.
- **`/juegos desafios choque`** — Haz luchar a tu criatura contra la de un miembro, con una apuesta.
- **`/juegos desafios conecta4`** — Conecta 4 contra un miembro, también con apuesta.
- **`/juegos desafios criaturas`** — Tus criaturas de fantasía: fuerza y victorias.
- **`/juegos desafios duelo`** — Reta a un miembro a un duelo: el que gana se lleva la apuesta.
- **`/juegos desafios duelos`** — Ranking de duelos y tus últimos.
- **`/juegos desafios mayor-menor`** — ¿Más alto o más bajo? El premio crece con cada acierto.
- **`/juegos desafios torre`** — Sube la torre: cada piso rinde más, pero puede derrumbarse.
- **`/juegos desafios tres-en-raya`** — Tres en raya contra un miembro, también con apuesta.
- **`/juegos escalera`** — Escalera de la suerte: cuanto más subes, más rinde.
- **`/juegos estadísticas`** — Tus partidas, ganancias y pérdidas por juego.
- **`/juegos jugar`** — Juega tus monedas: moneda, dados o tragaperras.
- **`/juegos lienzo colorear`** — Colorea un píxel del lienzo (hay una pausa entre un píxel y otro).
- **`/juegos lienzo consultar`** — Mira el lienzo de píxeles del servidor, o una zona ampliada.
- **`/juegos lienzo estado`** — Tu pausa, tus píxeles y lo que cuesta saltarla.
- **`/juegos lienzo pixel`** — Quién coloreó un píxel y cuándo.
- **`/juegos mecanografía`** — Competición de mecanografía: copia el texto mostrado en la imagen.
- **`/juegos piedra-papel-tijera`** — Piedra, papel o tijera contra el bot.
- **`/juegos quiz iniciar`** — Inicia un quiz de preguntas en el canal.
- **`/juegos quiz ranking`** — Ranking del quiz: esta semana o histórico.
- **`/juegos record`** — Las 10 mayores ganancias del servidor.
- **`/juegos ruleta`** — Ruleta: color, par, docena, columna o número.
- **`/juegos smash`** — Smash or pass: un personaje adulto de AniList (solo canales con límite de edad).
- **`/juegos spinner`** — Haz girar el spinner: gana quien lo hace girar más tiempo.

## juegos-mascotas

- **`/juegos-mascotas abandonar`** — Deja una de tus mascotas en la cola de adopción del servidor.
- **`/juegos-mascotas actividad`** — Una actividad con una mascota sana: te da algunas monedas (cada 2 horas).
- **`/juegos-mascotas adopciones`** — Las mascotas que esperan una familia.
- **`/juegos-mascotas adoptar`** — Adopta una mascota de la cola (hace falta una plaza libre).
- **`/juegos-mascotas comprar`** — Compra una mascota para cuidar.
- **`/juegos-mascotas cuidador`** — Paga a un cuidador de mascotas: las necesidades del animal quedan cubiertas los días elegidos.
- **`/juegos-mascotas cuidar`** — Da de comer, limpia o juega con una mascota (una vez por hora por tipo).
- **`/juegos-mascotas encuentro`** — Haz que se encuentren dos mascotas: juegan juntas y puede nacer una cría.
- **`/juegos-mascotas listado`** — Tus mascotas: hambre, limpieza, juego y nivel.
- **`/juegos-mascotas lucha`** — Haz que tu mascota luche contra la de otro miembro (sin apuesta).
- **`/juegos-mascotas pesca acuario`** — Tu acuario: las especies encontradas y cuántas tienes.
- **`/juegos-mascotas pesca equipo`** — La tienda de equipo: se paga con las perlas que encuentras pescando.
- **`/juegos-mascotas pesca guía`** — Tu depósito de peces y las especies que ya has encontrado.
- **`/juegos-mascotas pesca habilitar`** — Las habilidades de pesca: se desbloquean con los puntos de los desafíos.
- **`/juegos-mascotas pesca histórico`** — Los últimos peces capturados y las últimas ventas (30 días).
- **`/juegos-mascotas pesca lanzar`** — Lanza el sedal en un lugar (cada 15 minutos).
- **`/juegos-mascotas pesca ranking`** — Los mejores pescadores de hoy.
- **`/juegos-mascotas pesca red`** — Recoge los peces que tu red ha atrapado mientras no estabas (un lanzamiento por hora).
- **`/juegos-mascotas pesca temporada`** — El pase del mes: un premio cada 100 puntos de pesca (vía gratuita).
- **`/juegos-mascotas pesca vender`** — Vende todos los peces del depósito.
- **`/juegos-mascotas plaza`** — Compra una plaza más para otra mascota (máximo 2 más).

## juegos-mundo

- **`/juegos-mundo autoventa`** — Vende un objeto por sí solo cuando el cambio del día llega al umbral.
- **`/juegos-mundo aventura`** — Una historia con decisiones: el final da monedas (una vez cada 6 horas).
- **`/juegos-mundo bolsa intercambiar`** — Compra o vende títulos de la bolsa ficticia al precio actual.
- **`/juegos-mundo bolsa orden`** — Una orden automática: compra o vende cuando el precio llega al umbral.
- **`/juegos-mundo bolsa ordenes`** — Tus órdenes automáticas (con un número la cancelas).
- **`/juegos-mundo bolsa precios`** — Los precios de la bolsa ficticia y tus títulos.
- **`/juegos-mundo casa`** — Tu casa: amuéblala con fichas (la moneda de todos los servidores).
- **`/juegos-mundo coche catálogo`** — Los coches de colección que puedes comprar.
- **`/juegos-mundo coche competicion`** — Carrera con uno de tus coches contra la banca o contra un miembro, también con apuesta.
- **`/juegos-mundo coche comprar`** — Compra un coche de colección para tu garaje.
- **`/juegos-mundo coche consultar`** — La ficha de un coche del garaje, con su foto.
- **`/juegos-mundo coche foto-quitar`** — Quita la foto de uno de tus coches.
- **`/juegos-mundo coche foto`** — Pon la foto de tu coche (solo se conserva la imagen recodificada).
- **`/juegos-mundo coche garaje`** — Los coches de tu garaje (o de otro miembro).
- **`/juegos-mundo coche mejorar`** — Mejora una pieza de tu coche con monedas.
- **`/juegos-mundo directo`** — Tu racha de hoy: más días seguidos, más monedas.
- **`/juegos-mundo granja`** — Planta en tu huerto y cosecha cuando esté maduro (3 plazas).
- **`/juegos-mundo personaje`** — Habla con un personaje: una pregunta al día, un regalo si respondes bien.
- **`/juegos-mundo vacaciones`** — Detiene la racha del premio diario mientras estás fuera.

## juegos-sala

- **`/juegos-sala ahorcado`** — Ahorcado en grupo: adivinad la palabra juntos y ganad un premio.
- **`/juegos-sala bingo`** — Bingo entre miembros: completa una línea del cartón para ganar el bote.
- **`/juegos-sala bomba`** — Corta el cable correcto: quien hace explotar la bomba sale, el último gana.
- **`/juegos-sala carrera`** — Carrera de mascotas: quien llega primero se lleva el bote.
- **`/juegos-sala cartas`** — Cartas por turnos: mismo color o mismo número, gana quien se queda sin cartas.
- **`/juegos-sala combate`** — Combate de hasta 6 con reglas propias: vidas, rondas y objetos.
- **`/juegos-sala lucha`** — Lucha de hasta 6 con tu mascota: el último en pie se lleva el bote.
- **`/juegos-sala quiz`** — Quiz cronometrado con premio en monedas: cinco preguntas, cuatro respuestas.
- **`/juegos-sala ruleta`** — Ruleta multijugador: misma apuesta para todos, una sola vuelta.
- **`/juegos-sala tambor`** — Un tambor con una bola roja: quien la encuentra sale, el último se lleva el bote.

## ayuda

- **`/ayuda`** — Escribe lo que quieres hacer: te muestro los comandos adecuados.

## imágenes

- **`/imágenes animal`** — Muestra imágenes aleatorias de animales (hasta 5).
- **`/imágenes buscar-imagen`** — Busca una imagen SFW en Pixabay.
- **`/imágenes desenfoque`** — Aplica un desenfoque a una imagen.
- **`/imágenes efecto`** — Efecto en el avatar: arcoíris, R.I.P., se busca, ping, sepia, neón...
- **`/imágenes foto`** — Una foto bonita: comida o buen humor.
- **`/imágenes fusión`** — Dos Pokémon: el nombre fusionado y sus imágenes oficiales una al lado de otra.
- **`/imágenes gif acción`** — Un GIF de acción hacia un usuario: abrazo, beso, bofetada...
- **`/imágenes gif buscar`** — Busca un GIF con palabras (apagado por defecto: hace falta una clave del bot).
- **`/imágenes gif preferencias`** — Tus preferencias de GIF: género, personajes favoritos, anime o no.
- **`/imágenes gif privacidad`** — Elige quién puede hacerte acciones con GIF.
- **`/imágenes gif reaccion`** — Un GIF de reacción: llorar, bailar, reír...
- **`/imágenes grises`** — Convierte una imagen a escala de grises.
- **`/imágenes invertir`** — Invierte los colores de una imagen.
- **`/imágenes meme`** — Genera un meme con texto arriba/abajo.
- **`/imágenes pixelar`** — Pixela una imagen.
- **`/imágenes publicación`** — Una imagen de una comunidad de Lemmy (apagado por defecto: lo enciende el admin).
- **`/imágenes xkcd`** — Una viñeta de xkcd: la última o la del número que elijas.

## nivel

- **`/nivel calcular`** — Cuántos mensajes o minutos de voz faltan para llegar a un nivel.
- **`/nivel clasificacion`** — Muestra el ranking del servidor.
- **`/nivel colección comprar`** — Compra una insignia o un fondo con tus monedas.
- **`/nivel colección equipar`** — Pon una insignia o un fondo en tu perfil (sin objeto lo quitas).
- **`/nivel colección tienda`** — Muestra insignias y fondos en venta y los que tienes.
- **`/nivel filas`** — Elige qué filas mostrar en tu resumen y en qué orden.
- **`/nivel movimientos`** — Los últimos movimientos de tus monedas (se guardan 30 días).
- **`/nivel niveles-recientes`** — Las últimas 25 subidas de nivel del servidor.
- **`/nivel perfil`** — Muestra el perfil de un miembro; con «presentazione» cambias el tuyo.
- **`/nivel premios`** — Muestra los roles de premio de los niveles y los multiplicadores de XP activos.
- **`/nivel progresos`** — Misiones, rachas, hitos y pases de 90 días, en un menú.
- **`/nivel rango`** — Muestra la tarjeta de rango: nivel, XP, posición y monedas.
- **`/nivel reputación dar`** — Da puntos de reputación a un miembro.
- **`/nivel reputación libro`** — Quién ha dado o quitado reputación (la tuya; el equipo puede ver la de otros).
- **`/nivel reputación mostrar`** — Reputación y posición de un miembro (sin nombre: la tuya).
- **`/nivel reputación quitar`** — Quita puntos de reputación a un miembro (solo quien tenga el rol elegido por el servidor).
- **`/nivel reputación ranking`** — Ranking de reputación del servidor.
- **`/nivel social amigo`** — Pide a un miembro que sea tu amigo (entre amigos los pagos no llevan impuesto).
- **`/nivel social amigos`** — Tus amigos, y quita a uno.
- **`/nivel social bloquear`** — Bloquea a un usuario: sin solicitudes, regalos, pagos ni desafíos suyos.
- **`/nivel social borrar-datos`** — Borra tus datos de juego en este servidor (monedas, mascotas, peces...).
- **`/nivel social casarse`** — Propón matrimonio (200 monedas cada uno a la caja); hay que mantenerlo.
- **`/nivel social desbloquear`** — Quita a un usuario de los bloqueados (sin nombre: la lista de bloqueados).
- **`/nivel social divorciar`** — Termina tu matrimonio.
- **`/nivel social mantener`** — Mantén vivo tu matrimonio (vale 14 días).

## mod-vetos

- **`/mod-vetos apelaciones aislamiento`** — Enciende o apaga las apelaciones también para los aislamientos.
- **`/mod-vetos apelaciones canal`** — Elige el canal del equipo para las apelaciones (vacío para apagarlas).
- **`/mod-vetos apelaciones lista`** — Muestra las últimas apelaciones del servidor.
- **`/mod-vetos buscar`** — Busca entre los vetos del servidor por nombre, ID o motivo.
- **`/mod-vetos desvetar`** — Quita el veto a un usuario.
- **`/mod-vetos expulsion`** — Expulsa a un miembro del servidor.
- **`/mod-vetos masivo desvetar`** — Quita el veto a varios usuarios a la vez (ID).
- **`/mod-vetos masivo expulsion`** — Expulsa a varios miembros a la vez (ID o menciones).
- **`/mod-vetos masivo ingresos`** — Veta o expulsa a quien entró en los últimos minutos (tras una confirmación).
- **`/mod-vetos masivo invitación`** — Veta o expulsa a quien entró con una invitación concreta (tras una confirmación).
- **`/mod-vetos masivo vetar`** — Veta a varios usuarios a la vez, también fuera del servidor (ID o menciones).
- **`/mod-vetos vetar`** — Veta permanentemente a un miembro.
- **`/mod-vetos veto-suave`** — Veta y desveta al instante a un miembro, para borrar sus mensajes recientes.
- **`/mod-vetos veto-temporal`** — Veta a un miembro por una duración definida.

## mod-canales

- **`/mod-canales bloquear-canal`** — Bloquea la posibilidad de escribir en un canal.
- **`/mod-canales bloqueo activar`** — Bloquea todos los canales, invitaciones y entradas del servidor.
- **`/mod-canales bloqueo canales`** — Bloquea solo algunos canales (elegidos de un menú) o el grupo guardado.
- **`/mod-canales bloqueo estado`** — Muestra si hay un bloqueo activo, desde cuándo y cuándo termina.
- **`/mod-canales bloqueo quitar`** — Reabre el servidor como estaba antes del bloqueo.
- **`/mod-canales desbloquear-canal`** — Desbloquea la posibilidad de escribir en un canal.
- **`/mod-canales exportar-chat`** — Manda en un archivo de texto los últimos mensajes de un canal (solo a ti).
- **`/mod-canales expresión`** — Añade un emoji o un sticker al servidor desde un archivo o desde un emoji.
- **`/mod-canales hilo`** — Crea, archiva o elimina un hilo.
- **`/mod-canales limpiar`** — Borra un número de mensajes, con filtros opcionales.
- **`/mod-canales modo-lento`** — Modo lento de un canal o categoría. Sin valores: muestra los canales con modo lento.
- **`/mod-canales reacciones`** — Quita las reacciones de los últimos mensajes de un canal, sin borrarlos.
- **`/mod-canales voz desvincular`** — Desconecta a un miembro de la voz.
- **`/mod-canales voz dónde`** — Muestra en qué canal de voz está un miembro, y pide un aviso cuando entre.
- **`/mod-canales voz ensordecer`** — Ensordece o reactiva el audio de un miembro en voz.
- **`/mod-canales voz mover-todos`** — Mueve a todos los miembros de un canal de voz a otro.
- **`/mod-canales voz mover`** — Mueve a un miembro a otro canal de voz.
- **`/mod-canales voz silenciar`** — Silencia o reactiva el micrófono de un miembro en voz.

## mod-casos

- **`/mod-casos avisos lista`** — Todos los avisos activos del servidor, por páginas.
- **`/mod-casos avisos quitar`** — Quita un aviso concreto (por número de caso).
- **`/mod-casos avisos ranking`** — Los miembros con más avisos activos.
- **`/mod-casos avisos reiniciar-todo`** — Quita los avisos activos de todo el servidor (hace falta «Gestionar servidor»).
- **`/mod-casos avisos reiniciar`** — Quita todos los avisos activos de un miembro (hace falta «Gestionar servidor»).
- **`/mod-casos carga`** — Carga del equipo y turnos propuestos. Solo administradores, nunca público.
- **`/mod-casos caso activas`** — Sanciones aún en curso: veto temporal, aislamiento, silencio, bloqueo por tiempo.
- **`/mod-casos caso chat`** — Manda el registro de los últimos mensajes del canal guardado con un caso.
- **`/mod-casos caso consultar`** — Muestra los detalles de un caso concreto.
- **`/mod-casos caso duración`** — Cambia la duración de un veto temporal, un aislamiento o un silencio aún en curso.
- **`/mod-casos caso eliminar`** — Elimina un caso (hace falta «Gestionar servidor»).
- **`/mod-casos caso exportar`** — Manda en un archivo de texto los casos y notas de un miembro.
- **`/mod-casos caso histórico`** — Muestra el historial de casos de un miembro.
- **`/mod-casos caso motivo`** — Cambia el motivo de un caso ya registrado.
- **`/mod-casos caso ocultar`** — Oculta un caso (no cuenta en rankings ni avisos) o lo reactiva.
- **`/mod-casos caso probar`** — Adjunta una prueba (imagen, PDF o TXT) a un caso; sin archivo muestra las ya adjuntas.
- **`/mod-casos caso ranking-equipo`** — Ranking de moderadores por número de acciones, o casos de uno solo.
- **`/mod-casos caso registrar`** — Registra un caso sin ejecutar la acción (sanción dada fuera del bot).
- **`/mod-casos ficha`** — La ficha de un usuario: fechas, casos, notas y riesgo (también fuera del servidor).
- **`/mod-casos invitación`** — Muestra qué hay tras una invitación: servidor, canal, quién la creó.
- **`/mod-casos miembros`** — Busca entre los miembros del servidor con filtros.
- **`/mod-casos motivos añadir`** — Añade un motivo guardado para el campo «motivo» (hace falta «Gestionar servidor»).
- **`/mod-casos motivos editar`** — Cambia texto, gravedad o sanción de un motivo guardado (hace falta «Gestionar servidor»).
- **`/mod-casos motivos lista`** — Muestra los motivos guardados del servidor.
- **`/mod-casos motivos quitar`** — Quita un motivo guardado (hace falta «Gestionar servidor»).
- **`/mod-casos nombres`** — Muestra los nombres y apodos que ha tenido un miembro.
- **`/mod-casos nota añadir`** — Añade una nota sobre un usuario.
- **`/mod-casos nota editar`** — Cambia el texto de una nota.
- **`/mod-casos nota eliminar-elemento`** — Quita una nota (el número está en la lista de notas).
- **`/mod-casos nota listar`** — Lista las notas sobre un usuario.
- **`/mod-casos nota vaciar`** — Borra todas las notas de un miembro (hace falta «Gestionar servidor»).
- **`/mod-casos riesgo`** — Puntuación de riesgo de un miembro, con los motivos. Solo una ayuda para decidir.

## mod-sanciones

- **`/mod-sanciones aislamiento`** — Aísla temporalmente a un miembro (máx. 28 días).
- **`/mod-sanciones aplicar`** — Da la sanción de un motivo guardado, que puedes cambiar antes de confirmar.
- **`/mod-sanciones apodo`** — Cambia o borra el apodo de un miembro.
- **`/mod-sanciones aviso-formal`** — Pone un aviso (warn) a un miembro.
- **`/mod-sanciones cuarentena`** — Quita los roles a un miembro y le da el rol de cuarentena (también por tiempo).
- **`/mod-sanciones liberar`** — Quita la cuarentena a un miembro y le devuelve los roles de antes.
- **`/mod-sanciones masivo aislamiento`** — Aísla temporalmente a varios miembros a la vez (máx. 28 días).
- **`/mod-sanciones masivo aviso-formal`** — Pone un aviso a varios miembros a la vez.
- **`/mod-sanciones opciones acciones`** — Da a un rol el permiso de una sola acción de moderación (o lo quita).
- **`/mod-sanciones opciones apariencia`** — Elige color e icono de un tipo de caso en el registro de moderación.
- **`/mod-sanciones opciones avisos`** — Escribe el aviso de las sanciones en un canal en vez de en el mensaje privado.
- **`/mod-sanciones opciones configurar-valor`** — Mensajes al veto, aislamiento, casos externos, avisos. Vacío: muestra las opciones.
- **`/mod-sanciones opciones md`** — Elige si el usuario recibe un MD por un tipo de acción.
- **`/mod-sanciones opciones memoria`** — Enciende el historial de nombres y devuelve apodo y silencio de voz a quien vuelve.
- **`/mod-sanciones opciones silenciado`** — Elige o crea el rol de silencio y vuelve a poner el bloqueo en todos los canales.
- **`/mod-sanciones quitar-aislamiento`** — Quita el aislamiento a un miembro.
- **`/mod-sanciones quitar-silencio`** — Quita el rol de silencio a un miembro.
- **`/mod-sanciones silencio`** — Silencia a un miembro con un rol dedicado (alternativa al aislamiento).
- **`/mod-sanciones veto-sombra canales`** — Elige o crea los dos canales dedicados del shadowban.
- **`/mod-sanciones veto-sombra dar`** — Quita a los miembros todos los canales salvo dos dedicados (también por tiempo).
- **`/mod-sanciones veto-sombra quitar`** — Quita el shadowban y devuelve los roles de antes.

## monedas

- **`/monedas caja`** — Muestra el saldo de la caja del servidor.
- **`/monedas cobrar`** — Cobra el sueldo de tus roles (y paga los impuestos).
- **`/monedas cuenta banco`** — Tu banco: mira, deposita o retira (los robos solo afectan al efectivo).
- **`/monedas cuenta depósito`** — Bloquea monedas del banco 7 días y recibe un 10 % más (ECO-005).
- **`/monedas cuenta dimitir`** — Deja el trabajo y empieza de nuevo como becario.
- **`/monedas cuenta ganancias`** — Cómo se ganan monedas en este servidor.
- **`/monedas cuenta loteria`** — Compra boletos de la lotería de hoy o mira los últimos sorteos.
- **`/monedas cuenta mejorar`** — Mejora el trabajo o el premio periódico: más niveles, más monedas.
- **`/monedas cuenta prestigio`** — Empieza de cero para un bonus permanente (+5 % en trabajo y premio por nivel).
- **`/monedas cuenta reembolso`** — Cobra una parte de tus pérdidas en los juegos, si el servidor las reembolsa.
- **`/monedas cuenta trabajo`** — Tu trabajo actual y cuánto falta para el ascenso.
- **`/monedas cuenta voto`** — Canjea el premio por votar al bot, o elige el canje automático.
- **`/monedas dejar`** — Deja monedas en este canal: se las lleva quien llegue antes.
- **`/monedas diario`** — Cobra la recompensa diaria.
- **`/monedas esperas`** — Cuándo podrás volver a usar daily y work.
- **`/monedas inventario`** — Los objetos que has comprado.
- **`/monedas mensual`** — Cobra el premio del mes.
- **`/monedas mercado aceptar`** — Acepta la oferta de un miembro en tu anuncio (sin miembro: ver las ofertas).
- **`/monedas mercado comprar`** — Compra un anuncio al precio indicado.
- **`/monedas mercado donar`** — Dona monedas o un objeto al fondo de premios del servidor.
- **`/monedas mercado fondo`** — Los objetos donados al fondo de premios del servidor.
- **`/monedas mercado lista`** — Los anuncios del mercado (también solo los de un miembro).
- **`/monedas mercado ofrecer`** — Haz una oferta más baja: las monedas quedan en custodia hasta que responda.
- **`/monedas mercado retirar`** — Retira un anuncio tuyo (o una oferta tuya): objeto y monedas vuelven a quien corresponde.
- **`/monedas mercado vender`** — Pon a la venta un objeto tuyo para los demás miembros.
- **`/monedas objeto`** — La ficha de un objeto de la tienda.
- **`/monedas pagar`** — Transfiere monedas a otro usuario.
- **`/monedas regalar`** — Regala un objeto de tu inventario a otro miembro.
- **`/monedas riesgo arca`** — Abre un cofre sorpresa por 100 monedas.
- **`/monedas riesgo aventura`** — Una salida con riesgo más prudente: paga menos, sale más a menudo.
- **`/monedas riesgo buscar`** — Busca monedas en un lugar a tu elección.
- **`/monedas riesgo excavar`** — Excava en busca de monedas (a veces un tesoro).
- **`/monedas riesgo ganar`** — Usa un comando de ganancia creado por el servidor (sin nombre: la lista).
- **`/monedas riesgo golpe`** — Un golpe arriesgado: paga mucho si sale bien, multa si sale mal.
- **`/monedas riesgo limosna`** — Pide limosna: una pequeña cantidad, a veces nada.
- **`/monedas riesgo meme`** — Publica un meme: el tipo que elijas cambia riesgo y premio.
- **`/monedas riesgo mimos`** — Mima al bot: te deja algunas monedas.
- **`/monedas riesgo objetivo`** — Un objetivo aparece tras unos segundos: pulsa a tiempo.
- **`/monedas riesgo rasca`** — Rasca y gana: un boleto de 20 monedas, elige una casilla.
- **`/monedas riesgo robo`** — Intenta robar efectivo a un miembro (solo si el servidor lo permite).
- **`/monedas saldo`** — Muestra tus monedas.
- **`/monedas semanal`** — Cobra el premio de la semana.
- **`/monedas tienda-items comprar`** — Compra un objeto de la tienda.
- **`/monedas tienda-items crear`** — Crea un objeto a partir de otros con una receta.
- **`/monedas tienda-items lista-datos`** — Muestra los objetos disponibles en la tienda.
- **`/monedas tienda-items recetas`** — Las recetas del servidor: qué se crea con qué.
- **`/monedas trabajar`** — Trabaja para ganar unas monedas.
- **`/monedas usar`** — Usa un objeto de tu inventario.
- **`/monedas vender`** — Revende un objeto por la mitad de su precio.

## monedas-clan

- **`/monedas-clan ascender`** — Cambia el rol de un miembro de tu gremio.
- **`/monedas-clan boost gremio`** — Compra un boost ×2 durante 24 h para TODOS los miembros, desde la tesorería.
- **`/monedas-clan boost individual`** — Compra un boost personal ×2 durante 24 h en tu tick de voz de gremio.
- **`/monedas-clan comprar-canal`** — Desbloquea un nuevo canal extra para tu gremio.
- **`/monedas-clan crear`** — Crea un nuevo gremio/clan.
- **`/monedas-clan dejar`** — Abandona el gremio del que formas parte.
- **`/monedas-clan disolver`** — Disuelve tu gremio.
- **`/monedas-clan expulsar`** — Expulsa a un miembro de tu gremio.
- **`/monedas-clan info`** — Muestra la información de un gremio.
- **`/monedas-clan invitar`** — Invita a un miembro a tu gremio.
- **`/monedas-clan miembros`** — Muestra los miembros de un gremio.
- **`/monedas-clan ranking`** — Ranking de gremios por XP (mensual o total).
- **`/monedas-clan tesorería donar`** — Dona monedas personales a la tesorería de tu gremio.
- **`/monedas-clan tesorería traspasar`** — Transfiere monedas de la tesorería a otro gremio TUYO (también en otro servidor).

## música

- **`/música anterior`** — Vuelve al tema anterior.
- **`/música bucle cola-reproduccion`** — Activa/desactiva la repetición de toda la cola.
- **`/música bucle pista`** — Activa/desactiva la repetición del tema actual.
- **`/música cola arriba`** — Lleva un tema de la cola arriba, justo después del actual.
- **`/música cola buscar`** — Busca un tema en la cola por título.
- **`/música cola limpiar-canal`** — Quita de la cola los temas de quien ya no está en el canal de voz.
- **`/música cola mios`** — Quita de la cola todos tus temas.
- **`/música cola mostrar`** — Muestra la cola de reproducción.
- **`/música cola mover`** — Mueve un tema de la cola a otra posición.
- **`/música cola quitar`** — Quita un tema de la cola.
- **`/música cola restaurar`** — Vuelve a poner en cola los temas guardados de tu canal de voz (tras un reinicio).
- **`/música cola saltar-a`** — Salta directamente al tema número N de la cola.
- **`/música cola saltar`** — Quita de la cola un rango de posiciones y/o los temas de un usuario.
- **`/música cola vaciar`** — Vacía la cola, sin tocar el tema en reproducción.
- **`/música cola vistas-previas`** — Pone en cola los temas de avance del owner del bot.
- **`/música cola ya`** — Inicia al instante un tema de la cola, saltando el actual.
- **`/música cola último`** — Quita el último tema que pusiste en cola.
- **`/música desconectar`** — Desconecta el bot de música del canal de voz.
- **`/música detener`** — Detiene la reproducción y vacía la cola.
- **`/música genero`** — Elige una lista por género desde el menú.
- **`/música historial`** — Muestra los últimos temas ya reproducidos.
- **`/música mezclar`** — Mezcla el orden de los temas de la cola.
- **`/música omitir`** — Salta el tema en reproducción.
- **`/música pausa`** — Pone en pausa la reproducción.
- **`/música radio`** — Busca una radio de todo el mundo y la pone en cola.
- **`/música reanudar`** — Reanuda la reproducción en pausa.
- **`/música reproducir`** — Reproduce una canción o lista.
- **`/música sin-parar apagado`** — Desactiva el bucle continuo.
- **`/música sin-parar encendido`** — Activa el bucle continuo sobre la cola actual.
- **`/música sonando`** — Muestra el tema en reproducción con una barra de progreso.
- **`/música sonido-otros`** — Elige un sonido de los soundboards de otros servidores y envíalo a la voz.
- **`/música sonido-parar`** — Detiene el sonido recién iniciado en tu canal de voz.
- **`/música sonido`** — Reproduce un efecto de sonido en tu canal de voz.
- **`/música tema buscar`** — Busca un tema y elige entre 10 resultados.
- **`/música tema ir-a`** — Va a un punto del tema: 1:30, +0:30 adelante, -0:15 atrás.
- **`/música tema karaoke`** — Muestra las líneas del tema mientras suena, a tiempo.
- **`/música tema reiniciar-partida`** — Reinicia desde el principio el tema en curso.
- **`/música tema texto`** — Muestra la letra del tema en curso.
- **`/música unirse`** — Hace entrar al bot de música en tu canal, sin reproducir.
- **`/música volumen bajar`** — Baja el volumen.
- **`/música volumen definir`** — Fija el volumen en un valor concreto (0-200).
- **`/música volumen subir`** — Sube el volumen.

## música-listas

- **`/música-listas actualizar`** — Vuelve a leer el enlace desde el que guardaste una lista.
- **`/música-listas añadir`** — Añade un tema (o un enlace) a una lista tuya.
- **`/música-listas cargar`** — Pone en cola una lista tuya guardada.
- **`/música-listas colaborar`** — Quién puede modificar una lista tuya.
- **`/música-listas compartir`** — Crea un código para compartir una lista tuya.
- **`/música-listas crear`** — Crea una lista vacía.
- **`/música-listas eliminar`** — Borra una lista tuya guardada.
- **`/música-listas exportar`** — Descarga una lista tuya como archivo.
- **`/música-listas guardar`** — Guarda la cola de tu canal como lista.
- **`/música-listas importar`** — Guarda una lista desde un archivo exportado.
- **`/música-listas lista`** — Tus listas guardadas, o los temas de una.
- **`/música-listas quitar`** — Quita un tema de una lista tuya.
- **`/música-listas recibir`** — Guarda una copia de una lista compartida con un código.
- **`/música-listas renombrar-elemento`** — Cambia el nombre de una lista tuya.
- **`/música-listas servidor-cargar`** — Pone en cola una lista del servidor.
- **`/música-listas servidor-eliminar`** — Borra una lista del servidor.
- **`/música-listas servidor-guardar`** — Guarda la cola como lista del servidor.
- **`/música-listas servidor-lista`** — Las listas del servidor.

## owner

- **`/owner escritorio licencia`** — Licencia Desktop de una persona.
- **`/owner ia jefe-red`** — Publica o cierra el boss de red.
- **`/owner ia mantenimiento`** — Pone la IA en mantenimiento en todas partes.
- **`/owner ia plantilla`** — Modelo, franja y tipos de un proveedor; tope.
- **`/owner imágenes-trampa`** — Biblioteca de imágenes trampa.
- **`/owner lista-negra servidor-añadir`** — Bloquea un servidor (el bot sale de él).
- **`/owner lista-negra servidor-listado`** — Servidores bloqueados.
- **`/owner lista-negra servidor-quitar`** — Quita un servidor.
- **`/owner lista-negra usuario-añadir`** — Bloquea a un usuario del bot.
- **`/owner lista-negra usuario-lista`** — Usuarios bloqueados.
- **`/owner lista-negra usuario-quitar`** — Quita a un usuario.
- **`/owner módulo cargar-datos`** — Carga una extensión.
- **`/owner módulo descargar`** — Descarga una extensión.
- **`/owner módulo recargar`** — Recarga una extensión.
- **`/owner nsfw corregir`** — Corrige la fecha de nacimiento declarada (prueba en el motivo, registrado).
- **`/owner nsfw desbloquear`** — Desbloquea a una persona en el bot NSFW (motivo obligatorio, registrado).
- **`/owner nsfw estado`** — Estado de la declaración de edad de una persona.
- **`/owner palabras-odio`** — Biblioteca de palabras.
- **`/owner premium alternar`** — Vuelve premium un módulo, o no.
- **`/owner premium conceder`** — Concede el premium a un servidor, o crea un código para canjear.
- **`/owner premium lista-blanca-añadir`** — Añade un servidor a la lista blanca premium.
- **`/owner premium lista-blanca-quitar`** — Quita un servidor de la lista blanca premium.
- **`/owner premium lista-blanca-ver`** — Lista los servidores de la lista blanca premium.
- **`/owner premium lista-datos`** — Muestra el estado premium de todos los módulos.
- **`/owner premium panel`** — Panel de módulos premium.
- **`/owner premium plan`** — Planes: límites, precios, descuentos, niveles dados.
- **`/owner premium revocar`** — Revoca la suscripción de un módulo.
- **`/owner premium situación-todo`** — Estado premium de todos los servidores del bot.
- **`/owner premium suscripciones`** — Suscripciones activas de un servidor.
- **`/owner privacidad aprobar`** — Ejecuta un borrado y avisa.
- **`/owner privacidad rechazar`** — Rechaza una solicitud y dice por qué.
- **`/owner privacidad solicitudes`** — Solicitudes de borrado de datos pendientes.
- **`/owner red`** — Bloquea servidores que denuncian mal.
- **`/owner sistema anunciar`** — Manda un anuncio a todos los servidores.
- **`/owner sistema ban-red`** — Baneo global en la red iYokai (con confirmación).
- **`/owner sistema clave-rescate`** — Clave de rescate para recuperar el control.
- **`/owner sistema codigo-caso`** — De quién es un código de caso (borrado de datos).
- **`/owner sistema estado-memoria`** — Consumo de RAM del proceso.
- **`/owner sistema eval`** — Ejecuta código Python.
- **`/owner sistema histórico-vpn`** — Historial de servidores e IP (VPN).
- **`/owner sistema respuestas-globales`** — Respuestas automáticas globales (máximo 20).
- **`/owner sistema salir-servidor`** — El bot abandona un servidor.
- **`/owner sistema senales-cuenta`** — IP y huella del dispositivo de una persona.
- **`/owner sistema shell`** — Ejecuta un comando shell.
- **`/owner sistema solicitudes-canal`** — Define el canal de peticiones.
- **`/owner sistema stats`** — Estadísticas globales del bot.

## owner-radio

- **`/owner-radio añadir-local`** — Añade un archivo inédito a la lista de la radio.
- **`/owner-radio añadir-tema`** — Añade un tema a la lista de la radio.
- **`/owner-radio bloquear-palabra`** — Palabras prohibidas en los títulos en todo el bot.
- **`/owner-radio carpeta`** — Carpeta del owner: lista, relectura, avances.
- **`/owner-radio comenzar`** — Entra en la radio compartida, en el punto en que está ahora.
- **`/owner-radio detener`** — Sale de la radio en este servidor.
- **`/owner-radio estado`** — Cuántos reproductores de música suenan ahora.
- **`/owner-radio fuente`** — Enciende o apaga una fuente de música con el bot encendido.
- **`/owner-radio fuentes`** — Muestra el estado de las fuentes de música (encendida, claves sí/no, pausa).
- **`/owner-radio genero`** — Listas del menú /música genero.
- **`/owner-radio listar-temas`** — Muestra la lista de la radio.
- **`/owner-radio nodos`** — Muestra los nodos Lavalink de cada bot de música (sin contraseña).
- **`/owner-radio país`** — País de las búsquedas de música (por defecto ninguno).
- **`/owner-radio quitar-tema`** — Quita un tema de la lista de la radio.
- **`/owner-radio reconectar`** — Reconecta los nodos Lavalink caídos.
- **`/owner-radio registro`** — Cola del registro del Lavalink local (sin claves).

## ticket

- **`/ticket abrir`** — Abre un ticket (el equipo también para un usuario o desde un mensaje).
- **`/ticket asistente`** — Respuesta del asistente de IA (para el equipo: borrador y reparto).
- **`/ticket añadir`** — Añade un usuario o un rol a este ticket.
- **`/ticket cerrar`** — Cierra este ticket.
- **`/ticket forzar-cierre`** — Cierra este ticket de inmediato, sin espera.
- **`/ticket lista`** — Escribe en el ticket una respuesta guardada (artículo aprobado).
- **`/ticket localizable`** — Entra o sal del equipo avisado en cada ticket nuevo.
- **`/ticket mantener-abierto`** — Excluye este ticket del cierre automático (o vuelve a incluirlo).
- **`/ticket md-cerrar`** — Cierra esta conversación de ModMail.
- **`/ticket notas`** — Hilo privado del equipo para hablar del ticket.
- **`/ticket pasar`** — Pasa la atención a un compañero.
- **`/ticket pedir-cierre`** — Pregunta al usuario si el ticket se puede cerrar.
- **`/ticket prioridad`** — Establece la prioridad de este ticket.
- **`/ticket quitar-pausa`** — Quita la pausa entre dos tickets a un usuario.
- **`/ticket quitar`** — Quita un usuario o un rol de este ticket.
- **`/ticket reabrir`** — Reabre este ticket cerrado (si el panel conserva el canal).
- **`/ticket reclamar`** — Atiende este ticket.
- **`/ticket renombrar`** — Renombra este ticket.
- **`/ticket responder`** — Responde al usuario de esta conversación de ModMail.
- **`/ticket soltar`** — Deja de atender este ticket.
- **`/ticket transcripción`** — Recibe la transcripción sin cerrar el ticket.

## torneo

- **`/torneo borrar`** — Borras tus veredictos e informes de iYokai AC.
- **`/torneo confirmar`** — Confirmas el resultado declarado por tu rival.
- **`/torneo consentimiento`** — Lee qué recoge iYokai AC y decide si aceptas.
- **`/torneo datos`** — Mira qué tiene iYokai AC de ti: consentimientos, veredictos, informes.
- **`/torneo impugnar`** — Impugnas un resultado: deciden los moderadores.
- **`/torneo inscribirse`** — Te inscribes en un torneo abierto.
- **`/torneo lista`** — Los torneos abiertos de este servidor.
- **`/torneo ranking`** — La clasificación de un torneo.
- **`/torneo resultado`** — Declaras el resultado de tu partida con una captura.
- **`/torneo retirarse`** — Te retiras de un torneo.
- **`/torneo revocar`** — Revocas tu consentimiento a iYokai AC en un torneo.

## utilidades

- **`/utilidades estadísticas-servidor`** — Estadísticas del servidor: crecimiento, actividad de canales y miembros.
- **`/utilidades ficha antigüedad`** — Cuentas más antiguas o nuevas, primeros o últimos en entrar.
- **`/utilidades ficha canal`** — Ficha de un canal.
- **`/utilidades ficha emoji`** — Ficha de un emoji: ID, fecha, animado, imagen.
- **`/utilidades ficha invitación`** — Ficha de una invitación: servidor, canal, miembros, caducidad.
- **`/utilidades ficha miembros`** — Los miembros que tienen un rol, o todos en un archivo.
- **`/utilidades ficha permisos`** — Permisos de un miembro o del bot en un canal.
- **`/utilidades ficha rol`** — Ficha de un rol: miembros, color, fecha, permisos.
- **`/utilidades ficha roles`** — Todos los roles con ID, miembros y color.
- **`/utilidades ficha servidor`** — Ficha del servidor: propietario, fecha, números, boosts.
- **`/utilidades ficha usuario`** — Ficha de un miembro: ID, fechas y roles.
- **`/utilidades formulario`** — Rellena un formulario o una candidatura de este servidor.
- **`/utilidades herramientas avatar`** — El avatar de un miembro en grande, del servidor o global.
- **`/utilidades herramientas caracteres`** — Nombre, código y categoría Unicode de los caracteres de un texto.
- **`/utilidades herramientas cronometro`** — Un cronómetro con los botones Vuelta y Parar.
- **`/utilidades identidad color`** — Elige el color de tu nombre de la paleta del servidor.
- **`/utilidades identidad mi-rol`** — Cambia nombre y color de tu rol personal (si el equipo te lo ha concedido).
- **`/utilidades idioma`** — Muestra o cambia tu idioma personal (italiano o inglés).
- **`/utilidades info`** — Información sobre el bot: versión, invitación y soporte.
- **`/utilidades mis-sanciones`** — Las sanciones que has recibido en este servidor (solo tú las ves).
- **`/utilidades novedades`** — Las últimas novedades del bot.
- **`/utilidades pedir-comando`** — Propón un nuevo comando para el bot.
- **`/utilidades ping`** — Comprueba si iYokai Main está en línea y su latencia.
- **`/utilidades privacidad borrar`** — Pide el borrado de tus datos personales.
- **`/utilidades privacidad estadísticas`** — Muestra tu nombre en los rankings de estadísticas, o permanece anónimo.
- **`/utilidades privacidad exportar`** — Recibe una copia de los datos que el bot guarda sobre ti.
- **`/utilidades recordar cancelar`** — Cancela un recordatorio, o todos los tuyos.
- **`/utilidades recordar definir`** — Configura un recordatorio.
- **`/utilidades recordar lista-datos`** — Muestra tus recordatorios pendientes.
- **`/utilidades reportar`** — Denuncia a un usuario al equipo del servidor.
- **`/utilidades rol`** — Toma o deja los roles a elegir del servidor.
- **`/utilidades snipe editar`** — Muestra el último mensaje editado en este canal.
- **`/utilidades snipe mensaje`** — Muestra el último mensaje borrado en este canal.
- **`/utilidades snipe reaccion`** — Muestra la última reacción quitada en este canal.
- **`/utilidades sugerir`** — Propón una idea para este servidor.
- **`/utilidades verificar`** — Verifícate en este servidor (como el botón del panel).

## utilidades-servidor

- **`/utilidades-servidor cumpleaños-propio configurar-valor`** — Registra tu cumpleaños (solo día y mes).
- **`/utilidades-servidor cumpleaños-propio eliminar-elemento`** — Borra tu cumpleaños.
- **`/utilidades-servidor cumpleaños-propio mostrar`** — Muestra tu cumpleaños o el de un miembro.
- **`/utilidades-servidor cumpleaños-propio próximos`** — Los próximos cumpleaños del servidor.
- **`/utilidades-servidor encuestas botones`** — Crea una encuesta con botones (hasta 20 opciones).
- **`/utilidades-servidor encuestas crear`** — Crea una encuesta (hasta 10 opciones).
- **`/utilidades-servidor encuestas editar`** — Cambia pregunta, opciones o duración de una encuesta con botones abierta.
- **`/utilidades-servidor encuestas gestionar`** — Lista, resumen o cierre de las encuestas con botones.
- **`/utilidades-servidor estrellas caso`** — Un mensaje al azar del tablón.
- **`/utilidades-servidor estrellas ranking`** — Quién ha recibido más estrellas en el tablón.
- **`/utilidades-servidor eventos cancelar`** — Cancela un evento: los inscritos ya no pueden cambiar.
- **`/utilidades-servidor eventos crear`** — Crea un evento con inscripciones, plazas y recordatorio.
- **`/utilidades-servidor eventos editar`** — Cambia título, fecha, plazas o descripción de un evento.
- **`/utilidades-servidor eventos lista`** — Los próximos eventos, o los inscritos de un evento.
- **`/utilidades-servidor invitaciones códigos`** — Tus códigos de invitación, en páginas de 10.
- **`/utilidades-servidor invitaciones enlace`** — Tu enlace de invitación personal, que pasa por la web del bot.
- **`/utilidades-servidor invitaciones histórico`** — Quién invitó a un miembro y las últimas personas que ha traído.
- **`/utilidades-servidor invitaciones ranking`** — Los 10 miembros que más personas han invitado.
- **`/utilidades-servidor invitaciones usuario`** — A cuántas personas ha invitado un miembro.
- **`/utilidades-servidor tag crear`** — Crea un tag tuyo (hace falta el rol elegido por el servidor).
- **`/utilidades-servidor tag editar`** — Cambia el texto de un tag que creaste tú.
- **`/utilidades-servidor tag eliminar`** — Elimina un tag que creaste tú.
- **`/utilidades-servidor tag probar`** — Prueba un script de tag: no guarda nada y no escribe datos reales.
- **`/utilidades-servidor tag tomar`** — Toma un tag cuyo autor se ha ido del servidor.
- **`/utilidades-servidor tag usar`** — Usa un comando personalizado de este servidor.

## utilidades-web

- **`/utilidades-web acortar`** — Acorta un enlace (si el servidor ha activado el comando).
- **`/utilidades-web buscar`** — Busca lo que quieras: una respuesta rápida, la web o vídeos.
- **`/utilidades-web diccionario`** — El significado de una palabra, de Wikcionario.
- **`/utilidades-web emergencia`** — Los números de emergencia de un país.
- **`/utilidades-web ficha`** — La ficha de un Pokémon, anime, carta o jugador.
- **`/utilidades-web juego`** — Un juego de Steam: precio, fecha y géneros.
- **`/utilidades-web película`** — Información sobre una película o serie de TV.
- **`/utilidades-web precio`** — El precio de una criptomoneda.
- **`/utilidades-web tiempo`** — El tiempo de una ciudad: ahora y los próximos días.
- **`/utilidades-web turnos`** — Las rotaciones de Splatoon 3 y el reinicio semanal de World of Warcraft.
- **`/utilidades-web wiki`** — El resumen de un artículo de Wikipedia.

## canales-voz

- **`/canales-voz bitrate`** — Define la calidad de audio del canal (kbps).
- **`/canales-voz bloquear-canal`** — Bloquea el canal (sin nuevas entradas).
- **`/canales-voz denegar`** — Prohíbe a un usuario o a un rol entrar en el canal.
- **`/canales-voz desbloquear-canal`** — Desbloquea el canal.
- **`/canales-voz estado`** — Escribe lo que estáis haciendo en el canal (vacío: lo quita).
- **`/canales-voz expulsion`** — Expulsa a un usuario de tu canal.
- **`/canales-voz invitar`** — Manda a un usuario una invitación a tu canal.
- **`/canales-voz ir`** — Muévete a un canal de voz al que puedas entrar.
- **`/canales-voz limite-valor`** — Define el límite de usuarios del canal.
- **`/canales-voz ocultar`** — Oculta o muestra el canal a quien no está dentro.
- **`/canales-voz permitir`** — Permite a un usuario o a un rol entrar aunque el canal esté bloqueado.
- **`/canales-voz reclamar`** — Toma el canal si el propietario ya no está.
- **`/canales-voz renombrar`** — Renombra tu canal de voz.
- **`/canales-voz transferir`** — Transfiere la propiedad del canal.

## Comandos directos (misma función que el comando largo)

- **`/ban`** — Veta permanentemente a un miembro.
- **`/kick`** — Expulsa a un miembro del servidor.
- **`/mute`** — Silencia a un miembro con un rol dedicado (alternativa al aislamiento).
- **`/pause`** — Pone en pausa la reproducción.
- **`/play`** — Reproduce una canción o lista.
- **`/queue`** — Muestra la cola de reproducción.
- **`/resume`** — Reanuda la reproducción en pausa.
- **`/shadowban`** — Quita a los miembros todos los canales salvo dos dedicados (también por tiempo).
- **`/skip`** — Salta el tema en reproducción.
- **`/stop`** — Detiene la reproducción y vacía la cola.

## Menú «Apps» (clic derecho)

- **Abrir ticket**
- **Denunciar mensaje**
- **Estadísticas del canal**
- **Estadísticas del miembro**
- **Ficha de moderación**
- **Guardar cita**
- **Horas en mi zona horaria**
- **Pedir copia segura**
- **Repetir sorteo**

## iYokai App (app aparte, instalada en el usuario)

- **Cita como imagen**
- **Comprobar enlaces**
- **Denunciar a la red iYokai**
- **Estado de la red iYokai**
- **Explicar o resumir**
- **Guardar como respuesta guardada**
- **Guardar en marcadores**
- **Meme de esta imagen**
- **Perfil**
- **Recuérdamelo**
- **Texto limpio**
- **Traducir**
- **Transcribir nota de voz**
- **`/ajustes histórico`** — Guardar tus últimos comandos (apagar borra el historial).
- **`/ajustes idioma`** — Italiano o inglés para las respuestas que solo ves tú.
- **`/ajustes md`** — ¿La app puede escribirte por MD (recordatorios, avísame)?
- **`/ajustes mostrar`** — Tus ajustes de ahora.
- **`/ajustes perfil`** — Los demás ven tu perfil global (nivel, clan, medallas).
- **`/ajustes respuestas`** — Las respuestas de los comandos las ves solo tú, o las ven todos.
- **`/asistente`** — Tu asistente personal: pregunta cómo hacer algo.
- **`/canal buscar`** — Busca un texto en los últimos mensajes del canal.
- **`/canal recordatorio`** — El bot escribe un recordatorio en este canal tras el tiempo que elijas.
- **`/canal resumir`** — Resume los últimos mensajes del canal.
- **`/canal traducir`** — Traduce los últimos mensajes del canal a tu idioma.
- **`/diversión aleatorio`** — ¿Qué preferirías?, tema, consejo, objeto mágico.
- **`/diversión bola-ocho`** — Hazle una pregunta a la bola mágica 8.
- **`/diversión chiste`** — Cuenta un chiste al azar.
- **`/diversión cita`** — Muestra una cita al azar.
- **`/diversión curiosidades`** — Muestra una curiosidad al azar.
- **`/diversión dado`** — Tira un dado, o una fórmula como 3d6+2.
- **`/diversión efecto`** — Efecto en el avatar: arcoíris, R.I.P., se busca, triggered.
- **`/diversión elegir`** — Elijo al azar entre las opciones que escribas.
- **`/diversión imagen`** — Busca una imagen apta para todos en Pixabay.
- **`/diversión mascota`** — Muestra la imagen de un animal al azar.
- **`/diversión meme`** — Un meme con texto arriba y abajo, sobre una imagen o un avatar.
- **`/diversión moneda`** — Lanza una moneda: cara o cruz.
- **`/diversión número`** — Un número al azar en un intervalo.
- **`/diversión ship`** — Calcula la compatibilidad entre dos usuarios.
- **`/diversión texto`** — Escribe un texto en un estilo especial.
- **`/diversión tijeras`** — Piedra, papel o tijera contra el bot.
- **`/diversión valorar-algo`** — Valora algo de 0 a 10.
- **`/encontrar`** — Busca una función de iYokai App: comandos y menús del mensaje.
- **`/escritorio avisos`** — Enciende o apaga los avisos de menciones y respuestas en el programa.
- **`/escritorio desvincular`** — Revoca el código: el programa ya no entra.
- **`/escritorio dispositivos`** — Los dispositivos conectados a iYokai Desktop: míralos y desconéctalos.
- **`/escritorio equipo`** — Da o quita a un dispositivo el permiso de actuar en los servidores donde eres staff.
- **`/escritorio estado`** — Cómo está vinculado iYokai Desktop y qué avisos tienes.
- **`/escritorio palabras`** — Las palabras clave que te avisan (separadas por comas; vacío las quita).
- **`/escritorio vincular`** — Conecta iYokai Desktop: escribe el código corto que muestra el programa.
- **`/herramientas calcular`** — Calcula una expresión, p. ej. (2+3)*4 o sqrt(16).
- **`/herramientas color`** — Muestra un color en HEX, RGB y HSL.
- **`/herramientas convertir`** — Convierte longitudes, pesos, volúmenes, velocidades, datos y temperaturas.
- **`/herramientas qr`** — Crea un código QR desde un texto o un enlace.
- **`/herramientas zona-horaria`** — Qué hora es en otra zona horaria.
- **`/histórico lista`** — Tus últimos comandos.
- **`/histórico reiniciar`** — Borra tu historial de comandos.
- **`/lista-reproduccion añadir`** — Añade un tema a una lista tuya.
- **`/lista-reproduccion crear`** — Crea una lista vacía.
- **`/lista-reproduccion eliminar`** — Elimina una lista tuya.
- **`/lista-reproduccion lista`** — Tus listas.
- **`/lista-reproduccion mostrar`** — Muestra los temas de una lista tuya.
- **`/lista-reproduccion quitar`** — Quita un tema de una lista tuya.
- **`/marcadores eliminar-elemento`** — Quita un marcador.
- **`/marcadores lista`** — Muestra tus marcadores, los más recientes primero.
- **`/notas añadir`** — Añade una nota, o un elemento a una lista.
- **`/notas eliminar-elemento`** — Quita una nota o un elemento de una lista.
- **`/notas lista`** — Muestra tus notas, o una lista.
- **`/perfil`** — La ficha de un usuario; tu perfil global y la tarjeta de rango.
- **`/radio hora`** — Qué suena ahora en la radio iYokai, con el enlace para buscar la letra.
- **`/recordatorio cancelar`** — Cancela un recordatorio tuyo.
- **`/recordatorio crear`** — Te escribo por MD pasado el tiempo que elijas.
- **`/recordatorio lista`** — Muestra tus recordatorios pendientes.
- **`/respuesta eliminar-elemento`** — Quita una respuesta guardada.
- **`/respuesta guardar`** — Guarda una respuesta (texto, o embed con título, color e imagen).
- **`/respuesta lista`** — Tus respuestas guardadas.
- **`/respuesta usar`** — Escribe una respuesta guardada tuya como respuesta de la app.
- **`/soporte abrir`** — Abre una solicitud de asistencia con el equipo de iYokai.
- **`/soporte lista`** — Tus últimas solicitudes de asistencia.
- **`/soporte responder`** — Escribe al equipo en tu solicitud abierta.

## iYokai NSFW (app aparte, solo canales para mayores de edad)

- **`/nsfw buscar`** — Publica aquí un contenido con un tag permitido por el servidor.
- **`/nsfw-admin activar`** — Enciende o apaga la instancia NSFW en este servidor.
- **`/nsfw-admin autopublicar-parar`** — Detiene la publicación automática (vacío: todas).
- **`/nsfw-admin autopublicar`** — Publica solo en un canal con límite de edad.
- **`/nsfw-admin estado`** — Muestra los ajustes NSFW del servidor.
- **`/nsfw-admin menor-denunciar`** — Denuncia una cuenta como menor de edad: se bloquea de inmediato en el bot NSFW.
- **`/nsfw-admin tag-añadir`** — Añade un tag a la lista permitida del servidor.
- **`/nsfw-admin tag-quitar`** — Quita un tag de la lista permitida del servidor.

