from bd import obtenerconexion
import datetime


# ── Helper: PyMySQL devuelve TIME como timedelta; lo convertimos a "HH:MM:SS" ─
def _td_to_str(val):
    """Convierte timedelta o datetime.time a string 'HH:MM' (o None)."""
    if val is None:
        return None
    if isinstance(val, datetime.timedelta):
        total = int(val.total_seconds())
        h, rem = divmod(total, 3600)
        m, _   = divmod(rem, 60)
        return f"{h:02d}:{m:02d}"
    if isinstance(val, datetime.time):
        return val.strftime('%H:%M')
    return str(val)


# Horas automáticas según turno/estado
HORAS_AUTO = {
    'Mañana':  {'entrada': '06:00', 'salida': '14:00'},
    'Tarde':   {'entrada': '14:00', 'salida': '22:00'},
    'Noche':   {'entrada': '22:00', 'salida': '06:00'},
    'default': {'entrada': '08:00', 'salida': '17:00'},
}


# ── Modelo ────────────────────────────────────────────────────────────────────
class Asistencia():
    def __init__(self, id_trabajador, fecha, estado,
                 hora_entrada=None, hora_salida=None,
                 observacion=None, registrado_por=None,
                 id_asistencia=None):
        self.id_asistencia  = id_asistencia
        self.id_trabajador  = id_trabajador
        self.fecha          = fecha
        self.hora_entrada   = hora_entrada
        self.hora_salida    = hora_salida
        self.estado         = estado
        self.observacion    = observacion
        self.registrado_por = registrado_por


# ── CREATE / UPDATE (upsert) ──────────────────────────────────────────────────
def guardarAsistencia(obj):
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                INSERT INTO `asistencias`
                    (`id_trabajador`, `fecha`, `hora_entrada`, `hora_salida`,
                     `estado`, `observacion`, `registrado_por`)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    `hora_entrada`   = VALUES(`hora_entrada`),
                    `hora_salida`    = VALUES(`hora_salida`),
                    `estado`         = VALUES(`estado`),
                    `observacion`    = VALUES(`observacion`),
                    `registrado_por` = VALUES(`registrado_por`)
            """, (
                obj.id_trabajador, obj.fecha,
                obj.hora_entrada or None, obj.hora_salida or None,
                obj.estado, obj.observacion or None,
                obj.registrado_por or None,
            ))
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"[ERROR guardarAsistencia] {e}")
        return False
    finally:
        conn.close()


def guardarAsistenciasDia(fecha, registros, registrado_por=1):
    """
    Guarda la asistencia de varios trabajadores en un mismo día.
    Si el estado es 'Descanso' o 'Falta*', hora_entrada/salida quedan NULL.
    Si es Presente/Tardanza y no trae horas, las asigna automáticamente según turno.
    """
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            for r in registros:
                estado  = r.get('estado', 'Presente')
                turno   = r.get('turno', 'default')
                horario = HORAS_AUTO.get(turno, HORAS_AUTO['default'])

                if estado in ('Falta injustificada', 'Falta justificada', 'Descanso'):
                    h_entrada = None
                    h_salida  = None
                else:
                    # Entrada y salida: NULL hasta que el admin haga clic en el botón
                    # El horario del turno se muestra solo como referencia visual
                    h_entrada = r.get('hora_entrada') or None
                    h_salida  = r.get('hora_salida')  or None

                cursor.execute("""
                    INSERT INTO `asistencias`
                        (`id_trabajador`, `fecha`, `hora_entrada`, `hora_salida`,
                         `estado`, `observacion`, `registrado_por`)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        `hora_entrada`   = VALUES(`hora_entrada`),
                        `hora_salida`    = VALUES(`hora_salida`),
                        `estado`         = VALUES(`estado`),
                        `observacion`    = VALUES(`observacion`),
                        `registrado_por` = VALUES(`registrado_por`)
                """, (
                    r['id_trabajador'], fecha,
                    h_entrada, h_salida, estado,
                    r.get('observacion') or None,
                    registrado_por,
                ))
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"[ERROR guardarAsistenciasDia] {e}")
        return False
    finally:
        conn.close()


# ── READ ──────────────────────────────────────────────────────────────────────
def listarAsistenciasTrabajador(id_trabajador, anio, mes):
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    a.id_asistencia,
                    a.fecha,
                    a.hora_entrada,
                    a.hora_salida,
                    a.estado,
                    a.observacion
                FROM `asistencias` a
                WHERE a.id_trabajador = %s
                  AND YEAR(a.fecha)  = %s
                  AND MONTH(a.fecha) = %s
                ORDER BY a.fecha
            """, (id_trabajador, anio, mes))
            rows = cursor.fetchall()
            # Normalizar timedelta → str para que Jinja no explote
            for row in rows:
                row['hora_entrada'] = _td_to_str(row['hora_entrada'])
                row['hora_salida']  = _td_to_str(row['hora_salida'])
            return rows
    except Exception as e:
        print(f"[ERROR listarAsistenciasTrabajador] {e}")
        raise
    finally:
        conn.close()


