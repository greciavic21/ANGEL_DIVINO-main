from flask import Flask, render_template, request, abort, jsonify, flash, redirect, url_for, session
from functools import wraps
from datetime import date
from werkzeug.utils import secure_filename
import os, json, calendar as _cal

from bd import obtenerconexion
from usuarioAD import autenticarUsuario, autenticarPorRostro, registrarDescriptorFacial, obtenerEstadoFacial, actualizarPerfil
from trabajadorAD import Trabajador, insertarTrabajador, listarTrabajadores, obtenerTrabajadorPorId, actualizarTrabajador, eliminarTrabajador, listarRutas
from asistenciaAD import obtenerStatsAsistenciaHoy, guardarAsistenciasDia, listarAsistenciasTrabajador, listarAsistenciasDia, listarAsistenciasMes, obtenerResumenTrabajador, eliminarAsistencia, obtenerInfoTrabajador, registrarHora
from incidenciaAD import Incidencia, insertarIncidencia, listarIncidencias, cambiarEstadoIncidencia, responderIncidencia,listarRutasIncidencia, obtenerIdTrabajadorPorUsuario
from ofertasAD import OfertaLaboral, Postulante, insertarOfertaLaboral, guardarPostulacion, listarOfertasLaborales, actualizarOfertaLaboral, eliminarOfertaLaboral
from postulacionAD import listarPostulaciones, cambiarEstadoPostulacion, listarPostulacionesPorUsuario
from solicitudAD import listarSolicitudes, cambiarEstadoSolicitud, registrarSolicitud, listarSolicitudesTrabajador
from flask import send_from_directory


app = Flask(__name__)
app.secret_key = 'clave_secreta_angel_divino_bus_2026'


# ── Decoraddor de acceso ───────────────────────────────────────────────────────
def login_required(roles=None):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if 'id_usuario' not in session:
                flash('Debes iniciar sesión para continuar.', 'error')
                return redirect(url_for('login'))
            if roles and session.get('id_rol') not in roles:
                flash('No tienes permiso para acceder a esa página.', 'error')
                destino = {1: 'admin_dashboard', 2: 'index', 3: 'ofertas'}
                return redirect(url_for(destino.get(session.get('id_rol'), 'login')))
            return f(*args, **kwargs)
        return wrapper
    return decorator


# ── Manejadores de error ──────────────────────────────────────────────────────
@app.errorhandler(400)
def error_400(e):
    return render_template('error400.html'), 400

@app.errorhandler(500)
def error_500(e):
    return render_template('error500.html'), 500


# ── Autenticación ─────────────────────────────────────────────────────────────

@app.route('/')
def inicio():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    try:
        if request.method == 'POST':
            email    = request.form.get('usuario', '').strip().lower()
            password = request.form.get('password', '').strip()
            usuario  = autenticarUsuario(email, password)
            if usuario:
                session['id_usuario']       = usuario['id_usuario']
                session['id_rol']           = usuario['id_rol']
                session['rol']              = usuario['rol']
                session['nombres']          = usuario['nombres']
                session['apellidos']        = usuario['apellidos']
                session['email']            = usuario['email']
                session['telefono']         = usuario.get('telefono') or ''
                session['avatar_iniciales'] = usuario['avatar_iniciales']
                destino = {1: 'admin_dashboard', 2: 'index', 3: 'ofertas'}
                return redirect(url_for(destino.get(usuario['id_rol'], 'login')))
            flash('Usuario o contraseña incorrectos.', 'error')
            return redirect(url_for('login'))
        return render_template('login.html')
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/logout')
def logout():
    # Limpiar también cualquier flash acumulado antes de redirigir al login
    from flask import get_flashed_messages
    get_flashed_messages()
    session.clear()
    return redirect(url_for('login'))


# ── Login facial ──────────────────────────────────────────────────────────────

