import logging

from fastapi import FastAPI, HTTPException, Path, Request, Response
from fastapi.responses import JSONResponse
from mysql.connector import Error as MySQLError

from database import executar_sql
from schemas import PetEntrada, TutorEntrada

app = FastAPI(title="API de Tutores e Pets")


@app.exception_handler(MySQLError)
def erro_de_banco(request: Request, exc: MySQLError):
    logging.getLogger("uvicorn.error").error("Erro no MySQL: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Não foi possível acessar o banco de dados."},
    )


def representar_tutor(tutor):
    return {
        "id": tutor["id"],
        "nome": tutor["nome"],
        "email": tutor["email"],
        "telefone": tutor["telefone"],
    }


def representar_pet(pet):
    return {
        "id": pet["id"],
        "nome": pet["nome"],
        "especie": pet["especie"],
        "raca": pet["raca"],
        "idade": pet["idade"],
        "tutor_id": pet["tutor_id"],
    }


@app.get("/tutores")
def listar_tutores():
    sql = "SELECT id, nome, email, telefone FROM tutores ORDER BY id"
    tutores = executar_sql(sql)
    return {
        "dados": [representar_tutor(tutor) for tutor in tutores],
        "sintaxesql": {"sql": sql, "parametros": []},
    }


@app.get("/pets")
def listar_pets():
    sql = "SELECT id, nome, especie, raca, idade, tutor_id FROM pets ORDER BY id"
    pets = executar_sql(sql)
    return {
        "dados": [representar_pet(pet) for pet in pets],
        "sintaxesql": {"sql": sql, "parametros": []},
    }


@app.get("/tutores/{tutor_id}")
def consultar_tutor(tutor_id: int = Path(gt=0)):
    sql = "SELECT id, nome, email, telefone FROM tutores WHERE id = %s"
    parametros = (tutor_id,)
    tutores = executar_sql(sql, parametros)
    if not tutores:
        raise HTTPException(status_code=404, detail="Tutor não encontrado")
    return {
        "dados": representar_tutor(tutores[0]),
        "sintaxesql": {"sql": sql, "parametros": list(parametros)},
    }


@app.get("/pets/{pet_id}")
def consultar_pet(pet_id: int = Path(gt=0)):
    sql = "SELECT id, nome, especie, raca, idade, tutor_id FROM pets WHERE id = %s"
    parametros = (pet_id,)
    pets = executar_sql(sql, parametros)
    if not pets:
        raise HTTPException(status_code=404, detail="Pet não encontrado")
    return {
        "dados": representar_pet(pets[0]),
        "sintaxesql": {"sql": sql, "parametros": list(parametros)},
    }


@app.post("/tutores", status_code=201)
def criar_tutor(tutor: TutorEntrada, response: Response):
    sql = "INSERT INTO tutores (nome, email, telefone) VALUES (%s, %s, %s)"
    parametros = (tutor.nome, tutor.email, tutor.telefone)
    resultado = executar_sql(sql, parametros, escrita=True)
    tutor_id = resultado["id_gerado"]
    response.headers["Location"] = f"/tutores/{tutor_id}"
    return {
        "dados": {"id": tutor_id, **tutor.model_dump()},
        "sintaxesql": {"sql": sql, "parametros": list(parametros)},
    }


@app.post("/pets", status_code=201)
def criar_pet(pet: PetEntrada, response: Response):
    tutores = executar_sql(
        "SELECT id FROM tutores WHERE id = %s",
        (pet.tutor_id,),
    )
    if not tutores:
        raise HTTPException(status_code=400, detail="Tutor informado não existe")

    sql = """
        INSERT INTO pets (nome, especie, raca, idade, tutor_id)
        VALUES (%s, %s, %s, %s, %s)
    """.strip()
    parametros = (pet.nome, pet.especie, pet.raca, pet.idade, pet.tutor_id)
    resultado = executar_sql(sql, parametros, escrita=True)
    pet_id = resultado["id_gerado"]
    response.headers["Location"] = f"/pets/{pet_id}"
    return {
        "dados": {"id": pet_id, **pet.model_dump()},
        "sintaxesql": {"sql": sql, "parametros": list(parametros)},
    }


@app.put("/tutores/{tutor_id}")
def atualiza_tutor(tutor_id: int, tutor: TutorEntrada):
    existentes = executar_sql(
        "SELECT id FROM tutores WHERE id = %s",
        (tutor_id,),
    )
    if not existentes:
        raise HTTPException(status_code=404, detail="Tutor não encontrado")

    sql = "UPDATE tutores SET nome = %s, email = %s, telefone = %s WHERE id = %s"
    parametros = (tutor.nome, tutor.email, tutor.telefone, tutor_id)
    executar_sql(sql, parametros, escrita=True)

    atualizados = executar_sql(
        "SELECT id, nome, email, telefone FROM tutores WHERE id = %s",
        (tutor_id,),
    )
    return {
        "dados": representar_tutor(atualizados[0]),
        "sintaxesql": {"sql": sql, "parametros": list(parametros)},
    }


@app.put("/pets/{pet_id}")
def atualiza_pet(pet_id: int, pet: PetEntrada):
    existentes = executar_sql(
        "SELECT id FROM pets WHERE id = %s",
        (pet_id,),
    )
    if not existentes:
        raise HTTPException(status_code=404, detail="Pet não encontrado")

    tutores = executar_sql(
        "SELECT id FROM tutores WHERE id = %s",
        (pet.tutor_id,),
    )
    if not tutores:
        raise HTTPException(status_code=400, detail="Tutor informado não existe")

    sql = """
        UPDATE pets
        SET nome = %s, especie = %s, raca = %s, idade = %s, tutor_id = %s
        WHERE id = %s
    """.strip()
    parametros = (pet.nome, pet.especie, pet.raca, pet.idade, pet.tutor_id, pet_id)
    executar_sql(sql, parametros, escrita=True)

    atualizados = executar_sql(
        "SELECT id, nome, especie, raca, idade, tutor_id FROM pets WHERE id = %s",
        (pet_id,),
    )
    return {
        "dados": representar_pet(atualizados[0]),
        "sintaxesql": {"sql": sql, "parametros": list(parametros)},
    }


@app.delete("/tutores/{tutor_id}")
def exclui_tutor(tutor_id: int = Path(gt=0)):
    pets = executar_sql(
        "SELECT id FROM pets WHERE tutor_id = %s LIMIT 1",
        (tutor_id,),
    )
    if pets:
        raise HTTPException(
            status_code=409,
            detail="Não é possível excluir o tutor porque existem pets vinculados",
        )

    sql = "DELETE FROM tutores WHERE id = %s"
    resultado = executar_sql(sql, (tutor_id,), escrita=True)
    if resultado["linhas_afetadas"] == 0:
        raise HTTPException(status_code=404, detail="Tutor não encontrado")
    return {
        "dados": {"id": tutor_id, "mensagem": "Tutor excluído"},
        "sintaxesql": {"sql": sql, "parametros": [tutor_id]},
    }


@app.delete("/pets/{pet_id}")
def exclui_pet(pet_id: int = Path(gt=0)):
    sql = "DELETE FROM pets WHERE id = %s"
    resultado = executar_sql(sql, (pet_id,), escrita=True)
    if resultado["linhas_afetadas"] == 0:
        raise HTTPException(status_code=404, detail="Pet não encontrado")
    return {
        "dados": {"id": pet_id, "mensagem": "Pet excluído"},
        "sintaxesql": {"sql": sql, "parametros": [pet_id]},
    }