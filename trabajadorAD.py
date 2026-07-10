from bd import obtenerconexion


# ── Modelo ────────────────────────────────────────────────────────────────────
class Trabajador():
    def __init__(self, nombres, apellidos, dni, email, telefono,
                 cargo, id_ruta, turno, estado,
                 id_trabajador=None):
        self.id_trabajador = id_trabajador
        self.nombres       = nombres
        self.apellidos     = apellidos
        self.dni           = dni
        self.email         = email
        self.telefono      = telefono
        self.cargo         = cargo
        self.id_ruta       = id_ruta
        self.turno         = turno
        self.estado        = estado


# ── CREATE ────────────────────────────────────────────────────────────────────
def insertarTrabajador(obj):
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            # 1) Insertar en usuarios (id_rol=2 → trabajador)
            iniciales = (obj.nombres[0] + obj.apellidos[0]).upper()
            cursor.execute("""
                INSERT INTO `usuarios`
                    (`id_rol`, `nombres`, `apellidos`, `dni`,
                     `email`, `telefono`, `password_hash`, `avatar_iniciales`)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (2, obj.nombres, obj.apellidos, obj.dni,
                  obj.email, obj.telefono, 'hash_temporal', iniciales))

            id_usuario = cursor.lastrowid

            # 2) Insertar en trabajadores
            cursor.execute("""
                INSERT INTO `trabajadores`
                    (`id_usuario`, `id_ruta`, `cargo`, `turno`,
                     `estado`, `fecha_ingreso`)
                VALUES (%s, %s, %s, %s, %s, CURDATE())
            """, (id_usuario, obj.id_ruta or None,
                  obj.cargo, obj.turno, obj.estado))

        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"[ERROR insertarTrabajador] {e}")
        return False
    finally:
        conn.close()


# ── READ ──────────────────────────────────────────────────────────────────────
def listarTrabajadores():
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    t.id_trabajador,
                    CONCAT(u.nombres, ' ', u.apellidos) AS nombre_completo,
                    u.nombres,
                    u.apellidos,
                    u.dni,
                    u.email,
                    u.telefono,
                    t.fecha_ingreso, -- (Actualizacion MARGO) Fecha de ingreso del trabajador
                    t.cargo,
                    COALESCE(r.nombre, 'Sin asignar') AS zona,
                    t.id_ruta,
                    t.turno,
                    t.estado
                FROM `trabajadores`  t
                JOIN `usuarios`      u ON u.id_usuario  = t.id_usuario
                LEFT JOIN `rutas_zonas` r ON r.id_ruta  = t.id_ruta
                ORDER BY u.apellidos, u.nombres
            """)
            return cursor.fetchall()
    except Exception as e:
        print(f"[ERROR listarTrabajadores] {e}")
        raise
    finally:
        conn.close()


def obtenerTrabajadorPorId(id_trabajador):
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    t.id_trabajador,
                    u.nombres,
                    u.apellidos,
                    u.dni,
                    u.email,
                    u.telefono,
                    t.fecha_ingreso, -- (Actualizacion MARGO) Fecha de ingreso para modal de edición
                    t.cargo,
                    t.id_ruta,
                    COALESCE(r.nombre, '') AS zona,
                    t.turno,
                    t.estado
                FROM `trabajadores`  t
                JOIN `usuarios`      u ON u.id_usuario = t.id_usuario
                LEFT JOIN `rutas_zonas` r ON r.id_ruta = t.id_ruta
                WHERE t.id_trabajador = %s
            """, (id_trabajador,))
            return cursor.fetchone()
    except Exception as e:
        print(f"[ERROR obtenerTrabajadorPorId] {e}")
        raise
    finally:
        conn.close()


# ── UPDATE ────────────────────────────────────────────────────────────────────
def actualizarTrabajador(obj):
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            # 1) Obtener id_usuario del trabajador
            cursor.execute(
                "SELECT id_usuario FROM `trabajadores` WHERE id_trabajador = %s",
                (obj.id_trabajador,)
            )
            row = cursor.fetchone()
            if not row:
                return False
            id_usuario = row['id_usuario']

            # 2) Actualizar usuarios
            cursor.execute("""
                UPDATE `usuarios`
                SET `nombres`   = %s,
                    `apellidos` = %s,
                    `dni`       = %s,
                    `email`     = %s,
                    `telefono`  = %s
                WHERE `id_usuario` = %s
            """, (obj.nombres, obj.apellidos, obj.dni,
                  obj.email, obj.telefono, id_usuario))

            # 3) Actualizar trabajadores
            cursor.execute("""
                UPDATE `trabajadores`
                SET `cargo`   = %s,
                    `id_ruta` = %s,
                    `turno`   = %s,
                    `estado`  = %s
                WHERE `id_trabajador` = %s
            """, (obj.cargo, obj.id_ruta or None,
                  obj.turno, obj.estado, obj.id_trabajador))

        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"[ERROR actualizarTrabajador] {e}")
        return False
    finally:
        conn.close()


# ── DELETE (baja lógica) ──────────────────────────────────────────────────────
def eliminarTrabajador(id_trabajador):
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                UPDATE `trabajadores`
                SET `estado`     = 'Inactivo',
                    `fecha_baja` = CURDATE()
                WHERE `id_trabajador` = %s
            """, (id_trabajador,))
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"[ERROR eliminarTrabajador] {e}")
        return False
    finally:
        conn.close()


# ── AUXILIARES ────────────────────────────────────────────────────────────────
def listarRutas():
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT `id_ruta`, `nombre` FROM `rutas_zonas` WHERE `activa` = 1 ORDER BY `nombre`"
            )
            return cursor.fetchall()
    except Exception as e:
        print(f"[ERROR listarRutas] {e}")
        raise
    finally:
        conn.close()