@app.route('/facial-login', methods=['POST'])
def facial_login():
    try:
        body               = request.get_json()
        descriptor_entrada = body.get('descriptor')
        if not descriptor_entrada or len(descriptor_entrada) != 128:
            return jsonify({'ok': False, 'msg': 'Descriptor inválido'}), 400
        usuario, dist = autenticarPorRostro(descriptor_entrada)
        if usuario:
            session['id_usuario']       = usuario['id_usuario']
            session['id_rol']           = usuario['id_rol']
            session['rol']              = usuario['rol']
            session['nombres']          = usuario['nombres']
            session['apellidos']        = usuario['apellidos']
            session['email']            = usuario['email']
            session['telefono']         = usuario['telefono'] or ''
            session['avatar_iniciales'] = usuario['avatar_iniciales']
            destino = {1: 'admin_dashboard', 2: 'index', 3: 'ofertas'}
            return jsonify({'ok': True, 'redirect': url_for(destino.get(usuario['id_rol'], 'index'))})
        return jsonify({'ok': False, 'msg': f'Rostro no reconocido (dist={dist:.3f})'})
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/facial-registrar', methods=['POST'])
@login_required()
def facial_registrar():
    try:
        body       = request.get_json()
        descriptor = body.get('descriptor')
        if not descriptor or len(descriptor) != 128:
            return jsonify({'ok': False, 'msg': 'Descriptor inválido'}), 400
        if registrarDescriptorFacial(session['id_usuario'], descriptor):
            return jsonify({'ok': True})
        return jsonify({'ok': False, 'msg': 'No se pudo guardar'}), 500
    except:
        return '<p>Problemas en el procesamiento</p>'


# ── Panel principal ───────────────────────────────────────────────────────────

@app.route('/index')
@login_required(roles=[1, 2])
def index():
    try:
        stats = obtenerStatsAsistenciaHoy()
        return render_template('index.html', stats=stats)
    except:
        return render_template('index.html', stats={'pct_hoy': 0, 'pct_ayer': 0, 'delta': 0, 'presentes_hoy': 0, 'total_trabajadores': 0})


# ── Perfil ────────────────────────────────────────────────────────────────────

@app.route('/actualizar_perfil', methods=['POST'])
@login_required()
def perfil_actualizar():
    try:
        body      = request.get_json()
        nombres   = body.get('nombres', '').strip()
        apellidos = body.get('apellidos', '').strip()
        email     = body.get('email', '').strip()
        telefono  = body.get('telefono', '').strip()
        if not nombres or not apellidos or not email:
            return jsonify({'ok': False, 'msg': 'Campos obligatorios vacíos'}), 400
        if actualizarPerfil(session['id_usuario'], nombres, apellidos, email, telefono):
            session['nombres']          = nombres
            session['apellidos']        = apellidos
            session['email']            = email
            session['telefono']         = telefono
            session['avatar_iniciales'] = (nombres[0] + apellidos[0]).upper()
            return jsonify({'ok': True})
        return jsonify({'ok': False, 'msg': 'No se pudo actualizar'}), 500
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/estado_facial')
@login_required()
def facial_estado():
    try:
        return jsonify({'registrado': obtenerEstadoFacial(session['id_usuario'])})
    except:
        return '<p>Problemas en el procesamiento</p>'


# ── Trabajadores ──────────────────────────────────────────────────────────────

