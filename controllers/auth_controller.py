from flask import Blueprint, render_template, request, jsonify, redirect, url_for
from flask_login import login_user, logout_user, login_required, current_user

from extensions import db
from models import Usuario

# ══════════════════════════════════════════════════════════
# CONTROLLER — AUTENTICAÇÃO
# ══════════════════════════════════════════════════════════

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET'])
def login_page():
    if current_user.is_authenticated:
        return redirect(url_for('principal.index'))
    return render_template('login.html')


@auth_bp.route('/login', methods=['POST'])
def login_post():
    data  = request.json
    email = data.get('email', '').strip().lower()
    senha = data.get('senha', '')
    if not email or not senha:
        return jsonify({"ok": False, "erro": "Preencha e-mail e senha."}), 400
    usuario = Usuario.query.filter_by(email=email).first()
    if not usuario or not usuario.check_senha(senha):
        return jsonify({"ok": False, "erro": "E-mail ou senha incorretos."}), 401
    login_user(usuario, remember=True)
    return jsonify({"ok": True, "nome": usuario.nome})


@auth_bp.route('/cadastro', methods=['POST'])
def cadastro_post():
    data  = request.json
    nome  = data.get('nome', '').strip()
    email = data.get('email', '').strip().lower()
    senha = data.get('senha', '')
    if not nome or not email or not senha:
        return jsonify({"ok": False, "erro": "Preencha todos os campos."}), 400
    if len(senha) < 6:
        return jsonify({"ok": False, "erro": "A senha deve ter pelo menos 6 caracteres."}), 400
    if Usuario.query.filter_by(email=email).first():
        return jsonify({"ok": False, "erro": "Este e-mail ja esta cadastrado."}), 409
    usuario = Usuario(nome=nome, email=email)
    usuario.set_senha(senha)
    db.session.add(usuario)
    db.session.commit()
    login_user(usuario, remember=True)
    return jsonify({"ok": True, "nome": nome})


@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    return jsonify({"ok": True})


@auth_bp.route('/me', methods=['GET'])
@login_required
def me():
    return jsonify({"nome": current_user.nome, "email": current_user.email})
