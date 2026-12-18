CREATE TABLE IF NOT EXISTS lab_customers (
    id INTEGER PRIMARY KEY,
    age INTEGER NOT NULL CHECK (age BETWEEN 18 AND 69),
    visits INTEGER NOT NULL CHECK (visits BETWEEN 1 AND 20),
    minutes DOUBLE PRECISION NOT NULL CHECK (minutes BETWEEN 1 AND 60),
    purchased INTEGER NOT NULL CHECK (purchased IN (0,1))
);
CREATE TABLE IF NOT EXISTS lab_predictions (
    customer_id INTEGER PRIMARY KEY REFERENCES lab_customers(id),
    predicted INTEGER NOT NULL CHECK (predicted IN (0,1)),
    probability DOUBLE PRECISION NOT NULL CHECK (probability BETWEEN 0 AND 1)
);
