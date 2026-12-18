import pymysql
pymysql.install_as_MySQLdb()

from django.db.backends.mysql import base as mysql_base

_original_get_database_version = mysql_base.DatabaseWrapper.get_database_version

def _patched_get_database_version(self):
    return (8, 0, 36)

mysql_base.DatabaseWrapper.get_database_version = _patched_get_database_version
mysql_base.DatabaseWrapper.mysql_version = property(_patched_get_database_version)