@app.route('/directorio')
@login_required(roles=[1, 2])
def listar_trabajadores():
    try:
        trabajadores = listarTrabajadores()
        rutas        = listarRutas()
        return render_template('directorio.html', trabajadores=trabajadores, rutas=rutas, total=len(trabajadores))
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/guardar_trabajador', methods=['POST'])
@login_required(roles=[1])
def guardar_trabajador():
    try:
        obj = Trabajador(
            nombres   = request.form['nombres'],
            apellidos = request.form['apellidos'],
            dni       = request.form['dni'],
            email     = request.form['email'],
            telefono  = request.form.get('telefono', ''),
            cargo     = request.form['cargo'],
            id_ruta   = request.form.get('id_ruta') or None,
            turno     = request.form['turno'],
            estado    = request.form['estado'],
        )
        if insertarTrabajador(obj):
            return redirect(url_for('listar_trabajadores'))
        return '<p>Problemas en la inserción</p>'
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/trabajador/<int:id_trabajador>')
@login_required(roles=[1])
def obtener_trabajador(id_trabajador):
    try:
        trabajador = obtenerTrabajadorPorId(id_trabajador)
        if trabajador:
            return jsonify(trabajador)
        abort(404)
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/actualizar_trabajador', methods=['POST'])
@login_required(roles=[1])
def actualizar_trabajador():
    try:
        obj = Trabajador(
            id_trabajador = request.form['id_trabajador'],
            nombres       = request.form['nombres'],
            apellidos     = request.form['apellidos'],
            dni           = request.form['dni'],
            email         = request.form['email'],
            telefono      = request.form.get('telefono', ''),
            cargo         = request.form['cargo'],
            id_ruta       = request.form.get('id_ruta') or None,
            turno         = request.form['turno'],
            estado        = request.form['estado'],
        )
        if actualizarTrabajador(obj):
            return redirect(url_for('listar_trabajadores'))
        return '<p>Problemas en la actualización</p>'
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/eliminar_trabajador/<int:id_trabajador>', methods=['POST'])
@login_required(roles=[1])
def eliminar_trabajador(id_trabajador):
    try:
        if eliminarTrabajador(id_trabajador):
            return redirect(url_for('listar_trabajadores'))
        return '<p>Problemas en la eliminación</p>'
    except:
        return '<p>Problemas en el procesamiento</p>'


# ── Asistencia ────────────────────────────────────────────────────────────────

@app.route('/asistencia')
@login_required(roles=[1, 2])
def asistencia():
    try:
        hoy            = date.today()
        anio           = request.args.get('anio', hoy.year,  type=int)
        mes            = request.args.get('mes',  hoy.month, type=int)
        trabajador     = obtenerInfoTrabajador(session['id_usuario'])
        asistencias    = listarAsistenciasTrabajador(session['id_usuario'], anio, mes)
        resumen        = obtenerResumenTrabajador(session['id_usuario'], anio, mes)
        primer_dow_dom = (date(anio, mes, 1).weekday() + 1) % 7
        dias_en_mes    = _cal.monthrange(anio, mes)[1]
        return render_template('asistencia.html',
                               trabajador=trabajador, asistencias=asistencias,
                               resumen=resumen, anio=anio, mes=mes, hoy=hoy,
                               primer_dow_dom=primer_dow_dom, dias_en_mes=dias_en_mes)
    except:
        return '<p>Problemas en el procesamiento</p>'


# ── Solicitudes ───────────────────────────────────────────────────────────────

@app.route('/solicitudes')
@login_required(roles=[1, 2])
def solicitudes():
    try:
        solicitudes_recientes = listarSolicitudesTrabajador(session['id_usuario'])
        return render_template('solicitudes.html', solicitudes_recientes=solicitudes_recientes)
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/guardar_solicitud', methods=['POST'])
@login_required(roles=[1, 2])
def guardar_solicitud():
    try:
        tipo         = request.form.get('tipo')
        fecha_inicio = request.form.get('fecha_inicio')
        fecha_fin    = request.form.get('fecha_fin')
        descripcion  = request.form.get('descripcion', '').strip()
        if not tipo or not fecha_inicio or not fecha_fin or not descripcion:
            flash('Completa todos los campos obligatorios antes de enviar la solicitud.', 'error')
            return redirect(url_for('solicitudes'))
        if fecha_fin < fecha_inicio:
            flash('La fecha de fin no puede ser anterior a la fecha de inicio.', 'error')
            return redirect(url_for('solicitudes'))
        if registrarSolicitud(session['id_usuario'], tipo, fecha_inicio, fecha_fin, descripcion):
            flash('Solicitud registrada correctamente ✅', 'success')
            return redirect(url_for('solicitudes'))
        return '<p>Problemas en la inserción</p>'
    except:
        return '<p>Problemas en el procesamiento</p>'


