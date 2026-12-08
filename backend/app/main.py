"""MVP Rede Solidaria - API de gestao de doacoes, estoque e entregas."""
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from typing import Annotated, List, Optional

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, create_engine, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./rede.db")
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
ALGORITHM = "HS256"
TOKEN_MINUTES = 60

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
ph = PasswordHasher()


class Base(DeclarativeBase):
    pass


class Usuario(Base):
    __tablename__ = "usuarios"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    senha_hash: Mapped[str] = mapped_column(String(255))
    perfil: Mapped[str] = mapped_column(String(30), default="voluntario")


class Familia(Base):
    __tablename__ = "familias"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome_responsavel: Mapped[str] = mapped_column(String(160), index=True)
    endereco: Mapped[str] = mapped_column(String(200), default="")
    bairro: Mapped[str] = mapped_column(String(120), default="")
    composicao_familiar: Mapped[int] = mapped_column(Integer, default=1)
    prioridade: Mapped[str] = mapped_column(String(20), default="media")
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ItemEstoque(Base):
    __tablename__ = "itens_estoque"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(160), index=True)
    categoria: Mapped[str] = mapped_column(String(40), default="alimento")
    unidade: Mapped[str] = mapped_column(String(20), default="un")
    quantidade: Mapped[float] = mapped_column(Float, default=0)
    validade: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    lote: Mapped[str] = mapped_column(String(60), default="")
    localizacao: Mapped[str] = mapped_column(String(120), default="")


class Atendimento(Base):
    __tablename__ = "atendimentos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    familia_id: Mapped[int] = mapped_column(ForeignKey("familias.id"))
    responsavel_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    data_hora: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    status: Mapped[str] = mapped_column(String(20), default="confirmado")
    observacao: Mapped[str] = mapped_column(String(400), default="")
    familia = relationship("Familia")
    responsavel = relationship("Usuario")
    movimentacoes = relationship("Movimentacao", back_populates="atendimento")


class Movimentacao(Base):
    __tablename__ = "movimentacoes_estoque"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tipo: Mapped[str] = mapped_column(String(20))
    quantidade: Mapped[float] = mapped_column(Float)
    data_hora: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    item_id: Mapped[int] = mapped_column(ForeignKey("itens_estoque.id"))
    doador: Mapped[str] = mapped_column(String(160), default="")
    atendimento_id: Mapped[Optional[int]] = mapped_column(ForeignKey("atendimentos.id"), nullable=True)
    atendimento = relationship("Atendimento", back_populates="movimentacoes")
    item = relationship("ItemEstoque")


class LoginIn(BaseModel):
    email: str
    senha: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    nome: str
    perfil: str


class FamiliaIn(BaseModel):
    nome_responsavel: str = Field(min_length=2, max_length=160)
    endereco: str = ""
    bairro: str = ""
    composicao_familiar: int = Field(default=1, ge=1, le=30)
    prioridade: str = Field(default="media", pattern="^(alta|media|baixa)$")


class FamiliaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nome_responsavel: str
    endereco: str
    bairro: str
    composicao_familiar: int
    prioridade: str
    ativo: bool


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nome: str
    categoria: str
    unidade: str
    quantidade: float
    validade: Optional[date]
    lote: str
    localizacao: str


class DoacaoIn(BaseModel):
    item_id: int
    quantidade: float = Field(gt=0)
    doador: str = ""
    validade: Optional[date] = None


class AtendimentoItemIn(BaseModel):
    item_id: int
    quantidade: float = Field(gt=0)


class AtendimentoIn(BaseModel):
    familia_id: int
    observacao: str = ""
    itens: List[AtendimentoItemIn] = Field(min_length=1)


class AtendimentoOut(BaseModel):
    id: int
    familia_id: int
    status: str
    data_hora: datetime
    itens: List[AtendimentoItemIn]


class ResumoOut(BaseModel):
    familias_ativas: int
    atendimentos_mes: int
    doacoes_mes: float
    itens_em_alerta: int
    itens_vencendo: List[ItemOut]


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


def criar_token(usuario: Usuario) -> str:
    payload = {"sub": str(usuario.id), "perfil": usuario.perfil, "exp": datetime.utcnow() + timedelta(minutes=TOKEN_MINUTES)}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def usuario_atual(token: Annotated[Optional[str], Depends(oauth2)], db: Annotated[Session, Depends(get_db)]) -> Usuario:
    if not token:
        raise HTTPException(status_code=401, detail="Nao autenticado")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload["sub"])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Token invalido")
    usuario = db.get(Usuario, user_id)
    if not usuario:
        raise HTTPException(status_code=401, detail="Usuario nao encontrado")
    return usuario


def seed(db: Session) -> None:
    if db.scalar(select(func.count()).select_from(Usuario)) > 0:
        return
    db.add_all([
        Usuario(nome="Ana Paula", email="coordenacao@rede.org", senha_hash=ph.hash("RedeSolidaria#2026"), perfil="coordenacao"),
        Usuario(nome="Carlos Lima", email="voluntario@rede.org", senha_hash=ph.hash("Voluntario#2026"), perfil="voluntario"),
        Familia(nome_responsavel="Maria Silva", endereco="Rua das Acacias, 120", bairro="Centro", composicao_familiar=4, prioridade="alta"),
        Familia(nome_responsavel="Joao Pereira", endereco="Rua do Mercado, 45", bairro="Vila Nova", composicao_familiar=3, prioridade="media"),
        Familia(nome_responsavel="Ana Costa", endereco="Travessa Sao Jose, 8", bairro="Centro", composicao_familiar=5, prioridade="alta"),
        ItemEstoque(nome="Arroz 5 kg", categoria="alimento", unidade="un", quantidade=12, validade=date(2027, 3, 31), lote="A12", localizacao="Prateleira 1"),
        ItemEstoque(nome="Leite integral 1 L", categoria="alimento", unidade="un", quantidade=24, validade=date(2026, 12, 12), lote="B07", localizacao="Geladeira"),
        ItemEstoque(nome="Cesta de higiene", categoria="higiene", unidade="un", quantidade=8, validade=None, lote="H01", localizacao="Armario 2"),
    ])
    db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
    yield


