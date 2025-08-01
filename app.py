from flask import Flask, request, jsonify
from flask_cors import CORS
import psycopg2
import os

app = Flask(__name__)
CORS(app)  # Libera acesso via frontend externo

# Dados de conexão com seu PostgreSQL na Railway
DB_HOST = "ballast.proxy.rlwy.net"
DB_PORT = 28064
DB_NAME = "railway"
DB_USER = "postgres"
DB_PASS = "iuTzaRcabnPPAZbQCvRuUEmMtWeLCRHq"

def get_conn():
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASS
    )

@app.route('/recomendacoes')
def get_recomendacoes():
    cpf = request.args.get('cpf')
    codigo_barras = request.args.get('codigo_barras')

    conn = get_conn()
    cur = conn.cursor()

    resposta = {
        "parceiros": [],
        "cliente": [],
        "mercado": []
    }

    # Produtos parceiros (histórico geral)
    cur.execute("""
        SELECT p2.codigo_barras, p2.nome, r.score
        FROM recomendacoes_parceiros r
        JOIN produtos p2 ON r.codigo_barras_recomendado = p2.codigo_barras
        WHERE r.codigo_barras_base = %s
        ORDER BY r.score DESC
        LIMIT 5
    """, (codigo_barras,))
    resposta["parceiros"] = cur.fetchall()

    # Hábito do cliente
    cur.execute("""
        SELECT p2.codigo_barras, p2.nome, r.score
        FROM recomendacoes_cliente r
        JOIN produtos p2 ON r.codigo_barras_recomendado = p2.codigo_barras
        WHERE r.codigo_barras_base = %s AND r.cpf = %s
        ORDER BY r.score DESC
        LIMIT 5
    """, (codigo_barras, cpf))
    resposta["cliente"] = cur.fetchall()

    # Sugestão do mercado
    cur.execute("""
        SELECT p2.codigo_barras, p2.nome, r.justificativa
        FROM recomendacoes_mercado r
        JOIN produtos p2 ON r.codigo_barras_recomendado = p2.codigo_barras
        WHERE r.codigo_barras_base = %s
        LIMIT 5
    """, (codigo_barras,))
    resposta["mercado"] = cur.fetchall()

    cur.close()
    conn.close()

    return jsonify(resposta)

@app.route('/log', methods=['POST'])
def registrar_log():
    dados = request.json

    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO log_interacoes (cpf, codigo_barras_consultado, codigo_barras_recomendado, tipo_recomendacao)
        VALUES (%s, %s, %s, %s)
    """, (
        dados['cpf'],
        dados['codigo_barras_consultado'],
        dados['codigo_barras_recomendado'],
        dados['tipo_recomendacao']
    ))
    conn.commit()
    cur.close()
    conn.close()

    return jsonify({"status": "ok"})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
