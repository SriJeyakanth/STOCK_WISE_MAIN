import pytest
from app import create_app, db
from app.models import Product, StockMovement

@pytest.fixture()
def app():
    class TestConfig:
        TESTING = True
        SECRET_KEY = "test"
        SQLALCHEMY_DATABASE_URI = "sqlite://"
        SQLALCHEMY_TRACK_MODIFICATIONS = False
    app = create_app(TestConfig)
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture()
def client(app):
    return app.test_client()

def test_dashboard_loads(client):
    response = client.get("/")
    assert response.status_code == 200

def test_product_creation_records_opening_stock(client, app):
    response = client.post("/products/add", data={
        "sku": "SKU-1", "name": "Notebook", "unit_price": "45.50",
        "quantity": "12", "reorder_level": "3"
    }, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        product = Product.query.filter_by(sku="SKU-1").one()
        assert product.quantity == 12
        movement = StockMovement.query.filter_by(product_id=product.id).one()
        assert movement.movement_type == "OPENING"
        assert movement.quantity_change == 12

def test_duplicate_sku_is_rejected(client, app):
    client.post("/products/add", data={"sku":"DUP","name":"A","unit_price":"1","quantity":"1","reorder_level":"1"})
    client.post("/products/add", data={"sku":"DUP","name":"B","unit_price":"1","quantity":"1","reorder_level":"1"})
    with app.app_context():
        assert Product.query.filter_by(sku="DUP").count() == 1