# ── Pagos e Incidencias ───────────────────────────────────────────────────────

@app.route('/pagos')
@login_required(roles=[1, 2])
def pagos():
    return render_template('pagos.html')
##CAMBIOS NUEVOS 26/06
@app.route('/incidencias')
@login_required(roles=[1, 2])
def incidencias():
    rutas = listarRutasIncidencia()
    return render_template('incidencias.html', rutas=rutas)

@app.route('/guardar_incidencia', methods=['POST'])
@login_required(roles=[1, 2])
def guardar_incidencia():
    try:
        id_trabajador = obtenerIdTrabajadorPorUsuario(session['id_usuario'])
        if not id_trabajador:
            flash('No se encontró tu perfil de trabajador.', 'error')
            return redirect(url_for('incidencias'))

        id_ruta = request.form.get('id_ruta') or None
        if id_ruta:
            id_ruta = int(id_ruta)

        obj = Incidencia(
            id_trabajador         = id_trabajador,
            tipo                  = request.form['tipo'],
            fecha_incidente       = request.form['fecha_incidente'],
            lugar                 = request.form['lugar'],
            descripcion           = request.form['descripcion'],
            personas_involucradas = request.form.get('personas_involucradas'),
            hay_testigos          = request.form['hay_testigos'],
            evidencia_url         = None,
            id_ruta               = id_ruta,
        )
        if insertarIncidencia(obj):
            flash('Incidencia registrada correctamente ✅', 'success')
            return redirect(url_for('incidencias'))
        return '<p>Problemas en la inserción</p>'
    except Exception as e:
        print(f"[ERROR guardar_incidencia] {e}")
        return '<p>Problemas en el procesamiento</p>'

# ── Ofertas laborales ─────────────────────────────────────────────────────────

@app.route('/ofertas')
@login_required(roles=[1, 2, 3])
def ofertas():
    try:
        lista_ofertas = listarOfertasLaborales()
        return render_template('ofertas.html', ofertas=lista_ofertas)
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/seguimiento')
@login_required(roles=[3])
def seguimiento():
    try:
        postulaciones = listarPostulacionesPorUsuario(session['id_usuario'])
        return render_template('seguimiento.html', postulaciones=postulaciones)
    except:
        return render_template('seguimiento.html', postulaciones=[])

