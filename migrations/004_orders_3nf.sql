-- Курсову робили на схемі з лаб. 2, де в orders був customer_id. У лаб. 5 (нормалізація) його прибрали: це транзитивна залежність
-- orders.id -> address_id -> customer_id, тому таблиця не була в 3НФ. Тепер клієнта замовлення знаходимо через адресу: orders -> address -> customer.

ALTER TABLE orders DROP COLUMN customer_id;