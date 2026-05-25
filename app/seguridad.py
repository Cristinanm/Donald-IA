import re

def validar_sql_seguro(sql: str):
    sql_upper = sql.strip().upper()

    palabras_prohibidas = [
        "INSERT", "UPDATE", "DELETE", "DROP", "ALTER",
        "TRUNCATE", "EXEC", "MERGE", "CREATE"
    ]

    if not sql_upper.startswith("SELECT"):
        return False, "La consulta no inicia con SELECT"

    for palabra in palabras_prohibidas:
        patron = rf"\b{palabra}\b"

        if re.search(patron, sql_upper):
            return False, f"Se detectó operación prohibida: {palabra}"

    return True, "Consulta segura"