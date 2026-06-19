import pytest
# import os
# import json
from main import *

def test_pizza_price_with_int_discount():
    pizza = Pizza("Маргарита", 1000, 15)
    assert pizza.get_price() == 850
    assert pizza.get_name() == "Pizza Маргарита"


def test_burger_price_no_discount():
    burger = Burger("Классик", 500, 0)
    assert burger.get_price() == 500


def test_sushi_price_from_data_source():
    sushi = Sushi({"name": "Филадельфия", "price": 800})
    assert sushi.get_name() == "Филадельфия"
    assert sushi.get_price() == 800


def test_salad_fixed_price():
    salad = Salad()
    assert salad.get_price() == 250


def test_factory_creation():
    factory = DishFactory()

    pizza = factory.create_dish(Pizza, "Тест", 100, 10)
    drink = factory.create_dish(Drink, "Вода", 50)
    salad = factory.create_dish(Salad)

    assert isinstance(pizza, Pizza)
    assert isinstance(drink, Drink)
    assert isinstance(salad, Salad)
    assert pizza.get_price() == 90
    assert drink.get_price() == 50


def test_combo_meal_builder_and_default_discount():
    factory = DishFactory()
    builder = ComboMealBuilder()

    main_dish = factory.create_dish(Pizza, "Пепперони", 500, 0)
    drink = factory.create_dish(Drink, "Кола", 100)

    combo = builder.set_main_dish(main_dish).set_drink(drink).build()

    assert isinstance(combo, ComboMeal)
    assert combo.get_price() == 540
    assert "Комбо" in combo.get_name()


def test_combo_builder_error_without_main_dish():
    builder = ComboMealBuilder()
    with pytest.raises(ValueError, match="Empty main Dish"):
        builder.build()


def test_in_memory_repository():
    repo = InMemoryOrderRepository()
    order = Order(table_number=1, dishes=[Pizza("Тест", 100, 0)])

    order_id = repo.add(order)
    assert order_id == 1
    assert repo.get_by_id(1).table_number == 1
    assert len(repo.get_all()) == 1


def test_file_repository(tmp_path):
    file_path = tmp_path / "orders.json"
    repo = FileOrderRepository(filename=str(file_path))

    order = Order(table_number=7, dishes=[Drink("Сок", 150)])
    repo.add(order)

    assert os.path.exists(file_path)
    data = repo.get_all()
    assert data[0]['table_number'] == 7
    assert data[0]['dishes'][0]['name'] == "Сок"


def test_order_service_integration():
    repo = InMemoryOrderRepository()
    service = OrderService(repo)
    factory = DishFactory()

    d1 = factory.create_dish(Pizza, "Карбонара", 1000, 20)
    d2 = factory.create_dish(Burger, "Чиз", 400, 0)

    order_id = service.create_order(table=10, dishes=[d1, d2])

    saved_order = service.repo.get_by_id(order_id)
    assert saved_order.table_number == 10
    total = sum(d.get_price() for d in saved_order.dishes)
    assert total == 1200



def test_dish_equality():
    p1 = Pizza("Маргарита", 500, 10)
    p2 = Pizza("Маргарита", 500, 10)
    p3 = Pizza("Пепперони", 500, 10)

    assert p1 == p2
    assert p1 != p3


def test_db_repository_add_and_get_by_id(tmp_path):
    db_path = tmp_path / "orders.db"
    repo = DBRepository(db_path=str(db_path))

    order = Order(table_number=5, dishes=[Pizza("Тест", 200, 0), Drink("Сок", 100)])
    order_id = repo.add(order)

    assert order_id == 1
    saved = repo.get_by_id(order_id)
    assert saved is not None
    assert saved["table_number"] == 5
    assert saved["status"] == "Создан"
    assert len(saved["dishes"]) == 2
    assert saved["dishes"][0]["name"] == "Pizza Тест"
    assert saved["total"] == 300


def test_db_repository_get_all_joins_dishes(tmp_path):
    db_path = tmp_path / "orders.db"
    repo = DBRepository(db_path=str(db_path))

    repo.add(Order(table_number=1, dishes=[Pizza("A", 100, 0)]))
    repo.add(Order(table_number=2, dishes=[Burger("B", 200, 0), Drink("C", 50)]))

    rows = repo.get_all()
    assert len(rows) == 3
    assert {r["table_number"] for r in rows} == {1, 2}
    assert all("dish_name" in r and "dish_price" in r for r in rows)


def test_db_repository_get_by_id_missing(tmp_path):
    repo = DBRepository(db_path=str(tmp_path / "orders.db"))
    assert repo.get_by_id(999) is None


def test_db_repository_persists_across_instances(tmp_path):
    db_path = str(tmp_path / "orders.db")
    repo1 = DBRepository(db_path=db_path)
    order_id = repo1.add(Order(table_number=7, dishes=[Salad()]))
    del repo1

    repo2 = DBRepository(db_path=db_path)
    saved = repo2.get_by_id(order_id)
    assert saved["table_number"] == 7
    assert saved["dishes"][0]["name"] == "Salad"


def test_order_service_with_db_repository(tmp_path):
    repo = DBRepository(db_path=str(tmp_path / "orders.db"))
    service = OrderService(repo)
    factory = DishFactory()

    d1 = factory.create_dish(Pizza, "Карбонара", 1000, 20)
    d2 = factory.create_dish(Burger, "Чиз", 400, 0)
    order_id = service.create_order(table=10, dishes=[d1, d2])

    saved = service.repo.get_by_id(order_id)
    assert saved["table_number"] == 10
    assert saved["total"] == 1200
