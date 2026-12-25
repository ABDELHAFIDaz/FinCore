import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import app
from app.users.models import Role, RoleName, User

PASSWORD = "password123"


@pytest.fixture
def client():
    """The API on a fresh in-memory SQLite database, with the roles and one admin."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    with Session() as db:
        roles = {name: Role(name=name) for name in RoleName}
        db.add_all(roles.values())
        db.add(User(
            first_name="System", last_name="Admin", email="admin@test.com",
            role=roles[RoleName.ADMIN], password_hash=hash_password(PASSWORD),
        ))
        db.commit()

    def override_get_db():
        with Session() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
    engine.dispose()


def login(client, email, password=PASSWORD):
    return client.post("/auth/login", json={"email": email, "password": password})


def headers(client, email):
    return {"Authorization": f"Bearer {login(client, email).json()['access_token']}"}


def create_user(client, admin, email, role):
    body = {"first_name": "A", "last_name": "B", "email": email, "role": role, "password": PASSWORD}
    response = client.post("/users", json=body, headers=admin)
    assert response.status_code == 201
    return response.json()["id"]


@pytest.fixture
def bank(client):
    """A manager, two clients, and a checking account for the first client."""
    admin = headers(client, "admin@test.com")
    manager_id = create_user(client, admin, "manager@test.com", "MANAGER")
    client_id = create_user(client, admin, "one@test.com", "CLIENT")
    create_user(client, admin, "two@test.com", "CLIENT")
    client.put(f"/assignments/{client_id}", json={"manager_id": manager_id}, headers=admin)
    account = client.post(
        "/accounts",
        json={"client_id": client_id, "type": "CHECKING"},
        headers=headers(client, "manager@test.com"),
    ).json()
    return {
        "admin": admin,
        "one": headers(client, "one@test.com"),
        "two": headers(client, "two@test.com"),
        "client_id": client_id,
        "account_id": account["id"],
    }


def code(response):
    return response.json()["error"]["code"]


def test_login_and_refresh(client):
    tokens = login(client, "admin@test.com").json()

    response = client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})

    assert response.status_code == 200
    assert "access_token" in response.json()


def test_wrong_password(client):
    response = login(client, "admin@test.com", "wrong-password")

    assert response.status_code == 401
    assert code(response) == "INVALID_CREDENTIALS"


@pytest.mark.parametrize(
    "sent, expected",
    [({}, "UNAUTHENTICATED"), ({"Authorization": "Bearer abc"}, "INVALID_TOKEN")],
)
def test_protected_route_needs_valid_token(client, sent, expected):
    response = client.get("/users/me", headers=sent)

    assert response.status_code == 401
    assert code(response) == expected


def test_client_cannot_list_users(client, bank):
    response = client.get("/users", headers=bank["one"])

    assert response.status_code == 403
    assert code(response) == "INSUFFICIENT_PERMISSIONS"


def test_deposit_and_withdrawal(client, bank):
    account_id = bank["account_id"]
    money = lambda amount: {"account_id": account_id, "amount": amount}

    deposit = client.post("/transactions/deposits", json=money("500"), headers=bank["one"])
    withdrawal = client.post("/transactions/withdrawals", json=money("200"), headers=bank["one"])
    too_much = client.post("/transactions/withdrawals", json=money("400"), headers=bank["one"])

    assert deposit.status_code == withdrawal.status_code == 201
    assert code(too_much) == "INSUFFICIENT_FUNDS"
    balance = client.get(f"/accounts/{account_id}", headers=bank["one"]).json()["balance"]
    assert balance == "300.00"


def test_client_sees_only_own_data(client, bank):
    client.post(
        "/transactions/deposits",
        json={"account_id": bank["account_id"], "amount": "10"},
        headers=bank["one"],
    )

    account = client.get(f"/accounts/{bank['account_id']}", headers=bank["two"])
    history = client.get("/transactions", headers=bank["two"])

    assert account.status_code == 403
    assert history.json()["total"] == 0


def test_blocked_user(client, bank):
    client.post(f"/users/{bank['client_id']}/block", headers=bank["admin"])

    response = client.get("/users/me", headers=bank["one"])

    assert response.status_code == 403
    assert code(response) == "USER_BLOCKED"


def test_transfer_and_history(client, bank):
    savings = client.post(
        "/accounts",
        json={"client_id": bank["client_id"], "type": "SAVINGS"},
        headers=headers(client, "manager@test.com"),
    ).json()["id"]
    checking = bank["account_id"]
    client.post(
        "/transactions/deposits",
        json={"account_id": checking, "amount": "100"},
        headers=bank["one"],
    )

    transfer = client.post(
        "/transactions/transfers",
        json={"source_account_id": checking, "destination_account_id": savings, "amount": "40"},
        headers=bank["one"],
    )
    history = client.get(f"/transactions?account_id={savings}", headers=bank["one"])

    assert transfer.status_code == 201
    assert history.json()["total"] == 1


def test_assistant_requires_login(client):
    response = client.post("/assistant/ask", json={"question": "What is a loan?"})

    assert response.status_code == 401
