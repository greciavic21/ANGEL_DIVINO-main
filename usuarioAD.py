import json
import math
from bd import obtenerconexion


class Usuario():
    def __init__(self, id_usuario, id_rol, nombres, apellidos, email,
                 telefono, avatar_iniciales, rol):
        self.id_usuario       = id_usuario
        self.id_rol           = id_rol
        self.nombres          = nombres
        self.apellidos        = apellidos
        self.email            = email
        self.telefono         = telefono
        self.avatar_iniciales = avatar_iniciales
        self.rol              = rol


def autenticarUsuario(email, password):
    try:
        conexion = obtenerconexion()
        cursor   = conexion.cursor()
        cursor.execute("""
            SELECT u.id_usuario, u.id_rol, u.nombres, u.apellidos, u.email,
                   u.telefono, u.avatar_iniciales, u.activo, r.nombre AS rol
            FROM usuarios u
            INNER JOIN roles r ON u.id_rol = r.id_rol
            WHERE LOWER(u.email) = %s
              AND u.password_hash = %s
              AND u.activo = 1
            LIMIT 1
        """, (email, password))
        resultado = cursor.fetchone()
        cursor.close()
        conexion.close()
        return resultado
    except:
        return None


def autenticarPorRostro(descriptor_entrada):
    # Compara el descriptor recibido contra todos los registrados en BD.
    # Retorna el usuario más cercano si la distancia euclídea está bajo el umbral,
    # o None si no hay coincidencia.
    UMBRAL = 0.45
    try:
        conexion = obtenerconexion()
        cursor   = conexion.cursor()
        cursor.execute("""
            SELECT u.id_usuario, u.id_rol, u.nombres, u.apellidos, u.email,
                   u.telefono, u.avatar_iniciales, u.face_descriptor, r.nombre AS rol
            FROM usuarios u
            INNER JOIN roles r ON u.id_rol = r.id_rol
            WHERE u.activo = 1 AND u.face_descriptor IS NOT NULL
        """)
        usuarios = cursor.fetchall()
        cursor.close()
        conexion.close()
        mejor      = None
        mejor_dist = float('inf')
        for u in usuarios:
            try:
                desc_bd = json.loads(u['face_descriptor'])
                dist    = math.sqrt(sum((a - b) ** 2 for a, b in zip(descriptor_entrada, desc_bd)))
                if dist < mejor_dist:
                    mejor_dist = dist
                    mejor      = u
            except:
                continue
        if mejor and mejor_dist <= UMBRAL:
            return mejor, mejor_dist
        return None, mejor_dist
    except:
        return None, float('inf')


def registrarDescriptorFacial(id_usuario, descriptor):
    try:
        conexion = obtenerconexion()
        cursor   = conexion.cursor()
        cursor.execute(
            'UPDATE usuarios SET face_descriptor = %s WHERE id_usuario = %s',
            (json.dumps(descriptor), id_usuario)
        )
        conexion.commit()
        cursor.close()
        conexion.close()
        return True
    except:
        return False


def obtenerEstadoFacial(id_usuario):
    try:
        conexion = obtenerconexion()
        cursor   = conexion.cursor()
        cursor.execute(
            'SELECT face_descriptor FROM usuarios WHERE id_usuario = %s',
            (id_usuario,)
        )
        fila = cursor.fetchone()
        cursor.close()
        conexion.close()
        return bool(fila and fila['face_descriptor'])
    except:
        return False


def actualizarPerfil(id_usuario, nombres, apellidos, email, telefono):
    try:
        conexion = obtenerconexion()
        cursor   = conexion.cursor()
        cursor.execute(
            'UPDATE usuarios SET nombres=%s, apellidos=%s, email=%s, telefono=%s WHERE id_usuario=%s',
            (nombres, apellidos, email, telefono or None, id_usuario)
        )
        conexion.commit()
        cursor.close()
        conexion.close()
        return True
    except:
        return False