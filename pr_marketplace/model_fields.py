from django.db import models


class MySQLFloatField(models.FloatField):
    def db_type(self, connection):
        if connection.vendor == "mysql":
            return "float"
        return super().db_type(connection)


class MySQLDoubleField(models.FloatField):
    def db_type(self, connection):
        if connection.vendor == "mysql":
            return "double"
        return super().db_type(connection)


class MySQLEnumField(models.CharField):
    def db_type(self, connection):
        if connection.vendor == "mysql":
            values = ", ".join(
                "'{}'".format(value.replace("'", "''"))
                for value, _label in self.choices
            )
            return f"enum({values})"
        return super().db_type(connection)


class MySQLTinyIntField(models.IntegerField):
    def db_type(self, connection):
        if connection.vendor == "mysql":
            return "tinyint"
        return super().db_type(connection)
