import sqlite3
import os


DB_NAME = "estoque.db"

def get_connection():
  return sqlite3.connect(DB_NAME)

def create_table():
  with get_connection() as conn:  
    cursor = conn.cursor()
    #Criando a tabela de usuários da base de dados, é definido tipo de variável e outras caracteristicas
    #AUTOINCREMENT = Se cria sozinha
    #PRIMARY KEY = Chave de identificação primaria
    #UNIQUE = Unica, não aceita mais de um com o mesmo nome
    #NOT NULL =  Não nula
    cursor.execute("""
      CREATE TABLE IF NOT EXISTS usuarios (                 
          id INTEGER PRIMARY KEY AUTOINCREMENT,   
          username TEXT UNIQUE NOT NULL,
          password TEXT NOT NULL
        )
    """)

    #Criando tabela de produtos da base de dados
    cursor.execute("""
      CREATE TABLE IF NOT EXISTS produtos (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          name TEXT NOT NULL,
          unit TEXT NOT NULL,
          quantidade INTEGER NOT NULL,  
          price REAL NOT NULL
          )
    """)

    #Criando tabela de fornecedores na base de dados
    cursor.execute("""
      CREATE TABLE IF NOT EXISTS fornecedores (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            cellphone TEXT NOT NULL,
            email TEXT     
          )
    """)

    #Criando tabela de transações
    cursor.execute("""
      CREATE TABLE IF NOT EXISTS transactions (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          type TEXT NOT NULL,
          date TEXT NOT NULL,
          payment_method TEXT NOT NULL,
          entity TEXT NOT NULL,
          total_amount REAL NOT NULL
      )
    """)

    #Criando tabela de itens da transação
    cursor.execute("""
      CREATE TABLE IF NOT EXISTS transaction_items (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          transaction_id INTEGER NOT NULL,
          product_id INTEGER NOT NULL,
          quantity INTEGER NOT NULL,
          unit_price REAL NOT NULL,
          FOREIGN KEY(transaction_id) REFERENCES transactions(id),
          FOREIGN KEY(product_id) REFERENCES produtos(id)
      )
    """)

    conn.commit()