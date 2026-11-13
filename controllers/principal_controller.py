from flask import Blueprint, render_template
from flask_login import login_required

# ══════════════════════════════════════════════════════════
# CONTROLLER — PÁGINA PRINCIPAL
# ══════════════════════════════════════════════════════════

principal_bp = Blueprint('principal', __name__)


@principal_bp.route('/')
@login_required
def index():
    return render_template('index.html')
