# Utilise mysqlclient (MySQLdb) en priorité, avec repli automatique vers PyMySQL si absent.
try:
    import MySQLdb  # noqa: F401
except ImportError:
    try:
        import pymysql
        pymysql.install_as_MySQLdb()
    except ImportError:
        pass
