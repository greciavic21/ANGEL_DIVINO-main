# incidenciaAD.py

from bd import obtenerconexion


# ── MODELOO ANGEL ─────────────────────────────────────────────
class Incidencia():
    def __init__(
        self,
        id_trabajador,
        tipo,
        fecha_incidente,
        lugar,
        descripcion,
        personas_involucradas,
        hay_testigos,
        evidencia_url=None,
        id_ruta=None
    ):

        self.id_trabajador = id_trabajador
        self.tipo = tipo
        self.fecha_incidente = fecha_incidente
        self.lugar = lugar
        self.descripcion = descripcion
        self.personas_involucradas = personas_involucradas
        self.hay_testigos = hay_testigos
        self.evidencia_url = evidencia_url
        self.id_ruta = id_ruta


# ── INSERTAR INCIDENCIA ───────────────────────────────
def insertarIncidencia(obj):

    conn = obtenerconexion()

    try:
        with conn.cursor() as cursor:

            cursor.execute("""
                INSERT INTO incidencias (
                    id_trabajador,
                    id_ruta,
                    tipo,
                    fecha_incidente,
                    lugar,
                    descripcion,
                    personas_involucradas,
                    hay_testigos,
                    evidencia_url
                )
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                obj.id_trabajador,
                obj.id_ruta,
                obj.tipo,
                obj.fecha_incidente,
                obj.lugar,
                obj.descripcion,
                obj.personas_involucradas,
                obj.hay_testigos,
                obj.evidencia_url
            ))

        conn.commit()
        return True

    except Exception as e:
        conn.rollback()
        print(f"[ERROR insertarIncidencia] {e}")
        return False

    finally:
        conn.close()

# En tu incidenciaAD.py existente, AGREGA esta función:

def listarIncidencias():
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    i.id_incidencia,
                    i.tipo,
                    i.fecha_incidente,
                    i.lugar,
                    i.descripcion,
                    i.personas_involucradas,
                    i.hay_testigos,
                    i.estado,
                    i.respuesta_rrhh,
                    i.es_confidencial,
                    i.enviado_en,
                    u.nombres,
                    u.apellidos,
                    COALESCE(r.nombre, 'Sin ruta') AS ruta
                FROM incidencias i
                JOIN trabajadores  t ON t.id_trabajador = i.id_trabajador
                JOIN usuarios      u ON u.id_usuario    = t.id_usuario
                LEFT JOIN rutas_zonas r ON r.id_ruta    = i.id_ruta
                ORDER BY i.enviado_en DESC
            """)
            rows = cursor.fetchall()
            for r in rows:
                if r.get('enviado_en'):
                    r['enviado_en'] = r['enviado_en'].strftime('%d %b %Y')
                if r.get('fecha_incidente'):
                    r['fecha_incidente'] = str(r['fecha_incidente'])
            return rows
    finally:
        conn.close()

def cambiarEstadoIncidencia(id_incidencia, nuevo_estado, respuesta_rrhh=''):
    estados_validos = ('Recibido', 'En investigación', 'Resuelto', 'Archivado')
    if nuevo_estado not in estados_validos:
        return False
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                UPDATE incidencias
                SET estado = %s, respuesta_rrhh = %s,
                    atendido_por = 1,
                    resuelto_en = CASE WHEN %s IN ('Resuelto','Archivado') THEN NOW() ELSE NULL END
                WHERE id_incidencia = %s
            """, (nuevo_estado, respuesta_rrhh, nuevo_estado, id_incidencia))
        conn.commit()
        return True
    except Exception as e:
        print(f"[ERROR cambiarEstadoIncidencia] {e}")
        return False
    finally:
        conn.close()

# ── RESPONDER INCIDENCIA (desde panel admin) ──────────────────────────────────
def responderIncidencia(id_incidencia, estado, respuesta_rrhh, atendido_por):
    estados_validos = ('Recibido', 'En investigación', 'Resuelto', 'Archivado')
    if estado not in estados_validos:
        return False
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                UPDATE incidencias
                SET estado          = %s,
                    respuesta_rrhh  = %s,
                    atendido_por    = %s,
                    resuelto_en     = CASE WHEN %s IN ('Resuelto','Archivado') THEN NOW() ELSE NULL END
                WHERE id_incidencia = %s
            """, (estado, respuesta_rrhh, atendido_por, estado, id_incidencia))
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"[ERROR responderIncidencia] {e}")
        return False
    finally:
        conn.close()
#--

def listarRutasIncidencia():
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id_ruta, nombre FROM rutas_zonas WHERE activa = 1 ORDER BY nombre")
            return cursor.fetchall()
    finally:
        conn.close()

def obtenerIdTrabajadorPorUsuario(id_usuario):
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id_trabajador FROM trabajadores WHERE id_usuario = %s",
                (id_usuario,)
            )
            row = cursor.fetchone()
            return row['id_trabajador'] if row else None
    finally:
        conn.close()