app = FastAPI(title="Rede Solidaria MVP", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/auth/login", response_model=TokenOut)
def login(dados: LoginIn, db: Annotated[Session, Depends(get_db)]):
    usuario = db.scalar(select(Usuario).where(Usuario.email == dados.email.lower()))
    if not usuario:
        raise HTTPException(status_code=401, detail="Credenciais invalidas")
    try:
        ph.verify(usuario.senha_hash, dados.senha)
    except VerifyMismatchError:
        raise HTTPException(status_code=401, detail="Credenciais invalidas")
    return TokenOut(access_token=criar_token(usuario), nome=usuario.nome, perfil=usuario.perfil)


@app.get("/familias", response_model=List[FamiliaOut])
def listar_familias(db: Annotated[Session, Depends(get_db)], _: Annotated[Usuario, Depends(usuario_atual)]):
    return db.scalars(select(Familia).where(Familia.ativo.is_(True)).order_by(Familia.nome_responsavel)).all()


@app.post("/familias", response_model=FamiliaOut, status_code=201)
def criar_familia(dados: FamiliaIn, db: Annotated[Session, Depends(get_db)], _: Annotated[Usuario, Depends(usuario_atual)]):
    familia = Familia(**dados.model_dump())
    db.add(familia)
    db.commit()
    db.refresh(familia)
    return familia


@app.get("/estoque", response_model=List[ItemOut])
def listar_estoque(db: Annotated[Session, Depends(get_db)], _: Annotated[Usuario, Depends(usuario_atual)]):
    return db.scalars(select(ItemEstoque).order_by(ItemEstoque.nome)).all()


@app.post("/doacoes", response_model=ItemOut, status_code=201)
def registrar_doacao(dados: DoacaoIn, db: Annotated[Session, Depends(get_db)], _: Annotated[Usuario, Depends(usuario_atual)]):
    item = db.get(ItemEstoque, dados.item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item nao encontrado")
    item.quantidade += dados.quantidade
    if dados.validade:
        item.validade = dados.validade
    db.add(Movimentacao(tipo="entrada", quantidade=dados.quantidade, item_id=item.id, doador=dados.doador))
    db.commit()
    db.refresh(item)
    return item


@app.post("/atendimentos", response_model=AtendimentoOut, status_code=201)
def registrar_atendimento(dados: AtendimentoIn, db: Annotated[Session, Depends(get_db)], usuario: Annotated[Usuario, Depends(usuario_atual)]):
    familia = db.get(Familia, dados.familia_id)
    if not familia or not familia.ativo:
        raise HTTPException(status_code=404, detail="Familia nao encontrada")
    atendimento = Atendimento(familia_id=familia.id, responsavel_id=usuario.id, observacao=dados.observacao)
    db.add(atendimento)
    db.flush()
    for pedido in dados.itens:
        item = db.get(ItemEstoque, pedido.item_id)
        if not item:
            db.rollback()
            raise HTTPException(status_code=404, detail=f"Item {pedido.item_id} nao encontrado")
        if item.validade and item.validade < date.today():
            db.rollback()
            raise HTTPException(status_code=409, detail=f"Item vencido: {item.nome}")
        if item.quantidade < pedido.quantidade:
            db.rollback()
            raise HTTPException(status_code=409, detail=f"Saldo insuficiente para {item.nome}")
        item.quantidade -= pedido.quantidade
        db.add(Movimentacao(tipo="saida", quantidade=pedido.quantidade, item_id=item.id, atendimento_id=atendimento.id))
    db.commit()
    db.refresh(atendimento)
    return AtendimentoOut(id=atendimento.id, familia_id=atendimento.familia_id, status=atendimento.status, data_hora=atendimento.data_hora, itens=dados.itens)


@app.get("/relatorios/resumo", response_model=ResumoOut)
def resumo(db: Annotated[Session, Depends(get_db)], _: Annotated[Usuario, Depends(usuario_atual)]):
    inicio_mes = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    familias_ativas = db.scalar(select(func.count()).select_from(Familia).where(Familia.ativo.is_(True))) or 0
    atendimentos_mes = db.scalar(select(func.count()).select_from(Atendimento).where(Atendimento.data_hora >= inicio_mes)) or 0
    doacoes_mes = db.scalar(select(func.coalesce(func.sum(Movimentacao.quantidade), 0)).where(Movimentacao.tipo == "entrada", Movimentacao.data_hora >= inicio_mes)) or 0
    itens = db.scalars(select(ItemEstoque)).all()
    vencendo = [i for i in itens if i.validade and (i.validade - date.today()).days <= 7]
    em_alerta = len([i for i in itens if i.quantidade <= 0]) + len(vencendo)
    return ResumoOut(familias_ativas=familias_ativas, atendimentos_mes=atendimentos_mes, doacoes_mes=float(doacoes_mes), itens_em_alerta=em_alerta, itens_vencendo=vencendo)
