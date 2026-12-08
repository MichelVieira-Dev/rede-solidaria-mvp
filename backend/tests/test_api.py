import os
from datetime import date, timedelta

os.environ["DATABASE_URL"] = "sqlite:///./test_rede.db"
os.environ["SECRET_KEY"] = "test-secret"

from fastapi.testclient import TestClient  # noqa: E402
from backend.app.main import app, SessionLocal, ItemEstoque, Base, engine, seed  # noqa: E402

Base.metadata.create_all(engine)
with SessionLocal() as _db:
    seed(_db)

client = TestClient(app)


def login():
    r = client.post("/auth/login", json={"email": "coordenacao@rede.org", "senha": "RedeSolidaria#2026"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_login_invalido():
    r = client.post("/auth/login", json={"email": "coordenacao@rede.org", "senha": "errada"})
    assert r.status_code == 401


def test_acesso_sem_token():
    assert client.get("/familias").status_code == 401


def test_criar_familia():
    h = login()
    r = client.post("/familias", headers=h, json={"nome_responsavel": "Familia Teste", "bairro": "Centro", "composicao_familiar": 3, "prioridade": "alta"})
    assert r.status_code == 201
    assert r.json()["nome_responsavel"] == "Familia Teste"


def test_doacao_aumenta_estoque():
    h = login()
    antes = client.get("/estoque", headers=h).json()[0]
    r = client.post("/doacoes", headers=h, json={"item_id": antes["id"], "quantidade": 5, "doador": "Mercado Local"})
    assert r.status_code == 201
    assert r.json()["quantidade"] == antes["quantidade"] + 5


def test_atendimento_baixa_estoque():
    h = login()
    familia = client.get("/familias", headers=h).json()[0]
    item = client.get("/estoque", headers=h).json()[0]
    antes = item["quantidade"]
    r = client.post("/atendimentos", headers=h, json={"familia_id": familia["id"], "itens": [{"item_id": item["id"], "quantidade": 1}]})
    assert r.status_code == 201, r.text
    depois = [i for i in client.get("/estoque", headers=h).json() if i["id"] == item["id"]][0]["quantidade"]
    assert depois == antes - 1


def test_atendimento_sem_saldo():
    h = login()
    familia = client.get("/familias", headers=h).json()[0]
    item = client.get("/estoque", headers=h).json()[0]
    r = client.post("/atendimentos", headers=h, json={"familia_id": familia["id"], "itens": [{"item_id": item["id"], "quantidade": 99999}]})
    assert r.status_code == 409


def test_atendimento_item_vencido():
    h = login()
    familia = client.get("/familias", headers=h).json()[0]
    with SessionLocal() as db:
        item = ItemEstoque(nome="Item Vencido", categoria="alimento", unidade="un", quantidade=5, validade=date.today() - timedelta(days=1), lote="V01")
        db.add(item)
        db.commit()
        db.refresh(item)
    r = client.post("/atendimentos", headers=h, json={"familia_id": familia["id"], "itens": [{"item_id": item.id, "quantidade": 1}]})
    assert r.status_code == 409


def test_atendimento_familia_inexistente():
    h = login()
    item = client.get("/estoque", headers=h).json()[0]
    r = client.post("/atendimentos", headers=h, json={"familia_id": 999999, "itens": [{"item_id": item["id"], "quantidade": 1}]})
    assert r.status_code == 404


def test_resumo():
    h = login()
    r = client.get("/relatorios/resumo", headers=h)
    assert r.status_code == 200
    assert "familias_ativas" in r.json()