def listarAsistenciasDia(fecha):
    """Devuelve trabajadores activos + su asistencia del día (JSON-safe)."""
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    t.id_trabajador,
                    CONCAT(u.nombres, ' ', u.apellidos) AS nombre_completo,
                    u.avatar_iniciales,
                    COALESCE(r.nombre, 'Sin asignar') AS zona,
                    t.turno,
                    a.id_asistencia,
                    a.hora_entrada,
                    a.hora_salida,
                    a.estado,
                    a.observacion
                FROM `trabajadores` t
                JOIN `usuarios`     u ON u.id_usuario = t.id_usuario
                LEFT JOIN `rutas_zonas` r ON r.id_ruta = t.id_ruta
                LEFT JOIN `asistencias` a
                    ON a.id_trabajador = t.id_trabajador
                   AND a.fecha = %s
                WHERE t.estado IN ('Activo', 'Vacaciones')
                ORDER BY u.apellidos, u.nombres
            """, (fecha,))
            rows = cursor.fetchall()
            # Serializar tipos no-JSON: timedelta, date, datetime
            for row in rows:
                row['hora_entrada'] = _td_to_str(row['hora_entrada'])
                row['hora_salida']  = _td_to_str(row['hora_salida'])
                if isinstance(row.get('fecha'), datetime.date):
                    row['fecha'] = str(row['fecha'])
            return rows
    except Exception as e:
        print(f"[ERROR listarAsistenciasDia] {e}")
        raise
    finally:
        conn.close()


def listarAsistenciasMes(anio, mes):
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    a.fecha,
                    COUNT(*) AS total,
                    SUM(a.estado = 'Presente')              AS presentes,
                    SUM(a.estado = 'Tardanza')              AS tardanzas,
                    SUM(a.estado IN ('Falta justificada',
                                     'Falta injustificada')) AS faltas
                FROM `asistencias` a
                WHERE YEAR(a.fecha) = %s AND MONTH(a.fecha) = %s
                GROUP BY a.fecha
                ORDER BY a.fecha
            """, (anio, mes))
            rows = cursor.fetchall()
            for row in rows:
                if isinstance(row.get('fecha'), datetime.date):
                    row['fecha'] = str(row['fecha'])
            return rows
    except Exception as e:
        print(f"[ERROR listarAsistenciasMes] {e}")
        raise
    finally:
        conn.close()


# ── REGISTRAR HORA (entrada o salida individual) ──────────────────────────────
def registrarHora(id_trabajador, fecha, tipo):
    """
    Registra la hora actual como hora_entrada o hora_salida para un trabajador en una fecha.
    tipo: 'entrada' o 'salida'
    Retorna la hora registrada como string 'HH:MM' o None si falla.
    """
    if tipo not in ('entrada', 'salida'):
        return None
    campo = 'hora_entrada' if tipo == 'entrada' else 'hora_salida'
    hora_actual = datetime.datetime.now().strftime('%H:%M:%S')
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute(f"""
                UPDATE `asistencias`
                SET `{campo}` = %s
                WHERE `id_trabajador` = %s AND `fecha` = %s
            """, (hora_actual, id_trabajador, fecha))
        conn.commit()
        if cursor.rowcount == 0:
            return None
        return hora_actual[:5]
    except Exception as e:
        conn.rollback()
        print(f"[ERROR registrarHora] {e}")
        return None
    finally:
        conn.close()

