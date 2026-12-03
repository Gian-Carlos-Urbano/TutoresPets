from pydantic import BaseModel, EmailStr, Field


class TutorEntrada(BaseModel):
    nome: str = Field(min_length=1, max_length=100)
    email: EmailStr
    telefone: str = Field(min_length=1, max_length=20)


class PetEntrada(BaseModel):
    nome: str = Field(min_length=1, max_length=100)
    especie: str = Field(min_length=1, max_length=50)
    raca: str = Field(min_length=1, max_length=80)
    idade: int = Field(ge=0)
    tutor_id: int = Field(gt=0)
