import mysql.connector

# Credenciales de conexión a tu MySQL Workbench
DB_CONFIG = {
    "host": "localhost",
    "user": "root",  # Tu usuario de MySQL
    "password": "12345",  # Tu contraseña de MySQL Workbench
    "database": "devblog_db",
    "port": 3306,
}


def get_db():
    """Crea y retorna una conexión activa a MySQL."""
    return mysql.connector.connect(**DB_CONFIG)


def init_db():
    """Prueba de salud al iniciar la API para validar que MySQL esté encendido."""
    try:
        conn = get_db()
        if conn.is_connected():
            print("Conexión exitosa a MySQL Workbench")
        conn.close()
    except mysql.connector.Error as err:
        print(f"Error de conexión con MySQL Workbench: {err}")