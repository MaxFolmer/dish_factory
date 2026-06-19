import abc
import json
import os
import sqlite3

class Dish(abc.ABC):
    @abc.abstractmethod
    def get_name(self): pass
    @abc.abstractmethod
    def get_price(self): pass

class Pizza(Dish):
    def __init__(self, name, price, discount=0):
        self.__name = name
        self.__price = price
        self.__discount = discount

    def get_name(self):
        return f"Pizza {self.__name}"

    def get_price(self):
        return int(self.__price * (100 - self.__discount) / 100)

    def __eq__(self, other):
        return (isinstance(other, Pizza)
                and self.__name == other._Pizza__name
                and self.get_price() == other.get_price())

class Burger(Dish):
    def __init__(self, name, price, discount=0):
        self.__name = name
        self.__price = price
        self.__discount = discount

    def get_name(self):
        return f"Burger {self.__name}"

    def get_price(self):
        return int(self.__price * (100 - self.__discount) / 100)

    def __eq__(self, other):
        return (isinstance(other, Burger)
                and self.__name == other._Burger__name
                and self.get_price() == other.get_price())

class Sushi(Dish):
    def __init__(self, data_source):
        self.__dataSource = data_source

    def get_name(self):
        return self.__dataSource["name"]

    def get_price(self):
        return int(self.__dataSource["price"])

    def __eq__(self, other):
        return (isinstance(other, Sushi)
                and self.__dataSource["name"] == other._Sushi__dataSource["name"]
                and self.__dataSource["price"] == other._Sushi__dataSource["price"])

class Salad(Dish):
    def get_name(self):
        return "Salad"

    def get_price(self):
        return 250

    def __eq__(self, other):
        return isinstance(other, Salad)

class Drink(Dish):
    def __init__(self, name, price):
        self.__name = name
        self._price = price

    def get_name(self):
        return self.__name

    def get_price(self):
        return int(self._price)

    def __eq__(self, other):
        return (isinstance(other, Drink)
                and self.__name == other._Drink__name
                and self.get_price() == other.get_price())

class Dessert(Dish):
    def __init__(self, name, price):
        self.__name = name
        self._price = price

    def get_name(self):
        return self.__name

    def get_price(self):
        return int(self._price)

    def __eq__(self, other):
        return (isinstance(other, Dessert)
                and self.__name == other._Dessert__name
                and self.get_price() == other.get_price())

class EmptyDish(Dish):
    def get_name(self): return ''
    def get_price(self): return 0
    def __eq__(self, other): return isinstance(other, EmptyDish)

class ComboMeal(Dish):
    def __init__(self, main_dish=EmptyDish(), dessert=EmptyDish(), drink=EmptyDish(), discount=10):
        self.__main_dish = main_dish
        self.__dessert = dessert
        self.__drink = drink
        self.__discount = discount

    def get_name(self):
        names = ', '.join([i for i in (self.__main_dish.get_name(),
                                       self.__dessert.get_name(),
                                       self.__drink.get_name()) if i])
        return f'Комбо ({names})' if names else ''

    def get_price(self):
        total = sum([self.__main_dish.get_price(),
                      self.__dessert.get_price(),
                      self.__drink.get_price()])
        return int(total * (100 - self.__discount) / 100)

    def __eq__(self, other):
        return (isinstance(other, ComboMeal)
                and self.__main_dish == other._ComboMeal__main_dish
                and self.__dessert == other._ComboMeal__dessert
                and self.__drink == other._ComboMeal__drink)

class ComboMealBuilder:
    def __init__(self):
        self._main_dish = EmptyDish()
        self._dessert = EmptyDish()
        self._drink = EmptyDish()

    def set_main_dish(self, main_dish):
        self._main_dish = main_dish
        return self

    def set_dessert(self, dessert):
        self._dessert = dessert
        return self

    def set_drink(self, drink):
        self._drink = drink
        return self

    def build(self):
        if isinstance(self._main_dish, EmptyDish):
            raise ValueError('Empty main Dish')
        return ComboMeal(self._main_dish, self._dessert, self._drink)


