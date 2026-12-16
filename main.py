from flask import Flask, request, redirect, url_for, render_template_string, flash
from datetime import datetime
from pathlib import Path
from contextlib import contextmanager
import os
import sqlite3

app = Flask(__name__)
app.secret_key = os.environ.get('SESSION_SECRET', 'troque-esta-chave-em-producao')
DATABASE_URL = os.environ.get('DATABASE_URL', '').strip()
SQLITE_FILE = Path(os.environ.get('SQLITE_FILE', 'fiscal_grupo.db'))


def is_postgres():
    return DATABASE_URL.startswith(('postgres://', 'postgresql://'))


@contextmanager
def db():
    if is_postgres():
        import psycopg
        conn = psycopg.connect(DATABASE_URL.replace('postgres://', 'postgresql://', 1))
        try:
            yield conn, '%s'
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    else:
        conn = sqlite3.connect(SQLITE_FILE)
        conn.row_factory = sqlite3.Row
        try:
            yield conn, '?'
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def init_db():
    with db() as (conn, _):
        conn.execute('''CREATE TABLE IF NOT EXISTS participants (
            name TEXT PRIMARY KEY,
            last_message TEXT
        )''')


def parse_date(value):
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def status_for(last_seen):
    dt = parse_date(last_seen)
    if not dt:
        return 'Sem registro', None
    days = max(0, (datetime.now() - dt).days)
    if days >= 15:
        return 'Avaliar manualmente', days
    if days > 7:
        return 'Pouco ativo', days
    return 'Ativo', days


PAGE = '''<!doctype html>
<html lang="pt-br"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fiscal do Grupo</title><style>
*{box-sizing:border-box}body{font-family:Arial,sans-serif;background:#f1f5f9;margin:0;color:#17202a}main{max-width:850px;margin:18px auto;padding:12px}.panel{background:#fff;padding:18px;border-radius:14px;margin:12px 0;box-shadow:0 2px 9px #0001}h1{color:#166534;margin:0}p{line-height:1.45}.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}input,button{width:100%;font-size:16px;padding:13px;border-radius:9px;border:1px solid #cbd5e1;margin-top:8px}button{background:#166534;color:white;border:0;font-weight:bold}.secondary{background:#475569}.person{padding:13px 0;border-bottom:1px solid #e2e8f0}.status{font-weight:bold;color:#15803d}.warn{font-weight:bold;color:#b45309}.danger{font-weight:bold;color:#b91c1c}.notice{background:#eff6ff;padding:12px;border-radius:9px}.flash{background:#fef3c7;padding:10px;border-radius:8px;margin:8px 0}small{color:#64748b}@media(max-width:600px){.grid{grid-template-columns:1fr}}
</style></head><body><main>
<div class="panel"><h1>Fiscal do Grupo</h1><p>Controle de atividade dos participantes.</p><strong>{{ total }} participante(s) cadastrado(s)</strong><div class="notice"><small>Esta versão registra atividades manualmente. Ainda não lê mensagens do WhatsApp automaticamente.</small></div></div>
{% with messages = get_flashed_messages() %}{% for message in messages %}<div class="flash">{{ message }}</div>{% endfor %}{% endwith %}
<div class="panel"><h2>Adicionar participante</h2><form method="post" action="/add"><input name="name" placeholder="Nome do participante" maxlength="80" required><button>Cadastrar participante</button></form></div>
<div class="panel"><h2>Registrar mensagem</h2><form method="post" action="/message"><div class="grid"><input name="name" placeholder="Nome exatamente como cadastrado" required><input name="when" type="datetime-local"></div><button>Registrar atividade</button></form><small>Deixe a data vazia para registrar agora.</small></div>
<div class="panel"><h2>Relatório de atividade</h2>{% if people %}{% for person in people %}<div class="person"><strong>{{ person.name }}</strong><br><span class="{{ person.css }}">{{ person.status }}</span><br><small>Última atividade: {{ person.last or 'Sem registro' }}{% if person.days is not none %} · {{ person.days }} dia(s) atrás{% endif %}</small><form method="post" action="/delete" onsubmit="return confirm('Excluir este participante?')"><input type="hidden" name="name" value="{{ person.name }}"><button class="secondary">Excluir do controle</button></form></div>{% endfor %}{% else %}<p>Nenhum participante cadastrado.</p>{% endif %}</div>
<div class="panel"><h2>Regras</h2><ul><li>Ativo: até 7 dias.</li><li>Pouco ativo: de 8 a 14 dias.</li><li>15 dias ou mais: avaliar manualmente.</li></ul><small>O sistema nunca remove pessoas automaticamente.</small></div>
</main></body></html>'''


@app.get('/')
def home():
    with db() as (conn, _):
        rows = conn.execute('SELECT name, last_message FROM participants ORDER BY name COLLATE NOCASE').fetchall()
    people = []
    for row in rows:
        name, last = (row['name'], row['last_message']) if not is_postgres() else (row[0], row[1])
        status, days = status_for(last)
        css = 'danger' if status == 'Avaliar manualmente' else 'warn' if status == 'Pouco ativo' else 'status'
        people.append({'name': name, 'last': last, 'status': status, 'days': days, 'css': css})
    return render_template_string(PAGE, people=people, total=len(people))


@app.post('/add')
def add():
    name = request.form.get('name', '').strip()
    if not name:
        flash('Digite um nome.')
    else:
        try:
            with db() as (conn, ph):
                conn.execute(f'INSERT INTO participants (name, last_message) VALUES ({ph}, {ph})', (name, None))
            flash('Participante cadastrado.')
        except Exception:
            flash('Esse participante já existe ou não foi possível cadastrar.')
    return redirect(url_for('home'))


@app.post('/message')
def message():
    name = request.form.get('name', '').strip()
    when = request.form.get('when', '').strip()
    dt = parse_date(when) if when else datetime.now()
    if not dt:
        flash('Data inválida.')
        return redirect(url_for('home'))
    with db() as (conn, ph):
        cur = conn.execute(f'UPDATE participants SET last_message = {ph} WHERE name = {ph}', (dt.isoformat(timespec='minutes'), name))
        changed = cur.rowcount
    flash('Atividade registrada.' if changed else 'Participante não encontrado. Cadastre o nome primeiro.')
    return redirect(url_for('home'))


@app.post('/delete')
def delete():
    name = request.form.get('name', '')
    with db() as (conn, ph):
        conn.execute(f'DELETE FROM participants WHERE name = {ph}', (name,))
    flash('Participante excluído do controle.')
    return redirect(url_for('home'))


@app.get('/health')
def health():
    return {'status': 'ok'}


init_db()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', '5000'))
    app.run(host='0.0.0.0', port=port, debug=False)