@app.route('/ofertas/postular', methods=['POST'])
@login_required(roles=[3])
def postular_oferta():
    try:
        id_oferta = request.form['id_oferta']
        carta     = request.form.get('carta_presentacion', '')
        file      = request.files.get('cv_archivo')
        cv_url    = 'Sin archivo'
        if file and file.filename != '':
            filename   = secure_filename(file.filename)
            upload_dir = os.path.join('static', 'uploads', 'cvs')
            os.makedirs(upload_dir, exist_ok=True)
            file.save(os.path.join(upload_dir, filename))
            cv_url = f'uploads/cvs/{filename}'
        obj_postulante = Postulante(id_usuario=session['id_usuario'], cv_url=cv_url)
        if guardarPostulacion(obj_postulante, id_oferta, carta):
            flash('¡Postulación enviada correctamente! Éxitos en el proceso 🚀', 'success')
            return redirect(url_for('ofertas'))
        return '<p>Problemas en la inserción</p>'
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/admin/ofertas/guardar', methods=['POST'])
@login_required(roles=[1])
def guardar_oferta_laboral():
    try:
        id_dep   = request.form.get('id_departamento')
        id_rut   = request.form.get('id_ruta')
        vacantes = request.form['vacantes']
        obj = OfertaLaboral(
            id_departamento = int(id_dep) if id_dep else None,
            id_ruta         = int(id_rut) if id_rut else None,
            creado_por      = session['id_usuario'],
            titulo          = request.form['titulo'],
            descripcion     = request.form['descripcion'],
            requisitos      = request.form.get('requisitos') or None,
            beneficios      = request.form.get('beneficios') or None,
            tipo_jornada    = request.form['tipo_jornada'],
            vacantes        = int(vacantes) if vacantes else 1,
            fecha_limite    = request.form['fecha_limite'] or None,
            estado          = request.form['estado'],
        )
        if insertarOfertaLaboral(obj):
            return redirect(url_for('ofertas'))
        return '<p>Problemas en la inserción</p>'
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/admin/ofertas/actualizar/<int:id_oferta>', methods=['POST'])
@login_required(roles=[1])
def actualizar_oferta_laboral(id_oferta):
    try:
        id_dep   = request.form.get('id_departamento')
        id_rut   = request.form.get('id_ruta')
        vacantes = request.form.get('vacantes', '1')
        obj = OfertaLaboral(
            id_oferta       = id_oferta,
            id_departamento = int(id_dep) if id_dep else None,
            id_ruta         = int(id_rut) if id_rut else None,
            creado_por      = session['id_usuario'],
            titulo          = request.form['titulo'],
            descripcion     = request.form['descripcion'],
            requisitos      = request.form.get('requisitos') or None,
            beneficios      = request.form.get('beneficios') or None,
            tipo_jornada    = request.form['tipo_jornada'],
            vacantes        = int(vacantes) if vacantes else 1,
            fecha_limite    = request.form['fecha_limite'] or None,
            estado          = request.form['estado'],
        )
        if actualizarOfertaLaboral(obj):
            return redirect(url_for('ofertas'))
        return '<p>Problemas en la actualización</p>'
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/admin/ofertas/eliminar/<int:id_oferta>', methods=['POST'])
@login_required(roles=[1])
def eliminar_oferta_laboral(id_oferta):
    try:
        if eliminarOfertaLaboral(id_oferta):
            return redirect(url_for('ofertas'))
        return '<p>Problemas en la eliminación</p>'
    except:
        return '<p>Problemas en el procesamiento</p>'


# ── Administración — Asistencia ───────────────────────────────────────────────

@app.route('/admin-asistencia')
@login_required(roles=[1])
def admin_asistencia():
    try:
        hoy            = date.today()
        anio           = request.args.get('anio', hoy.year,  type=int)
        mes            = request.args.get('mes',  hoy.month, type=int)
        trabajadores   = listarTrabajadores()
        dias_mes       = listarAsistenciasMes(anio, mes)
        primer_dow_dom = (date(anio, mes, 1).weekday() + 1) % 7
        dias_en_mes    = _cal.monthrange(anio, mes)[1]
        dias_guardados = {str(d['fecha']): True for d in dias_mes}
        return render_template('admin-asistencia.html',
                               trabajadores=trabajadores, dias_mes=dias_mes,
                               dias_guardados_json=json.dumps(dias_guardados),
                               anio=anio, mes=mes, hoy=hoy,
                               primer_dow_dom=primer_dow_dom, dias_en_mes=dias_en_mes)
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/asistencias/dia')
@login_required(roles=[1])
def asistencias_dia():
    try:
        fecha_str = request.args.get('fecha')
        if not fecha_str:
            return jsonify({'error': 'Falta parámetro fecha'}), 400
        return jsonify(listarAsistenciasDia(fecha_str))
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/guardar_asistencias_dia', methods=['POST'])
@login_required(roles=[1])
def guardar_asistencias_dia():
    try:
        fecha     = request.form['fecha']
        registros = json.loads(request.form['registros'])
        if guardarAsistenciasDia(fecha, registros, registrado_por=session['id_usuario']):
            return jsonify({'ok': True})
        return '<p>Problemas en la inserción</p>'
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/registrar_hora', methods=['POST'])
@login_required(roles=[1])
def registrar_hora():
    try:
        id_trabajador = int(request.form['id_trabajador'])
        fecha         = request.form['fecha']
        tipo          = request.form['tipo']
        resultado     = registrarHora(id_trabajador, fecha, tipo)
        if resultado:
            return jsonify({'ok': True, 'hora': resultado})
        return '<p>Problemas en la actualización</p>'
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/eliminar_asistencia/<int:id_asistencia>', methods=['POST'])
@login_required(roles=[1])
def eliminar_asistencia(id_asistencia):
    try:
        if eliminarAsistencia(id_asistencia):
            return jsonify({'ok': True})
        return '<p>Problemas en la eliminación</p>'
    except:
        return '<p>Problemas en el procesamiento</p>'