class DishFactory:
    def create_dish(self, dish_type, name=None, price=0, discount=0, *args, **kwargs):
        if dish_type == Sushi:
            return Sushi({'name': name, 'price': price})
        if dish_type == Salad:
            return Salad()
        if dish_type in (Dessert, Drink):
            return dish_type(name, price)
        if dish_type == ComboMeal:
            return ComboMeal(*args, **kwargs)
        return dish_type(name, price, discount)

class Order:
    def __init__(self, table_number, dishes, order_id=None, status="Создан"):
        self.id = order_id
        self.table_number = table_number
        self.dishes = dishes
        self.status = status

    def to_dict(self):
        return {
            "id": self.id,
            "table_number": self.table_number,
            "status": self.status,
            "dishes": [{"name": d.get_name(), "price": d.get_price()} for d in self.dishes],
            "total": sum(d.get_price() for d in self.dishes)
        }

class OrderRepository(abc.ABC):
    @abc.abstractmethod
    def add(self, order): pass
    @abc.abstractmethod
    def get_all(self): pass
    @abc.abstractmethod
    def get_by_id(self, order_id): pass

class InMemoryOrderRepository(OrderRepository):
    def __init__(self):
        self._orders = []
        self._next_id = 1

    def add(self, order):
        order.id = self._next_id
        self._orders.append(order)
        self._next_id += 1
        return order.id

    def get_all(self): return self._orders

    def get_by_id(self, order_id):
        return next((o for o in self._orders if o.id == order_id), None)

class FileOrderRepository(OrderRepository):
    def __init__(self, filename="orders.json"):
        self.filename = filename

    def _save(self, data):
        with open(self.filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

    def _load(self):
        if not os.path.exists(self.filename): return []
        with open(self.filename, 'r', encoding='utf-8') as f:
            return json.load(f)

    def add(self, order):
        data = self._load()
        order.id = len(data) + 1
        data.append(order.to_dict())
        self._save(data)
        return order.id

    def get_all(self): return self._load()

    def get_by_id(self, order_id):
        data = self._load()
        return next((o for o in data if o['id'] == order_id), None)

class DBRepository(OrderRepository):
    def __init__(self, db_path=":memory:"):
        self.connection = sqlite3.connect(db_path)
        self.connection.row_factory = sqlite3.Row
        self.create_table()

    def __del__(self):
        try:
            self.connection.close()
        except Exception:
            pass

    def create_table(self):
        cursor = self.connection.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS "ORDER" (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            table_number INTEGER NOT NULL,
            status TEXT NOT NULL
        )''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS DISH (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price INTEGER NOT NULL,
            order_id INTEGER NOT NULL,
            FOREIGN KEY(order_id) REFERENCES "ORDER"(id)
        )''')
        self.connection.commit()

    def add(self, order):
        cursor = self.connection.cursor()
        cursor.execute(
            'INSERT INTO "ORDER" (table_number, status) VALUES (?, ?)',
            (order.table_number, order.status)
        )
        order.id = cursor.lastrowid
        dishes = [(d.get_name(), d.get_price(), order.id) for d in order.dishes]
        cursor.executemany(
            'INSERT INTO DISH (name, price, order_id) VALUES (?, ?, ?)',
            dishes
        )
        self.connection.commit()
        return order.id

    def get_all(self):
        cursor = self.connection.cursor()
        cursor.execute('''SELECT o.id, o.table_number, o.status,
                                 d.name AS dish_name, d.price AS dish_price
                          FROM "ORDER" o
                          LEFT JOIN DISH d ON d.order_id = o.id
                          ORDER BY o.id''')
        return [dict(row) for row in cursor.fetchall()]

    def get_by_id(self, order_id):
        cursor = self.connection.cursor()
        cursor.execute(
            'SELECT id, table_number, status FROM "ORDER" WHERE id = ?',
            (order_id,)
        )
        row = cursor.fetchone()
        if row is None:
            return None
        result = dict(row)
        cursor.execute(
            'SELECT name, price FROM DISH WHERE order_id = ? ORDER BY id',
            (order_id,)
        )
        result['dishes'] = [dict(d) for d in cursor.fetchall()]
        result['total'] = sum(d['price'] for d in result['dishes'])
        return result


class OrderService:
    def __init__(self, repository: OrderRepository):
        self.repo = repository

    def create_order(self, table, dishes):
        order = Order(table, dishes)
        return self.repo.add(order)