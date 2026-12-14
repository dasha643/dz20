import sqlite3
import csv
from datetime import datetime
from typing import Any, Optional
from db import create_connection, setup_db


def check_amount(text: str) -> int:
    """перевірка, чи сума є цілим числом більше нуля"""
    try:
        num: int = int(text)
        if num <= 0:
            raise ValueError("сума має бути більше за 0")
        return num
    except ValueError:
        raise ValueError("помилка. введіть ціле число")


def check_date(text: str) -> str:
    """перевіряє формат дати"""
    try:
        datetime.strptime(text, "%Y-%m-%d")
        return text
    except ValueError:
        raise ValueError("помилка. дата має бути у форматі РРРР-ММ-ДД")


def add_transaction(t_type: str) -> None:
    """додає нову транзакцію до бд"""
    conn: sqlite3.Connection = create_connection()
    cursor: sqlite3.Cursor = conn.cursor()

    cursor.execute("SELECT id, name FROM categories WHERE type = ?", (t_type,))
    cats: list[sqlite3.Row] = cursor.fetchall()
    print(f"доступні категорії для {t_type}:")
    for cat in cats:
        print(f"{cat['id']}. {cat['name']}")

    try:
        cat_id: int = int(input("введіть ID категорії "))
        amount: int = check_amount(input("сума "))
        desc: str = input("опис ")
        date: str = check_date(input("дата "))
        now: str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute("begin")
        cursor.execute("""
            INSERT INTO transactions (category_id, amount, description, transaction_date, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (cat_id, amount, desc, date, now))
        conn.commit()
        print("транзакцію додано")
    except Exception as exp:
        conn.rollback()
        print(f"помилка {exp}")
    finally:
        conn.close()


def show_transactions() -> None:
    """показує список транзакцій з можливістю фільтрації"""
    conn: sqlite3.Connection = create_connection()

    sql: str = """
        SELECT t.id, t.amount, t.description, t.transaction_date, c.name AS cat_name, c.type
        FROM transactions t
        JOIN categories c ON t.category_id = c.id
        WHERE 1 = 1 \
    """
    params: list[Any] = []

    print("\nфільтри")
    cat_filter: str = input("ID категорії ")
    date_filter: str = input("дата (РРРР-ММ-ДД) ")
    text_filter: str = input("пошук по опису ")

    if cat_filter:
        sql += "and t.category_id = ?"
        params.append(int(cat_filter))
    if date_filter:
        sql += "and t.transaction_date = ?"
        params.append(check_date(date_filter))
    if text_filter:
        sql += "and t.description like ?"
        params.append(f"%{text_filter}%")

    sql += "order by t.transaction_date desc, t.id desc"

    page: int = int(input("сторінка ") or 1)
    per_page: int = 5
    sql += " limit ? offset ?"
    params.extend([per_page, (page - 1) * per_page])

    try:
        cursor: sqlite3.Cursor = conn.execute(sql, params)
        rows: list[sqlite3.Row] = cursor.fetchall()

        if not rows:
            print("не знайдено")
        else:
            print(f"\n{'ID':<4} {'дата':<12} {'категорія':<15} {'сума':<8} {'опис'}")
            for row in rows:
                sign: str = "+" if row['type'] == 'income' else "-"
                print(f"{row['id']:<4} {row['transaction_date']:<12} {row['cat_name']:<15} {sign}{row['amount']:<7} {row['description']}")
    except sqlite3.Error as exp:
        print(f"помилка бд {exp}")
    finally:
        conn.close()


def update_transaction() -> None:
    """редагує існуючу транзакцію за ID"""
    tx_id: int = int(input("ID транзакції для редагування "))
    print("введіть нові дані ")

    new_amount: str = input("нова сума ")
    new_desc: str = input("новий опис ")
    new_date: str = input("нова дата ")

    conn: sqlite3.Connection = create_connection()
    try:
        tx: Optional[sqlite3.Row] = conn.execute("SELECT id FROM transactions WHERE id = ?", (tx_id,)).fetchone()
        if not tx:
            print("транзакцію не знайдено")
            return

        if new_amount:
            val: int = check_amount(new_amount)
            conn.execute("UPDATE transactions SET amount = ? WHERE id = ?", (val, tx_id))
        if new_desc:
            conn.execute("UPDATE transactions SET description = ? WHERE id = ?", (new_desc, tx_id))
        if new_date:
            val_date: str = check_date(new_date)
            conn.execute("UPDATE transactions SET transaction_date = ? WHERE id = ?", (val_date, tx_id))

        conn.commit()
        print("оновлено")
    except Exception as exp:
        print(f"помилка {exp}")
    finally:
        conn.close()


def delete_transaction() -> None:
    """видаляє транзакцію за ID"""
    tx_id: int = int(input("ID транзакції для видалення "))
    conn: sqlite3.Connection = create_connection()
    conn.execute("DELETE FROM transactions WHERE id = ?", (tx_id,))
    conn.commit()
    conn.close()
    print("видалено")


def add_account() -> None:
    """додає новий рахунок"""
    conn: sqlite3.Connection = create_connection()
    try:
        name: str = input("назва рахунку ")
        currency: str = input("валюта ")
        initial: int = check_amount(input("початковий баланс "))
        conn.execute("INSERT INTO accounts (name, currency, initial_balance) VALUES (?, ?, ?)", (name, currency, initial))
        conn.commit()
        print("рахунок додано")
    except Exception as exp:
        print(f"помилка {exp}")
    finally:
        conn.close()


def transfer_funds() -> None:
    """переказ коштів між рахунками через транзакцію"""
    conn: sqlite3.Connection = create_connection()
    try:
        accounts: list[sqlite3.Row] = conn.execute("SELECT id, name, initial_balance FROM accounts").fetchall()
        print("\nдоступні рахунки")
        for acc in accounts:
            print(f"{acc['id']}. {acc['name']} (баланс {acc['initial_balance']})")

        from_acc: int = int(input("ID рахунку відправника "))
        to_acc: int = int(input("ID рахунку отримувача "))
        amount: int = check_amount(input("сума переказу "))

        if from_acc == to_acc:
            print("помилка. рахунки мають бути різними")
            return

        acc1 = conn.execute("SELECT id FROM accounts WHERE id = ?", (from_acc,)).fetchone()
        acc2 = conn.execute("SELECT id FROM accounts WHERE id = ?", (to_acc,)).fetchone()
        if not acc1 or not acc2:
            print("помилка. один з рахунків не існує")
            return

        cat_out = conn.execute("SELECT id FROM categories WHERE name = 'переказ' AND type = 'expense'").fetchone()
        if not cat_out:
            cur = conn.execute("INSERT INTO categories (name, type) VALUES ('переказ', 'expense')")
            cat_out_id = cur.lastrowid
        else:
            cat_out_id = cat_out['id']

        cat_in = conn.execute("SELECT id FROM categories WHERE name = 'переказ' AND type = 'income'").fetchone()
        if not cat_in:
            cur = conn.execute("INSERT INTO categories (name, type) VALUES ('переказ', 'income')")
            cat_in_id = cur.lastrowid
        else:
            cat_in_id = cat_in['id']

        now: str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        today: str = datetime.now().strftime("%Y-%m-%d")

        conn.execute("begin")

        conn.execute("""
            INSERT INTO transactions (category_id, amount, description, transaction_date, created_at, account_id)
            VALUES (?, ?, 'переказ', ?, ?, ?)
        """, (cat_out_id, amount, today, now, from_acc))

        conn.execute("""
            INSERT INTO transactions (category_id, amount, description, transaction_date, created_at, account_id)
            VALUES (?, ?, 'переказ', ?, ?, ?)
        """, (cat_in_id, amount, today, now, to_acc))
        conn.commit()
        print("переказ виконано")
    except Exception as exp:
        conn.rollback()
        print(f"помилка {exp}")
    finally:
        conn.close()


def report_total_income() -> None:
    """виводить суму доходів"""
    conn: sqlite3.Connection = create_connection()
    row: sqlite3.Row = conn.execute("""
        SELECT SUM(t.amount) FROM transactions t
        JOIN categories c ON t.category_id = c.id
        WHERE c.type = 'income'
    """).fetchone()
    conn.close()
    print(f"дохід {row[0] or 0}")


def report_total_expense() -> None:
    """виводить суму витрат"""
    conn: sqlite3.Connection = create_connection()
    row: sqlite3.Row = conn.execute("""
        SELECT SUM(t.amount) FROM transactions t
        JOIN categories c ON t.category_id = c.id
        WHERE c.type = 'expense'
    """).fetchone()
    conn.close()
    print(f"витрати {row[0] or 0}")


def report_balance() -> None:
    """розраховує та виводить поточний баланс"""
    conn: sqlite3.Connection = create_connection()
    initial: int = conn.execute("SELECT SUM(initial_balance) FROM accounts").fetchone()[0] or 0
    income: int = conn.execute("""
        SELECT SUM(t.amount) FROM transactions t
        JOIN categories c ON t.category_id = c.id WHERE c.type = 'income'
    """).fetchone()[0] or 0
    expense: int = conn.execute("""
        SELECT SUM(t.amount)
        FROM transactions t
            JOIN categories c ON t.category_id = c.id
        WHERE c.type = 'expense'
    """).fetchone()[0] or 0
    conn.close()
    print(f"баланс {initial + income - expense}")


def report_expenses_by_category() -> None:
    """виводить звіт про витрати за категоріями"""
    conn: sqlite3.Connection = create_connection()
    rows: list[sqlite3.Row] = conn.execute("""
        SELECT c.name, SUM(t.amount) AS total
        FROM transactions t
        JOIN categories c ON t.category_id = c.id
        WHERE c.type = 'expense'
        GROUP BY c.id, c.name
        ORDER BY total DESC
    """).fetchall()
    conn.close()

    print("\nвитрати за категоріями")
    for row in rows:
        print(f"{row['name']}: {row['total']}")


def report_count_by_category() -> None:
    """виводить кількість транзакцій за категоріями"""
    conn: sqlite3.Connection = create_connection()
    rows: list[sqlite3.Row] = conn.execute("""
        SELECT c.name, COUNT(t.id) AS cnt 
        FROM categories c
        LEFT JOIN transactions t ON c.id = t.category_id
        GROUP BY c.id, c.name
        HAVING COUNT(t.id) >= 0
        ORDER BY cnt DESC
    """).fetchall()
    conn.close()

    print("\nкількість транзакцій за категоріями")
    for row in rows:
        print(f"{row['name']}: {row['cnt']}")


def export_csv() -> None:
    """eкспортує всі транзакції у csv файл"""
    conn: sqlite3.Connection = create_connection()
    rows: list[sqlite3.Row] = conn.execute("""
        SELECT t.id, c.name, t.amount, t.description, t.transaction_date
        FROM transactions t JOIN categories c ON t.category_id = c.id
    """).fetchall()
    conn.close()

    filename: str = "export.csv"
    with open(filename, 'w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(['ID', 'категорія', 'сума', 'опис', 'дата'])
        for row in rows:
            writer.writerow([row['id'], row['name'], row['amount'], row['description'], row['transaction_date']])
    print(f"дані експортовано у файл {filename}")


def monthly_stats() -> None:
    """виводить щомісячну статистику доходів та витрат"""
    conn: sqlite3.Connection = create_connection()
    rows: list[sqlite3.Row] = conn.execute("""
        SELECT strftime('%Y-%m', transaction_date) AS month,
            SUM(CASE WHEN c.type = 'income' THEN t.amount ELSE 0 END) AS inc,
            SUM(CASE WHEN c.type = 'expense' THEN t.amount ELSE 0 END) AS exp
        FROM transactions t
        JOIN categories c ON t.category_id = c.id
        GROUP BY month
        ORDER BY month DESC
    """).fetchall()
    conn.close()

    print("\nстатистика по місяцях")
    for row in rows:
        print(f"{row['month']}: дохід {row['inc']}, витрати {row['exp']}")


def check_budgets() -> None:
    """перевірка, чи перевищено місячні бюджети по категоріях"""
    conn: sqlite3.Connection = create_connection()
    rows: list[sqlite3.Row] = conn.execute("""
        SELECT c.name, b.monthly_limit, SUM(t.amount) AS spent
        FROM budgets b
        JOIN categories c ON b.category_id = c.id
        JOIN transactions t ON t.category_id = c.id
        WHERE c.type = 'expense'
            AND strftime('%Y-%m', t.transaction_date) = strftime('%Y-%m', 'now')
        GROUP BY c.id, c.name, b.monthly_limit
        HAVING spent > b.monthly_limit
    """).fetchall()
    conn.close()

    if not rows:
        print("перевищень бюджету немає")
    else:
        for row in rows:
            print(f"{row['name']}: ліміт {row['monthly_limit']}, витрачено {row['spent']}")


def explain_plan() -> None:
    """виводить план виконання sql запиту"""
    conn: sqlite3.Connection = create_connection()
    rows: list[sqlite3.Row] = conn.execute("explain query plan select * from transactions where transaction_date = '2023-10-10'").fetchall()
    conn.close()
    print("\nплан виконання запиту")
    for r in rows:
        print(f"  {dict(r)}")


def main() -> None:
    """функція запуску"""
    setup_db()

    while True:
        print("""
1.  додати дохід
2.  додати витрату
3.  переглянути транзакції з можливостю фільтрувати по категорії та даті
4.  редагувати транзакцію
5.  видалити транзакцію
6.  загальний дохід
7.  загальні витрати
8.  поточний баланс
9.  витрати за категоріями
10. кількість транзакцій за категоріями
11. експорт у CSV
12. статистика по місяцях
13. перевірка бюджетів
14. план запиту
15. переказ між рахунками
16. додати рахунок
0.  вихід
        """)
        choice: str = input("ваш вибір ")

        try:
            if choice == '1':
                add_transaction('income')
            elif choice == '2':
                add_transaction('expense')
            elif choice == '3':
                show_transactions()
            elif choice == '4':
                update_transaction()
            elif choice == '5':
                delete_transaction()
            elif choice == '6':
                report_total_income()
            elif choice == '7':
                report_total_expense()
            elif choice == '8':
                report_balance()
            elif choice == '9':
                report_expenses_by_category()
            elif choice == '10':
                report_count_by_category()
            elif choice == '11':
                export_csv()
            elif choice == '12':
                monthly_stats()
            elif choice == '13':
                check_budgets()
            elif choice == '14':
                explain_plan()
            elif choice == '15':
                transfer_funds()
            elif choice == '16':
                add_account()
            elif choice == '0':
                print("вихід")
                break
            else:
                print("неправильний пункт")
        except Exception as exp:
            print(f"помилка {exp}")


if __name__ == "__main__":
    main()