import ollama
import re
from app.contexto import SYSTEM_PROMPT


def convertir_limit_a_top(sql: str) -> str:

    match = re.search(r"\bLIMIT\s+(\d+)", sql, re.IGNORECASE)

    if match:

        cantidad = match.group(1)

        # Eliminar LIMIT
        sql = re.sub(
            r"\bLIMIT\s+\d+",
            "",
            sql,
            flags=re.IGNORECASE
        ).strip()

        # Agregar TOP si no existe
        if not re.match(r"SELECT\s+TOP\s+\d+", sql, re.IGNORECASE):

            sql = re.sub(
                r"^SELECT\s+",
                f"SELECT TOP {cantidad} ",
                sql,
                flags=re.IGNORECASE
            )

    return sql


def limpiar_sql(texto: str) -> str:
    """
    Limpia la salida del modelo IA para extraer SQL válido.
    Minimiza cortes agresivos que pueden truncar SQL legítimo.
    """
    # Remover markdown y comillas
    texto = texto.replace("```sql", "")
    texto = texto.replace("```", "")
    texto = texto.replace("`", "")
    texto = texto.strip()

    # Extraer el SQL (debe empezar con SELECT)
    match = re.search(r"SELECT[\s\S]*", texto, re.IGNORECASE)

    if match:
        sql = match.group(0).strip()
    else:
        sql = texto.strip()

    # NUEVO: Cortar en palabras clave que indican fin del SQL
    palabras_clave_fin = [
        r"\nPregunta:",
        r"\nExplicación:",
        r"\nNota:",
        r"\nObservación:",
        r"\nComentario:",
        r"\nDescripción:",
    ]

    for palabra_clave in palabras_clave_fin:
        match_fin = re.search(palabra_clave, sql, re.IGNORECASE)
        if match_fin:
            sql = sql[:match_fin.start()].strip()
            break

    # Solo cortar en comentarios SQL
    if "--" in sql:
        lineas = sql.split("\n")
        sql_valido = []
        for linea in lineas:
            if "--" in linea:
                sql_valido.append(linea.split("--")[0].strip())
                break
            sql_valido.append(linea)
        sql = "\n".join(sql_valido).strip()

    # Buscar segundo SELECT (error frecuente del modelo)
    segundo_select = re.search(r"\n\s*SELECT\s+", sql, re.IGNORECASE)
    if segundo_select:
        sql = sql[:segundo_select.start()].strip()

    # Cortar en punto y coma (fin de consulta)
    if ";" in sql:
        sql = sql.split(";")[0].strip()

    # Convertir LIMIT a TOP para SQL Server
    sql = convertir_limit_a_top(sql)

    return sql.strip()

def generar_sql(pregunta: str):

    prompt = f"""
{SYSTEM_PROMPT}

IMPORTANTE:
- SQL Server NO usa LIMIT.
- Usa SELECT TOP N.
- No inventes tablas.
- No inventes columnas.
- Usa únicamente las relaciones dadas.
- Devuelve únicamente SQL válido.
- La respuesta debe iniciar con SELECT.

Pregunta:
{pregunta}
"""

    # Al hacer la llamada con Ollama
    response = ollama.chat(
        model="starcoder2:7b",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        options={
            "temperature": 0.1,  # Bajo pero no cero
            "top_p": 0.5,  # Menos restrictivo
            "num_predict": 1500,  # Más tokens para consultas complejas
            "top_k": 40,  # Mejor variedad controlada
        }
    )

    texto = response["message"]["content"]

    sql_limpio = limpiar_sql(texto)

    return sql_limpio


def corregir_sql(pregunta: str, sql_incorrecto: str, error: str):

    prompt = f"""
{SYSTEM_PROMPT}

La consulta SQL anterior falló.

Pregunta original:
{pregunta}

SQL incorrecto:
{sql_incorrecto}

Error de SQL Server:
{error}

Corrige la consulta usando únicamente el esquema disponible.

REGLAS:
- SQL Server NO usa LIMIT.
- Usa SELECT TOP N.
- No inventes tablas.
- No inventes columnas.
- Usa únicamente relaciones reales.
- Devuelve únicamente SQL válido.
- La respuesta debe iniciar con SELECT.
- No expliques nada.

Devuelve únicamente el SQL corregido.
"""

    response = ollama.chat(
        model="starcoder2:7b",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        options={
            "temperature": 0.1,  # Bajo pero no cero
            "top_p": 0.5,  # Menos restrictivo
            "num_predict": 1500,  # Más tokens para consultas complejas
            "top_k": 40,  # Mejor variedad controlada
        }
    )

    texto = response["message"]["content"]

    sql_limpio = limpiar_sql(texto)

    return sql_limpio