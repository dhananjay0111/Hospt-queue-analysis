from app_mysql import DB_CONFIG
import mysql.connector
import sys

conf = {k: v for k, v in DB_CONFIG.items() if k != 'autocommit'}
print('Using DB config:', {k: conf[k] for k in ['host','user','database'] if k in conf})
try:
    conn = mysql.connector.connect(**conf)
    print('Connected:', conn.is_connected())
    cursor = conn.cursor()
    cursor.execute('SELECT DATABASE()')
    print('Current database:', cursor.fetchone())
    cursor.close()
    conn.close()
    sys.exit(0)
except Exception as e:
    print('Connection error:', type(e).__name__, e)
    sys.exit(2)