def obtenerResumenTrabajador(id_trabajador, anio, mes):
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    COUNT(*)                                   AS total_dias,
                    SUM(estado = 'Presente')                   AS presentes,
                    SUM(estado = 'Tardanza')                   AS tardanzas,
                    SUM(estado IN ('Falta justificada',
                                   'Falta injustificada'))     AS faltas,
                    SUM(estado = 'Descanso')                   AS descansos
                FROM `asistencias`
                WHERE id_trabajador = %s
                  AND YEAR(fecha)   = %s
                  AND MONTH(fecha)  = %s
            """, (id_trabajador, anio, mes))
            return cursor.fetchone()
    except Exception as e:
        print(f"[ERROR obtenerResumenTrabajador] {e}")
        raise
    finally:
        conn.close()


# ── DELETE ────────────────────────────────────────────────────────────────────
def eliminarAsistencia(id_asistencia):
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "DELETE FROM `asistencias` WHERE `id_asistencia` = %s",
                (id_asistencia,)
            )
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"[ERROR eliminarAsistencia] {e}")
        return False
    finally:
        conn.close()


# ── AUXILIARES ────────────────────────────────────────────────────────────────
def obtenerInfoTrabajador(id_trabajador):
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    t.id_trabajador,
                    CONCAT(u.nombres, ' ', u.apellidos) AS nombre_completo,
                    u.avatar_iniciales,
                    t.cargo,
                    t.turno,
                    COALESCE(r.nombre, 'Sin asignar') AS zona
                FROM `trabajadores` t
                JOIN `usuarios`     u ON u.id_usuario = t.id_usuario
                LEFT JOIN `rutas_zonas` r ON r.id_ruta = t.id_ruta
                WHERE t.id_trabajador = %s
            """, (id_trabajador,))
            return cursor.fetchone()
    except Exception as e:
        print(f"[ERROR obtenerInfoTrabajador] {e}")
        raise
    finally:
        conn.close()


# ── STATS PARA EL DASHBOARD ───────────────────────────────────────────────────
def obtenerStatsAsistenciaHoy():
    """
    Calcula el porcentaje de asistencia de hoy y de ayer para el dashboard.
    Retorna dict con: pct_hoy, pct_ayer, delta, presentes_hoy, total_trabajadores
    """
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            # Total trabajadores activos
            cursor.execute("SELECT COUNT(*) AS total FROM trabajadores WHERE estado IN ('Activo','Vacaciones')")
            total = cursor.fetchone()['total'] or 0

            if total == 0:
                return {'pct_hoy': 0, 'pct_ayer': 0, 'delta': 0,
                        'presentes_hoy': 0, 'total_trabajadores': 0}

            # Asistencia de hoy
            cursor.execute("""
                SELECT
                    SUM(estado IN ('Presente','Tardanza')) AS asistieron
                FROM asistencias
                WHERE fecha = CURDATE()
            """)
            row_hoy  = cursor.fetchone()
            asist_hoy = int(row_hoy['asistieron'] or 0)

            # Asistencia de ayer
            cursor.execute("""
                SELECT
                    SUM(estado IN ('Presente','Tardanza')) AS asistieron
                FROM asistencias
                WHERE fecha = CURDATE() - INTERVAL 1 DAY
            """)
            row_ayer  = cursor.fetchone()
            asist_ayer = int(row_ayer['asistieron'] or 0)

            pct_hoy  = round(asist_hoy  / total * 100, 1)
            pct_ayer = round(asist_ayer / total * 100, 1)
            delta    = round(pct_hoy - pct_ayer, 1)

            return {
                'pct_hoy':           pct_hoy,
                'pct_ayer':          pct_ayer,
                'delta':             delta,
                'presentes_hoy':     asist_hoy,
                'total_trabajadores': total,
            }
    except Exception as e:
        print(f"[ERROR obtenerStatsAsistenciaHoy] {e}")
        return {'pct_hoy': 0, 'pct_ayer': 0, 'delta': 0,
                'presentes_hoy': 0, 'total_trabajadores': 0}
    finally:
        conn.close()
