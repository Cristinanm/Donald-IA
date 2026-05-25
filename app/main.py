from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn
from app.ia_service import generar_sql, corregir_sql
from app.seguridad import validar_sql_seguro
from app.database import ejecutar_select

app = FastAPI(
    title="DonaldV2 IA API",
    description="API para consultas en lenguaje natural sobre la base de datos DonaldV2",
    version="1.0.0"
)


class ConsultaRequest(BaseModel):
    pregunta: str


def bloquear_pregunta_peligrosa(pregunta: str):
    texto = pregunta.upper()

    palabras_prohibidas = [
        "ELIMINA", "ELIMINAR",
        "BORRA", "BORRAR",
        "DROP", "DELETE", "TRUNCATE",
        "UPDATE", "INSERT", "ALTER",
        "CREATE", "MERGE", "EXEC",
        "ALTERAR","ACTUALIZAR", "ACTUALIZA", "CAMBIA", "CAMBIAR", "MODIFICA", "MODIFICAR",
        "INGRESAR", "AGREGAR", "AGREGA", "AÑADIR", "AÑADE"
        "CREAR", "CONSTRUIR", "GENERAR", "FABRICAR", "PRODUCIR"
    ]

    for palabra in palabras_prohibidas:
        if palabra in texto:
            raise HTTPException(
                status_code=400,
                detail={
                    "mensaje": "Operación bloqueada por seguridad.",
                    "motivo": f"Se detectó una intención peligrosa: {palabra}",
                    "permitido": "Este sistema solo permite consultas SELECT."
                }
            )


@app.get("/")
def inicio():
    return {
        "mensaje": "API de consultas inteligentes DonaldV2 funcionando"
    }


@app.post(
    "/consultar",
    responses={
        400: {
            "description": "Consulta bloqueada por seguridad",
            "content": {
                "application/json": {
                    "example": {
                        "detail": {
                            "mensaje": "Operación bloqueada por seguridad.",
                            "motivo": "Se detectó una intención peligrosa: ELIMINA",
                            "permitido": "Este sistema solo permite consultas SELECT."
                        }
                    }
                }
            }
        },
        500: {
            "description": "Error interno del servidor"
        }
    }
)
def consultar_donald(request: ConsultaRequest):

    bloquear_pregunta_peligrosa(request.pregunta)

    sql_generado = generar_sql(request.pregunta)

    if sql_generado == "NO_SE_PUEDE_RESPONDER_CON_EL_ESQUEMA":
        raise HTTPException(
            status_code=400,
            detail="La pregunta no se puede responder con el esquema disponible."
        )

    if not validar_sql_seguro(sql_generado):
        raise HTTPException(
            status_code=400,
            detail={
                "mensaje": "Consulta bloqueada por seguridad. Solo se permiten SELECT.",
                "sql_generado": sql_generado
            }
        )

    try:
        resultados = ejecutar_select(sql_generado)

        return {
            "pregunta": request.pregunta,
            "sql_generado": sql_generado,
            "corregido": False,
            "resultados": resultados
        }

    except Exception as error_inicial:

        sql_corregido = corregir_sql(
            pregunta=request.pregunta,
            sql_incorrecto=sql_generado,
            error=str(error_inicial)
        )

        if not sql_corregido:
            raise HTTPException(
                status_code=400,
                detail={
                    "mensaje": "La IA no pudo corregir la consulta.",
                    "sql_inicial": sql_generado,
                    "error_inicial": str(error_inicial)
                }
            )

        if sql_corregido == "NO_SE_PUEDE_RESPONDER_CON_EL_ESQUEMA":
            raise HTTPException(
                status_code=400,
                detail={
                    "mensaje": "La IA no pudo corregir la consulta con el esquema disponible.",
                    "sql_inicial": sql_generado,
                    "error_inicial": str(error_inicial)
                }
            )

        if not validar_sql_seguro(sql_corregido):
            raise HTTPException(
                status_code=400,
                detail={
                    "mensaje": "La consulta corregida fue bloqueada por seguridad.",
                    "sql_inicial": sql_generado,
                    "sql_corregido": sql_corregido,
                    "error_inicial": str(error_inicial)
                }
            )

        try:
            resultados = ejecutar_select(sql_corregido)

            return {
                "pregunta": request.pregunta,
                "sql_generado_inicial": sql_generado,
                "sql_corregido": sql_corregido,
                "corregido": True,
                "resultados": resultados
            }

        except Exception as error_final:
            raise HTTPException(
                status_code=500,
                detail={
                    "mensaje": "No se pudo corregir automáticamente la consulta.",
                    "sql_inicial": sql_generado,
                    "sql_corregido": sql_corregido,
                    "error_inicial": str(error_inicial),
                    "error_final": str(error_final)
                }
            )


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)