import pymysql.cursors

def obtenerconexion():
    try:
        connection = pymysql.connect(
            host='localhost',
            user='root',
            password='',
            database='bd_ad',
            cursorclass=pymysql.cursors.DictCursor
        )
        return connection
    except:
        raise
