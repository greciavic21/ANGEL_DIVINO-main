
(function () {

const _user  = window.AD_CHATBOT_USER || {};
const ID_ROL = _user.id_rol  || 0;
const NOMBRE = _user.nombres || '';
  /**
   * Devuelve el nodo de inicio según el rol de sesión:
   *   id_rol 1  → gerente_rrhh  → admin
   *   id_rol 2  → trabajador    → trabajador
   *   id_rol 3  → postulante    → postulante
   *   sin sesión                → start (pregunta el rol)
   */
function nodoInicio() {
  if (ID_ROL === 1) return 'admin';
  if (ID_ROL === 2) return 'trabajador';
  if (ID_ROL === 3) return 'postulante';
  return 'start';
}

  /** Saludo personalizado por nombre (si está disponible) */
  function saludoNombre() {
    return NOMBRE ? `, <strong>${NOMBRE}</strong>` : '';
  }



  // ── Insertar HTML del widget ────────────────────────────────────────────
  const widgetHTML = `
    <button id="adTrigger" aria-label="Abrir asistente Angel Divino">
      <div class="trigger-pill">
        <span class="trigger-pill-name">Asistente AD</span>
        <span class="trigger-pill-sub">Aquí para ayudarte</span>
      </div>
      <div class="trigger-circle">
        <svg id="adIconChat" viewBox="0 0 24 24"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
        <svg id="adIconX" viewBox="0 0 24 24" style="display:none"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        <span class="trigger-dot"></span>
      </div>
    </button>

    <div id="adPanel" role="dialog" aria-label="Chatbot de orientación Angel Divino">
      <div class="ad-chat-header">
        <div class="ad-chat-av">AD</div>
        <div class="ad-chat-hdr-info">
          <div class="ad-chat-hdr-name">Asistente Angel Divino</div>
          <div class="ad-chat-hdr-sub">Recursos Humanos · Guía de navegación</div>
        </div>
        <div class="ad-hdr-dot"></div>
        <button class="ad-close-btn" id="adClear" aria-label="Nueva conversación" title="Nueva conversación" style="margin-right:4px;opacity:0.7;">
          <svg viewBox="0 0 24 24" width="14" height="14"><polyline points="1 4 1 10 7 10"/><path d="M3.51 15a9 9 0 1 0 .49-4"/></svg>
        </button>
        <button class="ad-close-btn" id="adClose" aria-label="Cerrar chat">
          <svg viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="ad-messages" id="adMessages"></div>
      <div class="ad-qr" id="adQR"></div>
      <div class="ad-input-bar">
        <input type="text" class="ad-input" id="adInput" placeholder="Escribe tu pregunta..." autocomplete="off"/>
        <button class="ad-send-btn" id="adSend" aria-label="Enviar">
          <svg viewBox="0 0 24 24"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
        </button>
      </div>
    </div>
  `;

  const container = document.createElement('div');
  container.innerHTML = widgetHTML;
  document.body.appendChild(container);
  
    // ── Personalizar subtítulo del header según rol ─────────────────────────
  (function personalizarHeader() {
    const sub = document.getElementById('adHdrSub');
    if (!sub) return;
    if (ID_ROL === 1) sub.textContent = 'Administrador · Panel de gestión';
    else if (ID_ROL === 2) sub.textContent = 'Trabajador · Tus herramientas';
    else if (ID_ROL === 3) sub.textContent = 'Postulante · Ofertas y seguimiento';
  })();

  // ── Base de conocimiento ────────────────────────────────────────────────
  const KB = {
    nodes: {

      // ── NODO INICIO (solo cuando no hay sesión activa) ──────────────────
      start: {
        msg: "¡Hola! Soy tu asistente de <strong>Angel Divino RRHH</strong> 👋<br>Estoy aquí para guiarte en la plataforma. ¿Cuál es tu rol?",
        replies: [
          { label: "📋 Soy Postulante",      next: "postulante" },
          { label: "👷 Soy Trabajador",       next: "trabajador" },
          { label: "🛡️ Soy Administrador",   next: "admin" },
          { label: "❓ No sé cómo ingresar", next: "login_help" },
        ]
      },
      login_help: {
        msg: "Para ingresar necesitas:<br><br>1. Ve a la página principal → formulario de <strong>inicio de sesión</strong>.<br>2. Ingresa tu <strong>correo</strong> y <strong>contraseña</strong>.<br>3. Haz clic en <em>Ingresar al sistema</em>.<br><br>El sistema te redirige automáticamente según tu rol.",
        replies: [
          { label: "❌ No tengo cuenta",       next: "no_cuenta" },
          { label: "🔑 Olvidé mi contraseña", next: "olvido_pass" },
        ]
      },
      no_cuenta: {
        msg: "Las cuentas son creadas por el área de <strong>Recursos Humanos</strong>. Comunícate con tu administrador para solicitar tus accesos.",
        replies: []
      },
      olvido_pass: {
        msg: "La recuperación de contraseñas se gestiona a través del área de RRHH. Contacta a tu administrador para restablecer tu acceso.",
        replies: []
      },

      // ── POSTULANTE
      postulante: {
        msg: "Como <strong>Postulante</strong> tienes acceso a estas secciones. ¿En qué te ayudo?",
        replies: [
          { label: "💼 Ver ofertas laborales",      next: "ofertas" },
          { label: "📡 Seguimiento de postulación", next: "seguimiento" },
          { label: "📄 Cómo postular",              next: "como_postular" },
          { label: "⬅️ Cambiar rol",               next: "start" },
        ]
      },
      ofertas: {
        msg: "<strong>Ofertas Laborales</strong> está en el menú lateral → grupo <em>Postulantes</em>.<br><br>Puedes:<br>• Ver todas las ofertas con requisitos<br>• Filtrar por cargo o área<br>• Postular adjuntando tu CV",
        replies: [
          { label: "📋 Cómo postular",   next: "como_postular" },
          { label: "📡 Ver seguimiento", next: "seguimiento" },
          { label: "⬅️ Menú postulante", next: "postulante" },
        ]
      },
      como_postular: {
        msg: "<strong>Paso 1</strong> — Ve a <em>Ofertas Laborales</em>.<br><strong>Paso 2</strong> — Selecciona la oferta de tu interés.<br><strong>Paso 3</strong> — Lee los requisitos.<br><strong>Paso 4</strong> — Clic en <em>Postular</em> y adjunta tu CV (PDF).<br><strong>Paso 5</strong> — Confirma el envío.",
        replies: [
          { label: "📡 Ver mi seguimiento", next: "seguimiento" },
          { label: "⬅️ Menú postulante",   next: "postulante" },
        ]
      },
      seguimiento: {
        msg: "En <strong>Seguimiento</strong> → menú lateral → <em>Seguimiento</em>, ves el estado de tus postulaciones:<br><br>• 🔄 <em>En proceso</em> — Tu postulación fue recibida y está siendo revisada<br>• ✅ <em>Aprobado</em> — ¡Felicitaciones, te contactarán pronto!<br>• ❌ <em>No seleccionado</em> — No fuiste elegido en este proceso",
        replies: [
          { label: "💼 Ver otras ofertas", next: "ofertas" },
          { label: "⬅️ Menú postulante",  next: "postulante" },
        ]
      },

      // ── TRABAJADOR
      trabajador: {
        get msg() {
            return "¡Hola" + saludoNombre() + "! 👋 Como <strong>Trabajador</strong>..."
        },
        replies: [
          { label: "📅 Registrar asistencia",      next: "asistencia" },
          { label: "📝 Solicitar permiso/vacacines", next: "solicitudes" },
          { label: "💰 Ver mis pagos",              next: "pagos" },
          { label: "⚠️ Reportar incidencia",       next: "incidencias" },
        ]
      },
      asistencia: {
        msg: "<strong>Mis Asistencias</strong> → menú lateral → grupo <em>Trabajadores</em>.<br><br>• Ver historial mensual de asistencias<br>• Consultar resúmenes de puntualidad<br>• Revisar días trabajados por mes<br><br><strong>Tip:</strong> El administrador registra tu entrada y salida.",
        replies: [
          { label: "📝 Solicitudes",     next: "solicitudes" },
          { label: "⬅️ Menú trabajador", next: "trabajador" },
        ]
      },
      solicitudes: {
        msg: "En <strong>Solicitudes</strong> → menú lateral → grupo <em>Trabajadores</em>.<br><br><strong>Paso 1</strong> — Clic en <em>Nueva solicitud</em>.<br><strong>Paso 2</strong> — Elige el tipo: permiso o vacación.<br><strong>Paso 3</strong> — Completa las fechas y descripción.<br><strong>Paso 4</strong> — Envía y espera la aprobación de RRHH.",
        replies: [
          { label: "💰 Ver pagos",       next: "pagos" },
          { label: "⬅️ Menú trabajador", next: "trabajador" },
        ]
      },
      pagos: {
        msg: "<strong>Pagos y Beneficios</strong> → menú lateral → grupo <em>Trabajadores</em>.<br><br>• Historial de pagos y boletas<br>• Fechas de pago programadas<br>• Montos y deducciones<br><br>Si hay un error en tu pago, usa <em>Reportar incidencia</em> para comunicarlo.",
        replies: [
          { label: "⚠️ Reportar incidencia", next: "incidencias" },
          { label: "⬅️ Menú trabajador",     next: "trabajador" },
        ]
      },
      incidencias: {
        msg: "<strong>Paso 1</strong> — Ve a <em>Incidencias</em>.<br><strong>Paso 2</strong> — Clic en <em>Nueva incidencia</em>.<br><strong>Paso 3</strong> — Describe el problema.<br><strong>Paso 4</strong> — Envía. El admin revisará y responderá.",
        replies: [
          { label: "👥 Ver directorio",  next: "directorio" },
          { label: "⬅️ Menú trabajador", next: "trabajador" },
        ]
      },
      directorio: {
        msg: "El <strong>Directorio</strong> tiene la lista de todos los trabajadores:<br>• Nombre, cargo y área<br>• Información de contacto<br>• Ruta asignada (si aplica)<br><br>Menú lateral → <em>Directorio</em>.",
        replies: [
          { label: "⬅️ Menú trabajador", next: "trabajador" },
          { label: "🏠 Inicio",          next: "start" },
        ]
      },

      // ── ADMINISTRADOR
      admin: {
        get msg() {
          return "¡Hola" + saludoNombre() + "! 👋 Como <strong>Administrador</strong>..."
        },
        replies: [
          { label: "📊 Panel de control",         next: "admin_dashboard" },
          { label: "👤 Gestionar trabajadores",    next: "admin_trabajadores" },
          { label: "📋 Revisar postulaciones",     next: "admin_postulaciones" },
          { label: "✅ Gestionar asistencias",     next: "admin_asistencia" },
          { label: "📨 Solicitudes e incidencias", next: "admin_solicitudes" },
          { label: "💼 Ofertas laborales",         next: "admin_ofertas" },

        ]
      },
      admin_dashboard: {
        msg: "El <strong>Panel de Control</strong> es tu vista general:<br>• Trabajadores activos<br>• Estadísticas de asistencia del día<br>• Postulaciones pendientes<br>• Solicitudes e incidencias abiertas<br><br>Se carga automáticamente al ingresar como administrador.",
        replies: [
          { label: "👤 Gestionar trabajadores", next: "admin_trabajadores" },
          { label: "📨 Ver solicitudes",        next: "admin_solicitudes" },
          { label: "⬅️ Menú principal",         next: "admin" },
        ]
      },
      admin_trabajadores: {
        msg: "En <strong>Directorio</strong> como administrador puedes:<br>• <strong>Agregar</strong> nuevos trabajadores<br>• <strong>Editar</strong> datos (cargo, área, ruta, turno)<br>• <strong>Eliminar</strong> trabajadores inactivos<br>• Buscar y filtrar el listado completo",
        replies: [
          { label: "📋 Revisar postulaciones", next: "admin_postulaciones" },
          { label: "⬅️ Menú admin",           next: "admin" },
        ]
      },
      admin_postulaciones: {
        msg: "<strong>Gestión de Postulaciones</strong>:<br><br><strong>Paso 1</strong> — Ve a <em>Postulaciones</em> en el menú lateral (Administración).<br><strong>Paso 2</strong> — Revisa la lista con su estado actual.<br><strong>Paso 3</strong> — Haz clic para ver el CV y los datos del postulante.<br><strong>Paso 4</strong> — Cambia el estado a <em>Aceptado</em> o <em>Rechazado</em> con notas.",
        replies: [
          { label: "✅ Gestionar asistencias", next: "admin_asistencia" },
          { label: "💼 Gestionar ofertas",    next: "admin_ofertas" },
          { label: "⬅️ Menú admin",           next: "admin" },
        ]
      },
      admin_asistencia: {
        msg: "En <strong>Registro de Asistencias</strong> (Administración) puedes:<br>• Ver asistencias de todos los trabajadores por día o mes<br>• Registrar asistencias manuales o editar registros<br>• Registrar hora de entrada/salida de cualquier trabajador<br>• Eliminar registros incorrectos",
        replies: [
          { label: "📨 Solicitudes e incidencias", next: "admin_solicitudes" },
          { label: "⬅️ Menú admin",               next: "admin" },
        ]
      },
      admin_solicitudes: {
        msg: "En <strong>Gestión de Peticiones</strong> accedes a solicitudes e incidencias:<br>• Ver todas las solicitudes de permiso / vacación<br>• Aprobar o rechazar con un clic y agregar respuesta<br>• Responder incidencias reportadas por trabajadores<br>• Ver historial completo de casos",
        replies: [
          { label: "📊 Panel de control",   next: "admin_dashboard" },
          { label: "⬅️ Menú admin",     next: "admin" },
        ]
      },
      admin_ofertas: {
        msg: "En <strong>Ofertas Laborales</strong> como administrador puedes:<br>• Crear nuevas ofertas con requisitos y beneficios<br>• Editar o cerrar ofertas publicadas<br>• Eliminar ofertas desactualizadas<br>• Ver quiénes han postulado a cada oferta",
        replies: [
          { label: "📋 Ver postulaciones",  next: "admin_postulaciones" },
          { label: "⬅️ Menú admin",         next: "admin" },
        ]
      },

       // ── FALLBACK ─────────────────────────────────────────────────────────
      fallback: {
        msg: "No encontré información sobre eso 🤔. Escribe una palabra clave o selecciona una opción de tu menú.",
        get replies() {
          return [{ label: "🔄 Ver mi menú principal", next: nodoInicio() }];
        }
      }
    },


    keywords: {
     "login|ingresar|contraseña|acceso|entrar|iniciar":          "login_help",
      "oferta|trabajo|empleo|cargo|vacante":                       "ofertas",
      "postular|postulación|aplicar|cv|curriculum":                "como_postular",
      "seguimiento|estado postulacion":                            "seguimiento",
      "mis asistencias|ver asistencia|historial asistencia|asistencia":       "asistencia",
      "solicitud|permiso|vacacion|licencia|vacaciones|solicitudes":            "solicitudes",
      "pago|sueldo|salario|boleta|remuneración|pago":                   "pagos",
      "incidencia|problema|reporte|incidente|incidencias":                     "incidencias",
      "directorio|compañeros|lista trabajadores":                  "directorio",
      "panel de control|panel principal|inicio admin":             "admin_dashboard",
      "registro asistencia|asistencias admin|gestionar asistencia|asistencia": "admin_asistencia",
      "agregar trabajador|nuevo trabajador|gestionar trabajadores|trabajadores": "admin_trabajadores",
      "postulaciones|revisar postulaciones|candidatos":            "admin_postulaciones",
      "solicitudes|incidencias|peticiones|gestionar solicitudes":  "admin_solicitudes",
      "ofertas admin|crear oferta|gestionar ofertas":              "admin_ofertas",
    }
  };

  // ── Persistencia en sessionStorage ─────────────────────────────────────
  const STORAGE_KEY = 'adChat_v2_' + ID_ROL;  // clave única por rol

  function saveState(messages, isOpenState) {
    try {
      sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ messages, isOpenState }));
    } catch(e) {}
  }

  function loadState() {
    try {
      const raw = sessionStorage.getItem(STORAGE_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch(e) { return null; }
  }

  function clearState() {
    try { sessionStorage.removeItem(STORAGE_KEY); } catch(e) {}
  }

  // Guarda los mensajes del DOM como array de {html, isUser}
  function collectMessages() {
    const msgs = [];
    messagesEl.querySelectorAll('.adMsg').forEach(function(wrap) {
      const isUser = wrap.classList.contains('user');
      const bub = wrap.querySelector('.adBub');
      if (bub) msgs.push({ html: bub.innerHTML, isUser });
    });
    return msgs;
  }

  // ── Estado ─────────────────────────────────────────────────────────────
  let isOpen       = false;
  let isTyping     = false;
  let initialized  = false;

  // ── DOM refs ────────────────────────────────────────────────────────────
  const trigger    = document.getElementById('adTrigger');
  const panel      = document.getElementById('adPanel');
  const closeBtn   = document.getElementById('adClose');
  const clearBtn   = document.getElementById('adClear');
  const messagesEl = document.getElementById('adMessages');
  const quickEl    = document.getElementById('adQR');
  const inputEl    = document.getElementById('adInput');
  const sendBtnEl  = document.getElementById('adSend');
  const iconChat   = document.getElementById('adIconChat');
  const iconX      = document.getElementById('adIconX');

  // ── Restaurar conversación previa ───────────────────────────────────────
   function restoreMessages(messages) {
    messages.forEach(function(m) {
      addMsg(m.html, m.isUser, true);  // true = no persistir al restaurar
    });
  }

  // ── Toggle panel ────────────────────────────────────────────────────────
  function togglePanel() {
    isOpen = !isOpen;
    panel.classList.toggle('open', isOpen);
    iconChat.style.display = isOpen ? 'none'  : 'block';
    iconX.style.display    = isOpen ? 'block' : 'none';
    if (isOpen && !initialized) {
      initialized = true;
      const saved = loadState();
      if (saved && saved.messages && saved.messages.length > 0) {
        restoreMessages(saved.messages);
        scrollBottom();
      } else {
        showNode(nodoInicio());
      }
    }
    if (isOpen) setTimeout(function() { inputEl.focus(); }, 250);
    saveState(collectMessages(), isOpen);
  }

  trigger.addEventListener('click', togglePanel);
  closeBtn.addEventListener('click', function(e) { e.stopPropagation(); togglePanel(); });
  clearBtn.addEventListener('click', function(e) {
    e.stopPropagation();
    clearState();
    messagesEl.innerHTML = '';
    quickEl.innerHTML    = '';
    initialized          = false;
    showNode(nodoInicio());
    initialized          = true;
  });

  // ── Helpers de chat ─────────────────────────────────────────────────────
  function scrollBottom() {
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }
  /**
   * @param {string}  html     - contenido HTML de la burbuja
   * @param {boolean} isUser   - true si es el usuario
   * @param {boolean} noSave   - true para suprimir persistencia (modo restauración)
   */  

  function addMsg(html, isUser, noSave) {
    const wrap = document.createElement('div');
    wrap.className = 'adMsg ' + (isUser ? 'user' : 'bot');
    const av = document.createElement('div');
    av.className = 'adMsgAv';
    av.textContent = isUser ? 'Tú' : 'AD';
    const bub = document.createElement('div');
    bub.className = 'adBub';
    bub.innerHTML = html;
    wrap.appendChild(av);
    wrap.appendChild(bub);
    messagesEl.appendChild(wrap);
    scrollBottom();
    if (!noSave) saveState(collectMessages(), isOpen);
  }

  function showTyping() {
    const wrap = document.createElement('div');
    wrap.className = 'adMsg bot';
    wrap.id = 'adTyping';
    const av = document.createElement('div');
    av.className = 'adMsgAv';
    av.textContent = 'AD';
    const bub = document.createElement('div');
    bub.className = 'adBub';
    bub.innerHTML = '<div class="ad-dots"><span></span><span></span><span></span></div>';
    wrap.appendChild(av);
    wrap.appendChild(bub);
    messagesEl.appendChild(wrap);
    scrollBottom();
  }

  function hideTyping() {
    const t = document.getElementById('adTyping');
    if (t) t.remove();
  }

  function resolveMsg(node) {
    return typeof node.msg === 'function' ? node.msg() : node.msg;
  }

  function showNode(key) {
    const node = KB.nodes[key] || KB.nodes.fallback;
    quickEl.innerHTML = '';
    isTyping = true;
    showTyping();
    setTimeout(function() {
      hideTyping();
      addMsg(resolveMsg(node), false);
      isTyping = false;
      if (node.replies) {
        node.replies.forEach(function(r) {
          const btn = document.createElement('button');
          btn.className = 'ad-qr-btn';
          btn.textContent = r.label;
          btn.addEventListener('click', function() {
            addMsg(r.label, true);
            quickEl.innerHTML = '';
            setTimeout(function() { showNode(r.next); }, 280);
          });
          quickEl.appendChild(btn);
        });
      }
      scrollBottom();
      saveState(collectMessages(), isOpen);
    }, 850);
  }

  function matchKw(text) {
    const low = text.toLowerCase();

    // Nodos válidos por rol — garantiza que nunca se cruzen contenidos
    const nodosPermitidos = {
      1: ['admin', 'admin_dashboard', 'admin_trabajadores', 'admin_postulaciones',
          'admin_asistencia', 'admin_solicitudes', 'admin_ofertas'],
      2: ['trabajador', 'asistencia', 'solicitudes', 'pagos', 'incidencias'],
      3: ['postulante', 'ofertas', 'como_postular', 'seguimiento'],
      0: null   // sin sesión: todo permitido
    };
    const permitidos = nodosPermitidos[ID_ROL];

    for (const pat in KB.keywords) {
      if (pat.split('|').some(function(w) { return low.includes(w.trim()); })) {
        const destino = KB.keywords[pat];
        if (!permitidos || permitidos.includes(destino)) return destino;
      }
    }
    return 'fallback';
  }

  function handleSend() {
    const text = inputEl.value.trim();
    if (!text || isTyping) return;
    inputEl.value = '';
    addMsg(text, true);
    quickEl.innerHTML = '';
    setTimeout(function() { showNode(matchKw(text) || 'fallback'); }, 280);
  }

  sendBtnEl.addEventListener('click', handleSend);
  inputEl.addEventListener('keydown', function(e) { if (e.key === 'Enter') handleSend(); });

  // ── Auto-restaurar si el panel estaba abierto al cambiar de módulo ──────
  (function() {
    const saved = loadState();
    if (saved && saved.isOpenState) {
      // Pequeño delay para que el DOM esté listo
      setTimeout(function() { togglePanel(); }, 100);
    }
  })();

})();
