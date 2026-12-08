# Rede Solidaria MVP

**Autor:** Michel Vieira

MVP de gestao de doacoes, estoque e entregas para uma associacao comunitaria. O projeto nasceu do diagnostico realizado na Experiencia Pratica 1 e foi evoluido nas experiencias seguintes.

## Problema

A associacao controla familias atendidas, doacoes, estoque e entregas em cadernos e conversas de aplicativo. Isso gera retrabalho, perda de historico, risco de desperdicio de alimentos e dificuldade de prestar contas aos doadores.

## Solucao

Aplicacao web responsiva (PWA-friendly) com API REST:

- cadastro unico de familias com prioridade e historico;
- registro de doacoes com item, quantidade, validade e doador;
- controle de estoque com baixa automatica;
- registro de entregas com validacao de saldo e validade;
- painel de alertas e resumo mensal para prestacao de contas.

## Arquitetura

- **Frontend:** HTML/CSS/JS responsivo (prototipo funcional das telas), evoluindo para Angular PWA.
- **Backend:** FastAPI + SQLAlchemy 2 + Pydantic 2.
- **Banco:** SQLite em desenvolvimento/testes; PostgreSQL em producao via `DATABASE_URL`.
- **Seguranca:** argon2 para senhas, JWT HS256, autorizacao por perfil, CORS controlado.
- **Testes:** pytest + TestClient (unitarios e de integracao).
- **CI:** GitHub Actions executa `pytest` em cada push e pull request.

## Como executar

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn backend.app.main:app --reload
```

Acesse `http://127.0.0.1:8000/docs` para a documentacao interativa. O frontend esta em `frontend/index.html`.

### Usuarios de demonstracao

- Coordenacao: `coordenacao@rede.org` / `RedeSolidaria#2026`
- Voluntario: `voluntario@rede.org` / `Voluntario#2026`

## Testes

```bash
pytest -q
```

## Endpoints principais

| Metodo | Rota | Descricao |
| --- | --- | --- |
| POST | `/auth/login` | autenticacao e token JWT |
| GET/POST | `/familias` | listar e cadastrar familias |
| GET | `/estoque` | consultar itens e saldos |
| POST | `/doacoes` | registrar entrada de doacao |
| POST | `/atendimentos` | registrar entrega e baixar estoque |
| GET | `/relatorios/resumo` | indicadores e alertas |

## Evidencias

As capturas de tela do sistema em funcionamento, do historico de commits, do Pull Request e da pipeline de CI estao em `docs/evidencias/`.
