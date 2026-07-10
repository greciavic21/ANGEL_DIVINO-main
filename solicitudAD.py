# solicitudAD.py
import bd

def listarSolicitudes():
    conn = bd.obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    s.id_solicitud,
                    s.tipo,
                    s.descripcion,
                    s.fecha_inicio,
                    s.fecha_fin,
                    s.estado,
                    s.respuesta_rrhh,
                    s.enviado_en,
                    s.resuelto_en,
                    u.nombres,
                    u.apellidos,
                    t.cargo,
                    COALESCE(r.nombre, 'Sin ruta') AS ruta
                FROM solicitudes s
                JOIN trabajadores  t ON t.id_trabajador = s.id_trabajador
                JOIN usuarios      u ON u.id_usuario    = t.id_usuario
                LEFT JOIN rutas_zonas r ON r.id_ruta    = t.id_ruta
                ORDER BY s.enviado_en DESC
            """)
            rows = cursor.fetchall()
            for r in rows:
                if r.get('enviado_en'):
                    r['enviado_en'] = r['enviado_en'].strftime('%d %b %Y')
                if r.get('resuelto_en'):
                    r['resuelto_en'] = r['resuelto_en'].strftime('%d %b %Y')
                if r.get('fecha_inicio'):
                    r['fecha_inicio'] = r['fecha_inicio'].strftime('%d %b %Y')
                if r.get('fecha_fin'):
                    r['fecha_fin'] = r['fecha_fin'].strftime('%d %b %Y')
            return rows
    finally:
        conn.close()


def cambiarEstadoSolicitud(id_solicitud, nuevo_estado, respuesta_rrhh=''):
    estados_validos = ('Pendiente', 'En revisión', 'Aprobado', 'Denegado')
    if nuevo_estado not in estados_validos:
        return False

    conn = bd.obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                UPDATE solicitudes
                SET
                    estado        = %s,
                    respuesta_rrhh = %s,
                    atendido_por  = %s,
                    resuelto_en   = CASE WHEN %s IN ('Aprobado','Denegado') THEN NOW() ELSE NULL END
                WHERE id_solicitud = %s
            """, (nuevo_estado, respuesta_rrhh, 1, nuevo_estado, id_solicitud))
        conn.commit()
        return True
    except Exception as e:
        print(f"[ERROR cambiarEstadoSolicitud] {e}")
        return False
    finally:
        conn.close()

def registrarSolicitud(id_trabajador, tipo, fecha_inicio, fecha_fin, descripcion):
    tipos_validos = ('Vacaciones', 'Permiso', 'Cambio de turno', 'Días extra', 'Otro')

    if tipo not in tipos_validos:
        return False

    conn = bd.obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                INSERT INTO solicitudes (
                    id_trabajador,
                    tipo,
                    descripcion,
                    fecha_inicio,
                    fecha_fin,
                    estado
                ) VALUES (%s, %s, %s, %s, %s, 'Pendiente')
            """, (
                id_trabajador,
                tipo,
                descripcion,
                fecha_inicio if fecha_inicio else None,
                fecha_fin if fecha_fin else None
            ))

        conn.commit()
        return True

    except Exception as e:
        print(f"[ERROR registrarSolicitud] {e}")
        return False

    finally:
        conn.close()


def listarSolicitudesTrabajador(id_trabajador):
    conn = bd.obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    s.id_solicitud,
                    s.tipo,
                    s.descripcion,
                    s.fecha_inicio,
                    s.fecha_fin,
                    s.estado,
                    s.respuesta_rrhh,
                    s.enviado_en,
                    CONCAT(
                        COALESCE(u.nombres, ''),
                        ' ',
                        COALESCE(u.apellidos, '')
                    ) AS responsable
                FROM solicitudes s
                LEFT JOIN usuarios u ON u.id_usuario = s.atendido_por
                WHERE s.id_trabajador = %s
                ORDER BY s.enviado_en DESC
                LIMIT 10
            """, (id_trabajador,))

            rows = cursor.fetchall()

            for r in rows:
                if r.get('fecha_inicio') and r.get('fecha_fin'):
                    r['periodo'] = (
                        r['fecha_inicio'].strftime('%d/%m/%Y') +
                        ' - ' +
                        r['fecha_fin'].strftime('%d/%m/%Y')
                    )
                elif r.get('fecha_inicio'):
                    r['periodo'] = r['fecha_inicio'].strftime('%d/%m/%Y')
                else:
                    r['periodo'] = '—'

                if not r.get('responsable') or r.get('responsable').strip() == '':
                    r['responsable'] = '—'

            return rows

    except Exception as e:
        print(f"[ERROR listarSolicitudesTrabajador] {e}")
        return []

    finally:
        conn.close()