# ── Administración — Dashboard ────────────────────────────────────────────────

@app.route('/admin-dashboard')
@login_required(roles=[1])
def admin_dashboard():
    return render_template('admin-dashboard.html')

@app.route('/responder_incidencia', methods=['POST'])
@login_required(roles=[1])
def responder_incidencia():
    try:
        id_incidencia = request.form['id_incidencia']
        estado        = request.form['estado']
        respuesta     = request.form['respuesta_rrhh']
        if responderIncidencia(id_incidencia, estado, respuesta, atendido_por=session['id_usuario']):
            flash('Incidencia actualizada correctamente ✅', 'success')
            return redirect(url_for('admin_dashboard'))
        return '<p>Problemas en la actualización</p>'
    except:
        return '<p>Problemas en el procesamiento</p>'


# ── Administración — Postulaciones ────────────────────────────────────────────

@app.route('/admin-postulaciones')
@login_required(roles=[1])
def admin_postulaciones():
    return render_template('admin-postulaciones.html')

@app.route('/uploads/cvs/<path:filename>')
@login_required(roles=[1])
def ver_cv(filename):
    try:
        carpeta = os.path.join(app.root_path, 'static', 'uploads', 'cvs')
        return send_from_directory(carpeta, filename)
    except:
        return '<p>Problemas en el procesamiento</p>'


# ── Incidencias ───────────────────────────────────────────────────────────────

@app.route('/listar_incidencias')
@login_required(roles=[1])
def listar_incidencias():
    try:
        return jsonify(listarIncidencias())
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/estado_incidencia/<int:id_incidencia>', methods=['POST'])
@login_required(roles=[1])
def estado_incidencia(id_incidencia):
    try:
        body = request.get_json()
        if cambiarEstadoIncidencia(id_incidencia, body.get('estado', ''), body.get('respuesta', '')):
            return jsonify({'ok': True})
        return jsonify({'ok': False}), 400
    except:
        return '<p>Problemas en el procesamiento</p>'


# ── Solicitudes ───────────────────────────────────────────────────────────────

@app.route('/listar_solicitudes_admin')
@login_required(roles=[1])
def listar_solicitudes_admin():
    try:
        return jsonify(listarSolicitudes())
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/estado_solicitud/<int:id_solicitud>', methods=['POST'])
@login_required(roles=[1])
def estado_solicitud(id_solicitud):
    try:
        body = request.get_json()
        if cambiarEstadoSolicitud(id_solicitud, body.get('estado', ''), body.get('respuesta', '')):
            return jsonify({'ok': True})
        return jsonify({'ok': False}), 400
    except:
        return '<p>Problemas en el procesamiento</p>'


# ── Postulaciones ─────────────────────────────────────────────────────────────

@app.route('/listar_postulaciones')
@login_required(roles=[1])
def listar_postulaciones():
    try:
        return jsonify(listarPostulaciones())
    except:
        return '<p>Problemas en el procesamiento</p>'

@app.route('/estado_postulacion/<int:id_postulacion>', methods=['POST'])
@login_required(roles=[1])
def cambiar_estado_postulacion(id_postulacion):
    try:
        body         = request.get_json()
        nuevo_estado = body.get('estado', '')
        notas        = body.get('notas_rrhh', '')
        if cambiarEstadoPostulacion(id_postulacion, nuevo_estado, notas):
            return jsonify({'ok': True})
        return jsonify({'ok': False, 'error': 'Estado no válido o error en BD'}), 400
    except:
        return '<p>Problemas en el procesamiento</p>'


if __name__ == '__main__':
    app.run(debug=False)
