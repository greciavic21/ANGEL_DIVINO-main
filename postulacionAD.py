# postulacionAD.py
import bd

def listarPostulaciones():
    conn = bd.obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    p.id_postulacion,
                    p.estado,
                    p.carta_presentacion  AS mensaje,
                    p.puntaje,
                    p.notas_rrhh,
                    p.postulado_en,
                    u.nombres,
                    u.apellidos,
                    u.dni,
                    u.email,
                    u.telefono,
                    po.cv_url,
                    o.titulo              AS puesto
                FROM postulaciones p
                JOIN postulantes       po ON po.id_postulante = p.id_postulante
                JOIN usuarios          u  ON u.id_usuario     = po.id_usuario
                JOIN ofertas_laborales o  ON o.id_oferta      = p.id_oferta
                ORDER BY p.postulado_en DESC
            """)
            rows = cursor.fetchall()
            # Convertir datetime a string legible
            for r in rows:
                if r.get('postulado_en'):
                    r['postulado_en'] = r['postulado_en'].strftime('%d %b %Y, %I:%M %p')
            return rows
    finally:
        conn.close()

def listarPostulacionesPorUsuario(id_usuario):
    
    from bd import obtenerconexion
    conn = obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    p.id_postulacion,
                    p.estado,
                    p.notas_rrhh,
                    p.postulado_en,
                    p.actualizado_en,
                    o.id_oferta,
                    o.titulo,
                    COALESCE(r.nombre, 'Nacional / Todo origen') AS ruta
                FROM `postulaciones` p
                INNER JOIN `postulantes` po ON po.id_postulante = p.id_postulante
                INNER JOIN `ofertas_laborales` o ON o.id_oferta = p.id_oferta
                LEFT JOIN `rutas_zonas` r ON r.id_ruta = o.id_ruta
                WHERE po.id_usuario = %s
                ORDER BY p.postulado_en DESC
            """, (id_usuario,))
            return cursor.fetchall()
    except Exception as e:
        print(f"[ERROR listarPostulacionesPorUsuario] {e}")
        raise
    finally:
        conn.close()

def cambiarEstadoPostulacion(id_postulacion, nuevo_estado, notas_rrhh=''):
    estados_validos = ('Pendiente', 'En revisión', 'Entrevista', 'Aprobado', 'Rechazado', 'Retirado')
    if nuevo_estado not in estados_validos:
        return False

    conn = bd.obtenerconexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                UPDATE postulaciones
                SET estado = %s, notas_rrhh = %s
                WHERE id_postulacion = %s
            """, (nuevo_estado, notas_rrhh, id_postulacion))
        conn.commit()
        return True
    except Exception as e:
        print(f"[ERROR cambiarEstadoPostulacion] {e}")
        return False
    finally:
        conn.close()