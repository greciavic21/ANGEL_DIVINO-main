from bd import obtenerconexion

# ── Modelo ────────────────────────────────────────────────────────────────────
class OfertaLaboral():
    def __init__(self, id_departamento, id_ruta, creado_por, titulo, descripcion,
                 requisitos, beneficios, tipo_jornada, vacantes, fecha_limite,
                 estado, id_oferta=None):
        self.id_oferta        = id_oferta
        self.id_departamento  = id_departamento
        self.id_ruta          = id_ruta
        self.creado_por       = creado_por  # id_usuario del gerente RRHH
        self.titulo           = titulo
        self.descripcion      = descripcion
        self.requisitos       = requisitos
        self.beneficios       = beneficios
        self.tipo_jornada     = tipo_jornada
        self.vacantes         = vacantes
        self.fecha_limite     = fecha_limite
        self.estado           = estado


# ── CREATE ────────────────────────────────────────────────────────────────────
def insertarOfertaLaboral(obj):
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            # Construimos la base de la query mapeando las columnas relacionales
            sql = """
                INSERT INTO `ofertas_laborales`
                    (`id_departamento`, `id_ruta`, `creado_por`, `titulo`, 
                     `descripcion`, `requisitos`, `beneficios`, `tipo_jornada`, 
                     `vacantes`, `fecha_limite`, `estado`, `publicada_en`)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 
            """
            
            # Inyectamos de forma dinámica la función NOW() de MySQL o pasamos NULL
            if obj.estado == 'Publicada':
                sql += " NOW()) "
            else:
                sql += " NULL) "

            # Pasamos exactamente los 11 parámetros que corresponden a los marcadores %s
            cursor.execute(sql, (
                obj.id_departamento or None,
                obj.id_ruta or None,
                obj.creado_por,
                obj.titulo,
                obj.descripcion,
                obj.requisitos or None,
                obj.beneficios or None,
                obj.tipo_jornada,
                obj.vacantes,
                obj.fecha_limite,
                obj.estado
            ))
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"[ERROR insertarOfertaLaboral] {e}")
        return False
    finally:
        conn.close()


# ── READ ──────────────────────────────────────────────────────────────────────
def listarOfertasLaborales():
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            # Consulta protegida con LEFT JOINs para evitar que la pantalla quede vacía
            cursor.execute("""
                SELECT
                    o.id_oferta,
                    o.id_departamento,
                    o.id_ruta,
                    o.titulo,
                    o.descripcion,
                    o.requisitos,
                    o.beneficios,
                    o.tipo_jornada,
                    o.vacantes,
                    o.fecha_limite,
                    o.estado,
                    COALESCE(d.nombre, 'Sin asignar') AS departamento,
                    COALESCE(r.nombre, 'Nacional / Todo origen') AS ruta,
                    CONCAT(COALESCE(u.nombres, 'Admin'), ' ', COALESCE(u.apellidos, 'RRHH')) AS creador
                FROM `ofertas_laborales` o
                LEFT JOIN `departamentos` d ON d.id_departamento = o.id_departamento
                LEFT JOIN `rutas_zonas`   r ON r.id_ruta         = o.id_ruta
                LEFT JOIN `usuarios`      u ON u.id_usuario      = o.creado_por
                ORDER BY o.creado_en DESC
            """)
            return cursor.fetchall()
    except Exception as e:
        print(f"[ERROR listarOfertasLaborales] {e}")
        raise
    finally:
        conn.close()


