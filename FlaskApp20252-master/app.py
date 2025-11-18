import sqlite3
from flask import Flask, request, jsonify
from datetime import datetime

from models.Usuario import Usuario
from helpers.data import getInstituicoesEnsino

app = Flask(__name__)

usuario = Usuario(1, "João", "00011122233", "2025-10-09")
usuarios = [usuario]

# Instituições de Ensino.
instituicoesEnsino = getInstituicoesEnsino()

DATABASE_NAME = "censoescolar.db"


def is_data_valida(data_string):
    try:
        datetime.strptime(data_string, '%Y-%m-%d')
        return True
    except ValueError:
        return False


@app.get("/")
def index():
    return '{"versao":"2.0.0"}', 200


@app.get("/usuarios")
def getUsuarios():
    # Serializa objetos Usuario para JSON
    return jsonify([u.to_json() for u in usuarios])


@app.get("/usuarios/<int:id>")
def getUsuariosById(id: int):
    # Busca por id do usuário (não por índice da lista)
    user = next((u for u in usuarios if u.id == id), None)
    if user is None:
        return {"mensagem": "Usuário não encontrado"}, 404
    return jsonify(user.to_json()), 200


@app.post("/usuarios")
def setUsuario():
    usuarioJson = request.get_json()

    # Validação simples sem framework dos dados do usuário.
    nome = usuarioJson['nome']
    # aceita nomes com espaços; cada palavra deve conter apenas letras
    if (not nome) or (not all(part.isalpha() for part in nome.split())):
        return {"mensagem": "O nome do usuário é inválido!"}, 400

    cpf = usuarioJson['cpf']
    # CPF deve ter 11 dígitos numéricos
    if (not cpf) or (len(cpf) != 11) or (not cpf.isdigit()):
        return {"mensagem": "O cpf do usuário é inválido!"}, 400

    nascimento = usuarioJson['nascimento']
    # validação de data (formato YYYY-MM-DD)
    if not is_data_valida(nascimento):
        return {"mensagem": "A data de nascimento do usuário é inválida!"}, 400

    # Manipulação com o banco de dados (inserir em tb_usuario)
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    statement = "INSERT INTO tb_usuario(nome, cpf, nascimento) values(?, ?, ?)"
    cursor.execute(statement, (nome, cpf, nascimento))
    id = cursor.lastrowid

    # Commit - Confirma transação e fecha conexão.
    conn.commit()
    conn.close()

    # Adicionar id do registro criado ao usuário de retorno e atualizar lista em memória
    usuarioJson.update({"id": id})
    novo_usuario = Usuario(id, nome, cpf, nascimento)
    usuarios.append(novo_usuario)

    return usuarioJson, 201


@app.get("/instituicoesensino")
def listar_instituicoes_db():
    # conectar com o banco.
    conn = sqlite3.connect(DATABASE_NAME)

    # capturar o cursor
    cursor = conn.cursor()

    # consultar: execução da dml.
    statement = "SELECT * FROM tb_instituicao"
    cursor.execute(statement)

    # fetch
    resultset = cursor.fetchall()

    instituicaoEnsinoResponse = []
    for row in resultset:
        id = row[0]
        codigo = row[1]
        nome = row[2]
        instituicaoEnsino = {"id": id, "codigo": codigo, "nome": nome}
        instituicaoEnsinoResponse.append(instituicaoEnsino)

    # fechar a conexão
    conn.close()

    return jsonify(instituicaoEnsinoResponse), 200


@app.get("/instituicoesensino/<int:id>")
def getInstituicoesEnsinoById(id: int):
    # acessa a lista pré-carregada; proteger contra índice fora do alcance
    if id < 0 or id >= len(instituicoesEnsino):
        return {"mensagem": "Instituição não encontrada"}, 404
    ieDict = instituicoesEnsino[id].to_json()
    return jsonify(ieDict), 200