def obtenerOfertaLaboralPorId(id_oferta):
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    id_oferta,
                    id_departamento,
                    id_ruta,
                    creado_por,
                    titulo,
                    descripcion,
                    requisitos,
                    beneficios,
                    tipo_jornada,
                    vacantes,
                    fecha_limite,
                    estado
                FROM `ofertas_laborales`
                WHERE id_oferta = %s
            """, (id_oferta,))
            return cursor.fetchone()
    except Exception as e:
        print(f"[ERROR obtenerOfertaLaboralPorId] {e}")
        raise
    finally:
        conn.close()


# ── UPDATE ────────────────────────────────────────────────────────────────────
def actualizarOfertaLaboral(obj):
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            # Primero validamos si el estado cambia a 'Publicada' para asignar la fecha
            cursor.execute("SELECT estado FROM `ofertas_laborales` WHERE id_oferta = %s", (obj.id_oferta,))
            row = cursor.fetchone()
            estado_anterior = row['estado'] if row else 'Borrador'

            # Construimos la query base de actualización
            sql = """
                UPDATE `ofertas_laborales`
                SET `id_departamento` = %s,
                    `id_ruta`         = %s,
                    `titulo`          = %s,
                    `descripcion`     = %s,
                    `requisitos`      = %s,
                    `beneficios`      = %s,
                    `tipo_jornada`    = %s,
                    `vacantes`        = %s,
                    `fecha_limite`    = %s,
                    `estado`          = %s
            """
            
            params = [
                obj.id_departamento or None,
                obj.id_ruta or None,
                obj.titulo,
                obj.descripcion,
                obj.requisitos or None,
                obj.beneficios or None,
                obj.tipo_jornada,
                obj.vacantes,
                obj.fecha_limite,
                obj.estado
            ]

            # Si pasa a publicada por primera vez, actualizamos el timestamp 'publicada_en'
            if estado_anterior != 'Publicada' and obj.estado == 'Publicada':
                sql += ", `publicada_en` = NOW() "
            
            sql += " WHERE `id_oferta` = %s "
            params.append(obj.id_oferta)

            cursor.execute(sql, tuple(params))

        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"[ERROR actualizarOfertaLaboral] {e}")
        return False
    finally:
        conn.close()


# ── DELETE (Baja Lógica) ──────────────────────────────────────────────────────
def eliminarOfertaLaboral(id_oferta):
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            # Primero eliminamos postulaciones relacionadas para respetar FK
            cursor.execute("""
                DELETE FROM `postulaciones`
                WHERE `id_oferta` = %s
            """, (id_oferta,))
            # Luego eliminamos la oferta definitivamente
            cursor.execute("""
                DELETE FROM `ofertas_laborales`
                WHERE `id_oferta` = %s
            """, (id_oferta,))
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"[ERROR eliminarOfertaLaboral] {e}")
        return False
    finally:
        conn.close()


# ── AUXILIARES MAESTROS ───────────────────────────────────────────────────────
def listarDepartamentos():
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT `id_departamento`, `nombre` FROM `departamentos` ORDER BY `nombre`"
            )
            return cursor.fetchall()
    except Exception as e:
        print(f"[ERROR listarDepartamentos] {e}")
        raise
    finally:
        conn.close()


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

# ── NUEVO MODELO PARA POSTULANTES ──
class Postulante():
    def __init__(self, id_usuario, cv_url, id_postulante=None):
        self.id_postulante = id_postulante
        self.id_usuario = id_usuario
        self.cv_url = cv_url

# ── FUNCTION CREATE: guardarPostulacion (Lógica limpia para el Modelo) ──
def guardarPostulacion(obj_postulante, id_oferta, carta):
    from bd import obtenerconexion
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            # A. Insertar o actualizar en la tabla 'postulantes'
            cursor.execute("""
                INSERT INTO `postulantes` (`id_usuario`, `cv_url`, `registrado_en`)
                VALUES (%s, %s, NOW())
                ON DUPLICATE KEY UPDATE `cv_url` = VALUES(`cv_url`)
            """, (obj_postulante.id_usuario, obj_postulante.cv_url))
            
            # B. Recuperar el id_postulante generado
            cursor.execute("SELECT `id_postulante` FROM `postulantes` WHERE `id_usuario` = %s", (obj_postulante.id_usuario,))
            res = cursor.fetchone()
            id_postulante = res['id_postulante'] if isinstance(res, dict) else res[0]

            # C. Inserción definitiva en la tabla relacional 'postulaciones'
            sql = """
                INSERT INTO `postulaciones` 
                (`id_postulante`, `id_oferta`, `carta_presentacion`, `estado`, `postulado_en`)
                VALUES (%s, %s, %s, 'Pendiente', NOW())
                ON DUPLICATE KEY UPDATE `carta_presentacion` = VALUES(`carta_presentacion`), `estado` = 'Pendiente', `postulado_en` = NOW()
            """
            cursor.execute(sql, (id_postulante, int(id_oferta), carta.strip() if carta else None))
            
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"[ERROR guardarPostulacion] {e}")
        raise  # Volvemos a lanzar el error para que el main lo reciba y use el abort(500)
    finally:
        conn.close()
