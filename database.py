
import sqlite3
import pandas as pd
from datetime import datetime, timedelta
import logging
import shutil
import hashlib

# --- CONSTANTES ---
ADMIN_PASSWORD = "Tulipa1408" 
DB_NAME = "estoque_cabos.db" 

CABOS_CONFIG = {
    "22026219": {"nome": "CABO COAXIAL RG6 TRISH SEM MENSAGEM BRANCO", "metragem_soma": 100, "min_stock": 10},
    "22026223": {"nome": "CABO COAXIAL RG6 TRISH COM MENSAGEM PRETO", "metragem_soma": 305, "min_stock": 10},
    "22066906": {"nome": "CABO COAXIAL RG6 TRISH COM MENSAG PRETO", "metragem_soma": 100, "min_stock": 10},
    "22061736": {"nome": "CABO DROP 1FO LOW F FIG8 LOW CINZA", "metragem_variavel": [250, 500], "min_stock": 5},
}

# --- INICIALIZAÇÃO ---
def inicializar_db():
    logging.info("Verificando integridade e atualizando schema do banco de dados...")
    novas = {
        "tecnicos": ["usuario_criador TEXT"],
        "cabos": ["usuario_criador TEXT"],
        "movimentacoes": ["usuario_responsavel TEXT"],
        "ajustes_estoque_tecnico": ["usuario_responsavel TEXT"],
        "fornecedores": ["usuario_criador TEXT"],
        "notas_fiscais_header": ["usuario_responsavel TEXT"],
        "produtos_catalogo": ["usuario_criador TEXT"],
        "movimentacoes_geral": ["usuario_responsavel TEXT"],
        "usuarios_sistema": ["funcao TEXT DEFAULT 'Operador'"]
    }
    try:
        with sqlite3.connect(DB_NAME) as con:
            cur = con.cursor()
            cur.execute("CREATE TABLE IF NOT EXISTS tecnicos (id INTEGER PRIMARY KEY, nome TEXT NOT NULL, matricula TEXT UNIQUE NOT NULL, data_cadastro TEXT NOT NULL)")
            cur.execute("CREATE TABLE IF NOT EXISTS cabos (id INTEGER PRIMARY KEY, numero_caixa TEXT UNIQUE NOT NULL, lote TEXT, sap TEXT NOT NULL, tipo_cabo TEXT NOT NULL, metragem_inicial INTEGER NOT NULL, metragem_total INTEGER NOT NULL, status TEXT NOT NULL, tecnico_id INTEGER, data_cadastro TEXT NOT NULL, FOREIGN KEY (tecnico_id) REFERENCES tecnicos (id))")
            cur.execute("CREATE TABLE IF NOT EXISTS movimentacoes (id INTEGER PRIMARY KEY, cabo_id INTEGER NOT NULL, tecnico_id INTEGER, tipo_movimentacao TEXT NOT NULL, data_movimentacao TEXT NOT NULL, FOREIGN KEY (cabo_id) REFERENCES cabos (id), FOREIGN KEY (tecnico_id) REFERENCES tecnicos (id))")
            cur.execute("CREATE TABLE IF NOT EXISTS ajustes_estoque_tecnico (id INTEGER PRIMARY KEY, tecnico_id INTEGER NOT NULL, sap TEXT NOT NULL, metragem_ajuste REAL NOT NULL, observacao TEXT, data_ajuste TEXT NOT NULL, FOREIGN KEY (tecnico_id) REFERENCES tecnicos (id))")
            cur.execute("""CREATE TABLE IF NOT EXISTS fornecedores (id INTEGER PRIMARY KEY, nome_fantasia TEXT NOT NULL, razao_social TEXT, cnpj TEXT UNIQUE NOT NULL, endereco TEXT, contato_pessoa TEXT, contato_telefone TEXT, contato_email TEXT, data_cadastro TEXT NOT NULL)""")
            cur.execute("""CREATE TABLE IF NOT EXISTS notas_fiscais_header (id INTEGER PRIMARY KEY, numero_nf TEXT NOT NULL, serie TEXT NOT NULL, chave_acesso TEXT UNIQUE NOT NULL, fornecedor_id INTEGER NOT NULL, data_emissao TEXT, data_entrada_sistema TEXT NOT NULL, valor_total_nota REAL, status TEXT DEFAULT 'FINALIZADA', reserva TEXT, FOREIGN KEY (fornecedor_id) REFERENCES fornecedores (id))""")
            cur.execute("""CREATE TABLE IF NOT EXISTS produtos_catalogo (id INTEGER PRIMARY KEY, cod_produto TEXT UNIQUE NOT NULL, descricao TEXT NOT NULL, ncm_sh TEXT, cfop TEXT, data_primeiro_cadastro TEXT NOT NULL, valor_unitario REAL DEFAULT 0.0)""")
            cursor = con.cursor(); cursor.execute("""CREATE TABLE IF NOT EXISTS estoque_geral_compras (id INTEGER PRIMARY KEY, produto_catalogo_id INTEGER UNIQUE NOT NULL, quantidade_total REAL NOT NULL DEFAULT 0, valor_medio_unitario REAL NOT NULL DEFAULT 0, data_ultima_entrada TEXT, FOREIGN KEY (produto_catalogo_id) REFERENCES produtos_catalogo (id))""")
            cursor.execute("""CREATE TABLE IF NOT EXISTS notas_fiscais_itens (id INTEGER PRIMARY KEY, nota_id INTEGER NOT NULL, produto_catalogo_id INTEGER, cod_produto_manual TEXT, descricao TEXT NOT NULL, ncm_sh TEXT, cfop TEXT, quantidade REAL NOT NULL, valor_unitario REAL NOT NULL, valor_total_item REAL NOT NULL, valor_icms REAL, FOREIGN KEY (nota_id) REFERENCES notas_fiscais_header (id), FOREIGN KEY (produto_catalogo_id) REFERENCES produtos_catalogo (id))""")
            cursor.execute("""CREATE TABLE IF NOT EXISTS movimentacoes_geral (id INTEGER PRIMARY KEY AUTOINCREMENT, produto_catalogo_id INTEGER NOT NULL, cod_produto TEXT NOT NULL, nome_item TEXT NOT NULL, tipo_movimento TEXT NOT NULL, quantidade_movimentada REAL NOT NULL, quantidade_antes REAL NOT NULL, quantidade_depois REAL NOT NULL, observacao TEXT, data_hora TEXT NOT NULL, FOREIGN KEY (produto_catalogo_id) REFERENCES produtos_catalogo (id))""")
            cursor.execute("""CREATE TABLE IF NOT EXISTS usuarios_sistema (id INTEGER PRIMARY KEY AUTOINCREMENT, nome_completo TEXT NOT NULL, usuario TEXT UNIQUE NOT NULL, senha_hash TEXT NOT NULL, email TEXT, data_nascimento TEXT, data_admissao TEXT, data_cadastro TEXT NOT NULL)""")
            cur.execute("""CREATE TABLE IF NOT EXISTS logs_seguranca (id INTEGER PRIMARY KEY AUTOINCREMENT, data_hora TEXT NOT NULL, usuario TEXT NOT NULL, acao TEXT NOT NULL, detalhes TEXT)""")

            for tab, cols in novas.items():
                try:
                    cur.execute(f"PRAGMA table_info({tab})")
                    existentes = [i[1] for i in cur.fetchall()]
                    for col in cols:
                        if col.split()[0] not in existentes: cur.execute(f"ALTER TABLE {tab} ADD COLUMN {col}")
                except: pass
        logging.info("Banco de dados pronto.")
    except Exception as e: logging.error(f"Erro DB: {e}"); raise

# --- LOGIN E USUÁRIOS ---
def hash_senha(s): return hashlib.sha256(s.encode()).hexdigest()

def cadastrar_usuario_sistema(n, u, s, e, dn, da, funcao="Operador"):
    try:
        sh = hash_senha(s); dh = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with sqlite3.connect(DB_NAME) as con: con.cursor().execute("INSERT INTO usuarios_sistema (nome_completo, usuario, senha_hash, email, data_nascimento, data_admissao, data_cadastro, funcao) VALUES (?,?,?,?,?,?,?,?)", (n,u,sh,e,dn,da,dh,funcao)); return True, "Sucesso!"
    except sqlite3.IntegrityError: return False, "Usuário existe."
    except Exception as ex: return False, str(ex)

def autenticar_usuario(u, s):
    sh = hash_senha(s)
    with sqlite3.connect(DB_NAME) as con:
        r = con.cursor().execute("SELECT id, nome_completo, data_nascimento, data_admissao, funcao FROM usuarios_sistema WHERE usuario=? AND senha_hash=?", (u,sh)).fetchone()
        if r: return {"id": r[0], "nome": r[1], "usuario": u, "nascimento": r[2], "admissao": r[3], "funcao": r[4]}
        return None

def get_users_admin():
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute("SELECT id, nome_completo, usuario, email, data_cadastro, funcao FROM usuarios_sistema ORDER BY nome_completo").fetchall()

def delete_user_admin(uid):
    with sqlite3.connect(DB_NAME) as con: con.cursor().execute("DELETE FROM usuarios_sistema WHERE id=?", (uid,))

def reset_password_admin(uid, np):
    nh = hash_senha(np); 
    with sqlite3.connect(DB_NAME) as con: con.cursor().execute("UPDATE usuarios_sistema SET senha_hash=? WHERE id=?", (nh, uid))

def update_user_role(uid, new_role):
    with sqlite3.connect(DB_NAME) as con: con.cursor().execute("UPDATE usuarios_sistema SET funcao=? WHERE id=?", (new_role, uid))

# --- LOGS DE SEGURANÇA ---
def registrar_log_seguranca(usuario, acao, detalhes=""):
    try:
        data_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with sqlite3.connect(DB_NAME) as con: con.cursor().execute("INSERT INTO logs_seguranca (data_hora, usuario, acao, detalhes) VALUES (?, ?, ?, ?)", (data_hora, usuario, acao, detalhes))
    except: pass

def get_logs_seguranca_admin(filtro_user=None, filtro_acao=None, limit=100):
    with sqlite3.connect(DB_NAME) as con:
        q = "SELECT data_hora, usuario, acao, detalhes FROM logs_seguranca WHERE 1=1"; p = []
        if filtro_user: q += " AND usuario LIKE ?"; p.append(f"%{filtro_user}%")
        if filtro_acao and filtro_acao != "TODOS": q += " AND acao = ?"; p.append(filtro_acao)
        q += " ORDER BY data_hora DESC LIMIT ?"; p.append(limit)
        return con.cursor().execute(q, p).fetchall()

# --- KPI & ANALYTICS ---
def get_kpi_data():
    with sqlite3.connect(DB_NAME) as con:
        cur = con.cursor()
        tm = cur.execute("SELECT IFNULL(SUM(metragem_total), 0) FROM cabos WHERE status='Em Estoque'").fetchone()[0]
        ce = cur.execute("SELECT COUNT(id) FROM cabos WHERE status='Em Estoque'").fetchone()[0]
        ct = cur.execute("SELECT COUNT(id) FROM cabos WHERE status='Com Técnico'").fetchone()[0]
        dm = cur.execute("SELECT IFNULL(SUM(c.metragem_total), 0) FROM cabos c JOIN movimentacoes m ON c.id=m.cabo_id WHERE m.tipo_movimentacao='Descarte' AND strftime('%Y-%m', m.data_movimentacao)=strftime('%Y-%m', 'now', 'localtime')").fetchone()[0]
        mh = cur.execute("SELECT COUNT(id) FROM movimentacoes WHERE date(data_movimentacao)=date('now', 'localtime')").fetchone()[0]
        df = pd.read_sql_query("SELECT sap, tipo_cabo, SUM(metragem_total) as total_metros, COUNT(id) as qtd_caixas FROM cabos WHERE status='Em Estoque' GROUP BY sap, tipo_cabo", con)
        if not df.empty:
            df['min_stock'] = df['sap'].apply(lambda s: CABOS_CONFIG.get(s, {}).get('min_stock', 0))
            ab = (df['qtd_caixas'] < df['min_stock']).sum()
        else: df = pd.DataFrame(); ab = 0
    return {'total_metros': tm, 'caixas_estoque': ce, 'caixas_tecnicos': ct, 'metros_descartados_mes': dm, 'movimentacoes_hoje': mh, 'itens_abaixo_minimo': ab, 'estoque_por_sap_df': df}

def get_analytics_distribuicao_estoque():
    with sqlite3.connect(DB_NAME) as con:
        c = con.cursor()
        e = c.execute("SELECT COUNT(id) FROM cabos WHERE status='Em Estoque'").fetchone()[0]
        t = c.execute("SELECT COUNT(id) FROM cabos WHERE status='Com Técnico'").fetchone()[0]
        d = c.execute("SELECT COUNT(id) FROM cabos WHERE status='Descartado'").fetchone()[0]
    return {"Em Estoque": e, "Com Técnico": t, "Descartado": d}

def get_analytics_top_tecnicos():
    with sqlite3.connect(DB_NAME) as con:
        return con.cursor().execute("SELECT t.nome, COUNT(c.id) as total FROM tecnicos t JOIN cabos c ON t.id=c.tecnico_id WHERE c.status='Com Técnico' GROUP BY t.id ORDER BY total DESC LIMIT 5").fetchall()

def get_analytics_timeline_movimentacoes():
    with sqlite3.connect(DB_NAME) as con:
        query = "SELECT DATE(data_movimentacao) as data, COUNT(*) as total FROM movimentacoes WHERE DATE(data_movimentacao) >= DATE('now', '-6 days') GROUP BY DATE(data_movimentacao) ORDER BY data"
        return con.cursor().execute(query).fetchall()

def get_admin_dashboard_kpis():
    with sqlite3.connect(DB_NAME) as con:
        cur = con.cursor()
        tu = cur.execute("SELECT COUNT(*) FROM usuarios_sistema").fetchone()[0]
        tt = cur.execute("SELECT COUNT(*) FROM tecnicos").fetchone()[0]
        tc = cur.execute("SELECT COUNT(*) FROM cabos WHERE status='Em Estoque'").fetchone()[0]
        veg = cur.execute("SELECT SUM(quantidade_total * valor_medio_unitario) FROM estoque_geral_compras").fetchone()[0]
    return {"usuarios": tu, "tecnicos": tt, "cabos_estoque": tc, "valor_geral": veg or 0.0}

def get_kpi_valor_em_posse():
    with sqlite3.connect(DB_NAME) as con:
        r = con.cursor().execute("SELECT SUM(pc.valor_unitario) FROM cabos c JOIN produtos_catalogo pc ON c.sap = pc.cod_produto WHERE c.status = 'Com Técnico'").fetchone()[0]
        return r or 0.0

def get_ranking_tecnicos_completo():
    with sqlite3.connect(DB_NAME) as con:
        query = "SELECT t.nome, COUNT(DISTINCT c.id) as em_posse, COUNT(DISTINCT m.id) as consumido_30d FROM tecnicos t LEFT JOIN cabos c ON t.id = c.tecnico_id AND c.status = 'Com Técnico' LEFT JOIN movimentacoes m ON t.id = m.tecnico_id AND m.tipo_movimentacao = 'Descarte' AND m.data_movimentacao >= date('now', '-30 days') GROUP BY t.id ORDER BY consumido_30d DESC LIMIT 10"
        return con.cursor().execute(query).fetchall()

def get_previsao_esgotamento():
    with sqlite3.connect(DB_NAME) as con:
        cur = con.cursor()
        est = {r[0]: r[1] for r in cur.execute("SELECT sap, COUNT(*) FROM cabos WHERE status='Em Estoque' GROUP BY sap").fetchall()}
        sai = {r[0]: r[1] for r in cur.execute("SELECT c.sap, COUNT(*) FROM movimentacoes m JOIN cabos c ON m.cabo_id=c.id WHERE m.tipo_movimentacao='Saída' AND m.data_movimentacao >= date('now', '-30 days') GROUP BY c.sap").fetchall()}
        des = {r[0]: r[1] for r in cur.execute("SELECT cod_produto, descricao FROM produtos_catalogo").fetchall()}
        res = []
        for s in (set(est.keys()) | set(sai.keys())):
            q_est, q_sai = est.get(s, 0), sai.get(s, 0)
            md = q_sai / 30.0
            dias = int(q_est / md) if md > 0 else 9999
            nome = des.get(s, CABOS_CONFIG.get(s, {}).get('nome', f"SAP {s}"))
            res.append({"sap": s, "nome": nome, "estoque": q_est, "media_diaria": round(md, 2), "dias_restantes": dias})
        return sorted(res, key=lambda x: x['dias_restantes'])

# --- FUNÇÕES BÁSICAS ---
def check_numero_caixa_exists(n):
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute("SELECT id FROM cabos WHERE numero_caixa=?", (n,)).fetchone() is not None

def create_cabo(n, l, s, t, i, tot, d, usuario_log="Sistema"):
    try:
        with sqlite3.connect(DB_NAME) as con: con.cursor().execute("INSERT INTO cabos (numero_caixa, lote, sap, tipo_cabo, metragem_inicial, metragem_total, status, data_cadastro, usuario_criador) VALUES (?,?,?,?,?,?,?,?,?)", (n,l,s,t,i,tot,"Em Estoque",d,usuario_log))
    except sqlite3.IntegrityError: raise ValueError("Caixa existe.")

def delete_cabo_id(cid, usuario_log="Sistema"):
    with sqlite3.connect(DB_NAME) as con:
        con.execute("DELETE FROM movimentacoes WHERE cabo_id=?", (cid,))
        con.execute("DELETE FROM cabos WHERE id=?", (cid,))
    registrar_log_seguranca(usuario_log, "EXCLUIR_CABO", f"Excluiu manualmente o cabo ID {cid}")

def get_cabos(filtro_caixa=None, filtro_lote=None, filtro_sap=None):
    q = "SELECT c.id, c.numero_caixa, c.lote, c.sap, c.tipo_cabo, c.metragem_total, c.metragem_inicial, c.status, t.nome, c.data_cadastro, c.usuario_criador FROM cabos c LEFT JOIN tecnicos t ON c.tecnico_id=t.id"
    p, cond = [], []
    
    if filtro_caixa: 
        cond.append("c.numero_caixa LIKE ?")
        p.append(f"%{filtro_caixa}%")
    
    if filtro_lote: 
        cond.append("c.lote LIKE ?")
        p.append(f"%{filtro_lote}%")
        
    if filtro_sap and filtro_sap != "TODOS":
        cond.append("c.sap = ?")
        p.append(filtro_sap)
        
    if cond: 
        q += " WHERE " + " AND ".join(cond)
        
    q += " ORDER BY c.id DESC"
    
    with sqlite3.connect(DB_NAME) as con: 
        return con.cursor().execute(q, p).fetchall()

def get_cabos_config_com_nomes_catalogo():
    sc = list(CABOS_CONFIG.keys())
    if not sc: return []
    ph = ",".join("?" * len(sc))
    try:
        with sqlite3.connect(DB_NAME) as con:
            res = con.cursor().execute(f"SELECT cod_produto, descricao FROM produtos_catalogo WHERE cod_produto IN ({ph})", sc).fetchall()
            nc = {r[0]: r[1] for r in res}
        return [(s, nc.get(s, CABOS_CONFIG[s]['nome'])) for s in sc]
    except: return [(s, CABOS_CONFIG[s]['nome']) for s in sc]

def sincronizar_catalogo_com_cabos_config():
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lst = [(k, v['nome'], None, None, 0.0, now, "Sistema") for k, v in CABOS_CONFIG.items()]
    try:
        with sqlite3.connect(DB_NAME) as con: con.cursor().executemany("INSERT INTO produtos_catalogo (cod_produto, descricao, ncm_sh, cfop, valor_unitario, data_primeiro_cadastro, usuario_criador) VALUES (?,?,?,?,?,?,?) ON CONFLICT(cod_produto) DO NOTHING", lst)
    except: pass

def create_tecnico(n, m, d, usuario_log="Sistema"):
    try:
        with sqlite3.connect(DB_NAME) as con: con.cursor().execute("INSERT INTO tecnicos (nome, matricula, data_cadastro, usuario_criador) VALUES (?,?,?,?)", (n,m.upper(),d,usuario_log))
    except sqlite3.IntegrityError: raise ValueError("Matrícula existe.")

def get_tecnicos(f=None):
    q = "SELECT t.id, t.nome, t.matricula, COUNT(c.id) as caixas, t.usuario_criador FROM tecnicos t LEFT JOIN cabos c ON t.id=c.tecnico_id AND c.status='Com Técnico'"
    p = []
    if f: q += " WHERE (t.nome LIKE ? OR t.matricula LIKE ?)"; p.extend([f"%{f}%", f"%{f}%"])
    q += " GROUP BY t.id, t.nome, t.matricula, t.usuario_criador ORDER BY t.nome"
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute(q, p).fetchall()

def update_tecnico(tid, n, m):
    try:
        with sqlite3.connect(DB_NAME) as con: con.cursor().execute("UPDATE tecnicos SET nome=?, matricula=? WHERE id=?", (n,m,tid))
    except: raise ValueError("Matrícula duplicada.")

def delete_tecnico(tid):
    with sqlite3.connect(DB_NAME) as con: con.executescript(f"UPDATE cabos SET tecnico_id=NULL WHERE tecnico_id={tid}; UPDATE movimentacoes SET tecnico_id=NULL WHERE tecnico_id={tid}; UPDATE ajustes_estoque_tecnico SET tecnico_id=NULL WHERE tecnico_id={tid}; DELETE FROM tecnicos WHERE id={tid};")

def get_tecnico_details_admin(tid):
    with sqlite3.connect(DB_NAME) as con:
        c = con.cursor()
        i = c.execute("SELECT nome, matricula, data_cadastro FROM tecnicos WHERE id=?", (tid,)).fetchone()
        if not i: return None
        cx = c.execute("SELECT sap, tipo_cabo, COUNT(id), SUM(metragem_total) FROM cabos WHERE tecnico_id=? AND status='Com Técnico' GROUP BY sap, tipo_cabo", (tid,)).fetchall()
        aj = c.execute("SELECT sap, SUM(metragem_ajuste) FROM ajustes_estoque_tecnico WHERE tecnico_id=? GROUP BY sap", (tid,)).fetchall()
        de = c.execute("SELECT c.numero_caixa, c.tipo_cabo, m.data_movimentacao FROM movimentacoes m JOIN cabos c ON m.cabo_id=c.id WHERE m.tecnico_id=? AND m.tipo_movimentacao='Descarte' ORDER BY m.data_movimentacao DESC", (tid,)).fetchall()
    return {"info": i, "caixas_fisicas": cx, "ajustes": aj, "descartes": de}

def get_tecnico_by_matricula(m):
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute("SELECT id, nome FROM tecnicos WHERE matricula=?", (m.upper(),)).fetchone()

def get_cabo_by_numero(n):
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute("SELECT id, tipo_cabo, metragem_total, status, sap FROM cabos WHERE numero_caixa=?", (n,)).fetchone()

def get_cabo_para_retorno(n):
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute("SELECT c.status, t.nome, c.metragem_total FROM cabos c LEFT JOIN tecnicos t ON c.tecnico_id=t.id WHERE c.numero_caixa=?", (n,)).fetchone()

def atribuir_cabo_tecnico(cursor, cid, tid, usuario_log="Sistema"):
    cursor.execute("UPDATE cabos SET status='Com Técnico', tecnico_id=? WHERE id=?", (tid, cid))
    cursor.execute("INSERT INTO movimentacoes (cabo_id, tecnico_id, tipo_movimentacao, data_movimentacao, usuario_responsavel) VALUES (?, ?, 'Saída', ?, ?)", (cid, tid, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), usuario_log))

def movimentar_cabo(tm, nc, usuario_log="Sistema"):
    with sqlite3.connect(DB_NAME) as con:
        cur = con.cursor()
        c = cur.execute("SELECT id, status, tecnico_id, sap, metragem_total FROM cabos WHERE numero_caixa=?", (nc,)).fetchone()
        if not c: raise ValueError("Não encontrado.")
        cid, st, tid, sap, mt = c
        if tm=="devolucao":
            if st!="Com Técnico": raise ValueError("Não está com técnico.")
            movimentar_estoque_geral(cur, sap, mt, "entrada_manual", f"Devolução {nc}", usuario_log)
            cur.execute("UPDATE cabos SET status='Em Estoque', tecnico_id=NULL WHERE id=?", (cid,))
            msg="Devolvido."
        elif tm=="descarte":
            if st!="Com Técnico": raise ValueError("Deve estar com técnico.")
            cur.execute("UPDATE cabos SET status='Descartado' WHERE id=?", (cid,))
            msg="Descartado."
        cur.execute("INSERT INTO movimentacoes (cabo_id, tecnico_id, tipo_movimentacao, data_movimentacao, usuario_responsavel) VALUES (?, ?, ?, ?, ?)", (cid, tid, tm.capitalize(), datetime.now().strftime("%Y-%m-%d %H:%M:%S"), usuario_log))
        return msg

def realizar_devolucao_detalhada(numero_caixa, metragem_retorno, condicao, usuario_log="Sistema"):
    with sqlite3.connect(DB_NAME) as con:
        cur = con.cursor()
        cabo = cur.execute("SELECT id, sap, metragem_total, status, tecnico_id FROM cabos WHERE numero_caixa=?", (numero_caixa,)).fetchone()
        if not cabo: raise ValueError("Caixa não encontrada no sistema.")
        cid, sap, metragem_saida, status, tid = cabo

        if status != "Com Técnico": raise ValueError("Esta caixa não consta como 'Com Técnico'.")

        novo_status = ""
        metragem_final_caixa = 0
        tipo_mov = ""
        
        if condicao in ["Sucata/Lixo", "Baixa Total"]:
            novo_status = "Descartado"
            metragem_final_caixa = 0 
            tipo_mov = "Descarte"
        else:
            novo_status = "Em Estoque"
            metragem_final_caixa = metragem_retorno
            tipo_mov = "Devolução"
            movimentar_estoque_geral(cur, sap, metragem_retorno, "entrada_manual", f"Retorno {numero_caixa} ({condicao})", usuario_log)

        cur.execute("""UPDATE cabos SET status=?, metragem_total=?, tecnico_id=NULL WHERE id=?""", (novo_status, metragem_final_caixa, cid))

        cur.execute("""INSERT INTO movimentacoes (cabo_id, tecnico_id, tipo_movimentacao, data_movimentacao, usuario_responsavel) VALUES (?, ?, ?, ?, ?)""", (cid, tid, tipo_mov, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), usuario_log))

        return f"Processado! Caixa {numero_caixa} definida como '{novo_status}'."

def create_ajuste_manual(tid, sap, mt, obs, dt, usuario_log="Sistema"):
    with sqlite3.connect(DB_NAME) as con: con.cursor().execute("INSERT INTO ajustes_estoque_tecnico (tecnico_id, sap, metragem_ajuste, observacao, data_ajuste, usuario_responsavel) VALUES (?,?,?,?,?,?)", (tid, sap, mt, obs, dt, usuario_log))

def get_movimentacoes_recentes(limit=50):
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute("SELECT m.data_movimentacao, c.numero_caixa, c.tipo_cabo, m.tipo_movimentacao, t.nome, m.usuario_responsavel FROM movimentacoes m JOIN cabos c ON m.cabo_id=c.id LEFT JOIN tecnicos t ON m.tecnico_id=t.id ORDER BY m.data_movimentacao DESC LIMIT ?", (limit,)).fetchall()

def get_cabos_com_tecnico(tid):
    try:
        with sqlite3.connect(DB_NAME) as con:
            r = con.cursor().execute("SELECT numero_caixa, tipo_cabo, metragem_total, sap FROM cabos WHERE tecnico_id=? AND status='Com Técnico'", (tid,)).fetchall()
            return {"lista": r, "total_caixas": len(r), "total_metros": sum(x[2] for x in r)}
    except: return {"lista": [], "total_caixas": 0, "total_metros": 0}

def importar_cabos_excel_db(l, usuario_log="Sistema"):
    s,f=0,0
    with sqlite3.connect(DB_NAME) as con:
        for c in l:
            try: con.cursor().execute("INSERT INTO cabos (numero_caixa, lote, sap, tipo_cabo, metragem_inicial, metragem_total, status, data_cadastro, usuario_criador) VALUES (?,?,?,?,?,?,?,?,?)", c+(usuario_log,)); s+=1
            except: f+=1
    return s,f

def importar_tecnicos_excel_db(l, usuario_log="Sistema"):
    s,f=0,0
    with sqlite3.connect(DB_NAME) as con:
        for t in l:
            try: con.cursor().execute("INSERT INTO tecnicos (nome, matricula, data_cadastro, usuario_criador) VALUES (?,?,?,?)", t+(usuario_log,)); s+=1
            except: f+=1
    return s,f

def get_dataframes_for_export():
    with sqlite3.connect(DB_NAME) as con: return pd.read_sql_query("SELECT * FROM cabos", con), pd.read_sql_query("SELECT * FROM tecnicos", con), pd.read_sql_query("SELECT * FROM ajustes_estoque_tecnico", con)

def get_dataframes_for_tecnico_export(tid):
    with sqlite3.connect(DB_NAME) as con: return pd.read_sql_query("SELECT * FROM tecnicos WHERE id=?", con, params=(tid,)), pd.read_sql_query("SELECT * FROM cabos WHERE tecnico_id=? AND status='Com Técnico'", con, params=(tid,)), pd.read_sql_query("SELECT * FROM movimentacoes WHERE tecnico_id=? AND tipo_movimentacao='Descarte'", con, params=(tid,))

def get_fornecedores_dropdown():
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute("SELECT id, nome_fantasia, cnpj FROM fornecedores ORDER BY nome_fantasia").fetchall()

def get_fornecedores_tabela():
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute("SELECT id, nome_fantasia, cnpj, contato_pessoa, usuario_criador FROM fornecedores ORDER BY nome_fantasia").fetchall()

def get_fornecedor_details(fid):
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute("SELECT cnpj, endereco FROM fornecedores WHERE id=?", (fid,)).fetchone()

def create_fornecedor(d, usuario_log="Sistema"):
    try:
        with sqlite3.connect(DB_NAME) as con: con.cursor().execute("INSERT INTO fornecedores (nome_fantasia, razao_social, cnpj, endereco, contato_pessoa, contato_telefone, contato_email, data_cadastro, usuario_criador) VALUES (?,?,?,?,?,?,?,?,?)", d+(usuario_log,))
    except: raise ValueError("CNPJ duplicado")

def get_notas_fiscais(filtro_numero, filtro_chave, filtro_reserva):
    q = "SELECT h.id, h.data_entrada_sistema, h.data_emissao, h.numero_nf, h.serie, f.nome_fantasia, h.reserva, h.valor_total_nota, h.status, h.usuario_responsavel FROM notas_fiscais_header h JOIN fornecedores f ON h.fornecedor_id=f.id WHERE 1=1"
    p=[]
    if filtro_numero: q+=" AND h.numero_nf LIKE ?"; p.append(f"%{filtro_numero}%")
    if filtro_chave: q+=" AND h.chave_acesso LIKE ?"; p.append(f"%{filtro_chave}%")
    if filtro_reserva: q+=" AND h.reserva LIKE ?"; p.append(f"%{filtro_reserva}%")
    q+=" ORDER BY h.data_entrada_sistema DESC"
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute(q,p).fetchall()

def get_itens_nota(nid):
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute("SELECT cod_produto_manual, descricao, quantidade, valor_unitario, valor_total_item FROM notas_fiscais_itens WHERE nota_id=?", (nid,)).fetchall()

def get_nota_for_edit(nid):
    with sqlite3.connect(DB_NAME) as con:
        h = con.cursor().execute("SELECT fornecedor_id, numero_nf, serie, chave_acesso, data_emissao, reserva FROM notas_fiscais_header WHERE id=?", (nid,)).fetchone()
        i = con.cursor().execute("SELECT cod_produto_manual, descricao, ncm_sh, cfop, quantidade, valor_unitario, valor_icms FROM notas_fiscais_itens WHERE nota_id=?", (nid,)).fetchall()
        return h, i

def salvar_nota_fiscal_db(h, i, eid=None, usuario_log="Sistema"):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(DB_NAME) as con:
        cur = con.cursor()
        if eid:
            ant = cur.execute("SELECT produto_catalogo_id, quantidade FROM notas_fiscais_itens WHERE nota_id=?", (eid,)).fetchall()
            for pid, qtd in ant:
                if pid: cur.execute("UPDATE estoque_geral_compras SET quantidade_total = quantidade_total - ? WHERE produto_catalogo_id = ?", (qtd, pid))
            cur.execute("DELETE FROM notas_fiscais_itens WHERE nota_id=?", (eid,))
            cur.execute("UPDATE notas_fiscais_header SET numero_nf=?, serie=?, chave_acesso=?, fornecedor_id=?, data_emissao=?, valor_total_nota=?, reserva=?, usuario_responsavel=? WHERE id=?", (h['numero_nf'], h['serie'], h['chave_acesso'], h['fornecedor_id'], h['data_emissao'], h['valor_total_nota'], h.get('reserva'), usuario_log, eid))
            nid = eid
        else:
            cur.execute("INSERT INTO notas_fiscais_header (numero_nf, serie, chave_acesso, fornecedor_id, data_emissao, data_entrada_sistema, valor_total_nota, status, reserva, usuario_responsavel) VALUES (?,?,?,?,?,?,?,?,?,?)", (h['numero_nf'], h['serie'], h['chave_acesso'], h['fornecedor_id'], h['data_emissao'], now, h['valor_total_nota'], 'FINALIZADA', h.get('reserva'), usuario_log))
            nid = cur.lastrowid
        for item in i:
            pid = None
            if item['cod_produto']:
                res = cur.execute("SELECT id FROM produtos_catalogo WHERE cod_produto=?", (item['cod_produto'],)).fetchone()
                if res: 
                    pid = res[0]
                    cur.execute("UPDATE produtos_catalogo SET valor_unitario = ? WHERE id = ?", (item['valor_unitario'], pid))
                else: 
                    cur.execute("INSERT INTO produtos_catalogo (cod_produto, descricao, ncm_sh, cfop, data_primeiro_cadastro, valor_unitario, usuario_criador) VALUES (?,?,?,?,?,?,?)", (item['cod_produto'], item['descricao'], item['ncm_sh'], item['cfop'], now, item['valor_unitario'], usuario_log))
                    pid = cur.lastrowid
            cur.execute("INSERT INTO notas_fiscais_itens (nota_id, produto_catalogo_id, cod_produto_manual, descricao, ncm_sh, cfop, quantidade, valor_unitario, valor_total_item, valor_icms) VALUES (?,?,?,?,?,?,?,?,?,?)", (nid, pid, item['cod_produto'], item['descricao'], item['ncm_sh'], item['cfop'], item['quantidade'], item['valor_unitario'], item['valor_total_item'], item['valor_icms']))
            if pid:
                est = cur.execute("SELECT id, quantidade_total, valor_medio_unitario FROM estoque_geral_compras WHERE produto_catalogo_id=?", (pid,)).fetchone()
                qe, ve = item['quantidade'], item['valor_unitario']
                if est:
                    eid_est, qa, va = est
                    nq = qa + qe
                    nv = ((qa*va) + (qe*ve))/nq if nq>0 else 0
                    cur.execute("UPDATE estoque_geral_compras SET quantidade_total=?, valor_medio_unitario=?, data_ultima_entrada=? WHERE id=?", (nq, nv, now, eid_est))
                else:
                    cur.execute("INSERT INTO estoque_geral_compras (produto_catalogo_id, quantidade_total, valor_medio_unitario, data_ultima_entrada) VALUES (?,?,?,?)", (pid, qe, ve, now))

def cadastrar_item_catalogo(c, d, n, cf, v, usuario_log="Sistema"):
    try: 
        with sqlite3.connect(DB_NAME) as con: con.cursor().execute("INSERT INTO produtos_catalogo (cod_produto, descricao, ncm_sh, cfop, valor_unitario, data_primeiro_cadastro, usuario_criador) VALUES (?,?,?,?,?,?,?)", (c, d, n, cf, v, datetime.now().strftime("%Y-%m-%d"), usuario_log))
    except: raise ValueError("Produto existe")

def update_item_catalogo(c, d, n, cf, v):
    with sqlite3.connect(DB_NAME) as con: con.cursor().execute("UPDATE produtos_catalogo SET descricao=?, ncm_sh=?, cfop=?, valor_unitario=? WHERE cod_produto=?", (d, n, cf, v, c))

def delete_item_catalogo(c):
    with sqlite3.connect(DB_NAME) as con:
        cur = con.cursor()
        pid = cur.execute("SELECT id FROM produtos_catalogo WHERE cod_produto=?", (c,)).fetchone()
        if not pid: raise ValueError("404")
        cur.execute("DELETE FROM estoque_geral_compras WHERE produto_catalogo_id=?", (pid[0],)); cur.execute("DELETE FROM produtos_catalogo WHERE id=?", (pid[0],))

def get_produto_catalogo(c):
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute("SELECT descricao, ncm_sh, cfop, valor_unitario FROM produtos_catalogo WHERE cod_produto=?", (c,)).fetchone()

def get_item_catalogo_details(c):
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute("SELECT cod_produto, descricao, ncm_sh, cfop, valor_unitario FROM produtos_catalogo WHERE cod_produto=?", (c,)).fetchone()

def get_estoque_geral(filtro_texto=None):
    # Esta query pega TUDO, sem limite de linhas
    q = """
        SELECT 
            pc.cod_produto, 
            pc.descricao, 
            egc.quantidade_total, 
            egc.valor_medio_unitario, 
            egc.data_ultima_entrada, 
            pc.valor_unitario 
        FROM produtos_catalogo pc 
        LEFT JOIN estoque_geral_compras egc ON pc.id=egc.produto_catalogo_id
    """
    
    # Aplica filtro se você digitou algo na busca
    if filtro_texto: 
        q += f" WHERE pc.cod_produto LIKE '%{filtro_texto}%' OR pc.descricao LIKE '%{filtro_texto}%'"
    
    q += " ORDER BY pc.descricao" # Ordena por nome, traz TUDO (sem LIMIT)
    
    with sqlite3.connect(DB_NAME) as con: 
        return con.cursor().execute(q).fetchall()

def get_historico_geral():
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute("SELECT data_hora, nome_item, cod_produto, tipo_movimento, quantidade_movimentada, quantidade_antes, quantidade_depois, observacao, usuario_responsavel FROM movimentacoes_geral ORDER BY data_hora DESC").fetchall()

def movimentar_estoque_geral(cur, cod, qtd, tipo, obs, usuario_log="Sistema"):
    prod = cur.execute("SELECT id, descricao, valor_unitario FROM produtos_catalogo WHERE cod_produto=?", (cod,)).fetchone()
    if not prod: raise ValueError(f"Produto {cod} não existe no Catálogo. Cadastre-o primeiro.")
    pid, nome, vlr = prod
    est = cur.execute("SELECT id, quantidade_total, valor_medio_unitario FROM estoque_geral_compras WHERE produto_catalogo_id=?", (pid,)).fetchone()
    eid, qa, va = est if est else (None, 0.0, 0.0)
    nq = qa + qtd if "entrada" in tipo else qa - qtd
    if nq < 0: raise ValueError(f"Saldo insuficiente para '{nome}'. Atual: {qa}, Tentativa: {qtd}")
    if eid: cur.execute("UPDATE estoque_geral_compras SET quantidade_total=? WHERE id=?", (nq, eid))
    else: cur.execute("INSERT INTO estoque_geral_compras (produto_catalogo_id, quantidade_total, valor_medio_unitario) VALUES (?,?,?)", (pid, nq, vlr or 0))
    cur.execute("INSERT INTO movimentacoes_geral (produto_catalogo_id, cod_produto, nome_item, tipo_movimento, quantidade_movimentada, quantidade_antes, quantidade_depois, observacao, data_hora, usuario_responsavel) VALUES (?,?,?,?,?,?,?,?,?,?)", (pid, cod, nome, tipo, qtd, qa, nq, obs, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), usuario_log))
    return True, "Movimentação realizada com sucesso!"

def importar_ajustes_batch(ajustes, obs_base, usuario_log="Sistema"):
    sucessos = 0; erros = []
    with sqlite3.connect(DB_NAME) as con:
        cur = con.cursor()
        for sap, qtd, detalhe in ajustes:
            try:
                tipo = "entrada_manual" if qtd >= 0 else "saida_manual"
                qtd_abs = abs(qtd)
                obs_final = f"{obs_base} {detalhe}"
                movimentar_estoque_geral(cur, sap, qtd_abs, tipo, obs_final, usuario_log); sucessos += 1
            except ValueError as ve: erros.append(f"SAP {sap}: {str(ve)}")
            except Exception as e: erros.append(f"SAP {sap}: Erro desconhecido ({str(e)})")
    return sucessos, erros

def get_detalhes_notas_selecionadas(ids_notas):
    if not ids_notas: return pd.DataFrame()
    placeholders = ",".join("?" * len(ids_notas))
    query = f"SELECT h.numero_nf, h.serie, h.data_emissao, f.nome_fantasia as fornecedor, h.chave_acesso, i.cod_produto_manual as cod_produto, i.descricao, i.ncm_sh, i.cfop, i.quantidade, i.valor_unitario, i.valor_total_item, i.valor_icms FROM notas_fiscais_header h JOIN notas_fiscais_itens i ON h.id = i.nota_id JOIN fornecedores f ON h.fornecedor_id = f.id WHERE h.id IN ({placeholders}) ORDER BY h.data_emissao DESC"
    with sqlite3.connect(DB_NAME) as con: return pd.read_sql_query(query, con, params=ids_notas)

def importar_catalogo_excel_db(i, usuario_log="Sistema"):
    s, f = 0, 0
    with sqlite3.connect(DB_NAME) as con:
        for it in i:
            try: con.cursor().execute("INSERT INTO produtos_catalogo (cod_produto, descricao, ncm_sh, cfop, valor_unitario, data_primeiro_cadastro, usuario_criador) VALUES (?,?,?,?,?,?,?)", it+(usuario_log,)); s+=1
            except: f+=1
    return s, f

# No arquivo database.py

# Em database.py, apague a função 'get_estoque_geral_for_export' antiga e cole esta:

def get_estoque_geral_for_export(filtro_texto=None):
    """
    Exporta o estoque COMPLETO (SAP, Descrição, Qtd, Valor) para Excel.
    """
    # Esta query faz o JOIN completo para pegar o Código SAP (cod_produto)
    q = """
    SELECT 
        pc.cod_produto as 'Código SAP', 
        pc.descricao as 'Descrição do Produto', 
        IFNULL(egc.quantidade_total, 0) as 'Quantidade', 
        IFNULL(egc.valor_medio_unitario, 0) as 'Valor Unitário', 
        (IFNULL(egc.quantidade_total, 0) * IFNULL(egc.valor_medio_unitario, 0)) as 'Valor Total',
        egc.data_ultima_entrada as 'Última Entrada'
    FROM produtos_catalogo pc 
    LEFT JOIN estoque_geral_compras egc ON pc.id = egc.produto_catalogo_id
    WHERE 1=1
    """
    
    # Mantém seu filtro, se houver
    if filtro_texto: 
        q += f" AND (pc.cod_produto LIKE '%{filtro_texto}%' OR pc.descricao LIKE '%{filtro_texto}%')"
    
    q += " ORDER BY pc.descricao"
    
    # Executa e retorna para o Pandas criar o Excel
    with sqlite3.connect(DB_NAME) as con: 
        return pd.read_sql_query(q, con)

def get_auditoria_for_export(tid, tp, di, df):
    q = "SELECT m.data_movimentacao, c.numero_caixa, c.tipo_cabo, m.tipo_movimentacao, t.nome, m.usuario_responsavel FROM movimentacoes m JOIN cabos c ON m.cabo_id=c.id LEFT JOIN tecnicos t ON m.tecnico_id=t.id WHERE 1=1"
    p = []
    if tid and tid!="TODOS": q+=" AND m.tecnico_id=?"; p.append(tid)
    if tp and tp!="TODOS": q+=" AND m.tipo_movimentacao=?"; p.append(tp)
    if di: q+=" AND DATE(m.data_movimentacao)>=?"; p.append(di)
    if df: q+=" AND DATE(m.data_movimentacao)<=?"; p.append(df)
    q+=" ORDER BY m.data_movimentacao DESC"
    with sqlite3.connect(DB_NAME) as con: return pd.read_sql_query(q, con, params=p)

def get_lote_details(l):
    with sqlite3.connect(DB_NAME) as con:
        cur = con.cursor()
        t = cur.execute("SELECT COUNT(id) FROM cabos WHERE lote=?", (l,)).fetchone()[0]
        e = cur.execute("SELECT COUNT(id) FROM cabos WHERE lote=? AND status='Em Estoque'", (l,)).fetchone()[0]
        tc = cur.execute("SELECT COUNT(id) FROM cabos WHERE lote=? AND status='Com Técnico'", (l,)).fetchone()[0]
        d = cur.execute("SELECT COUNT(id) FROM cabos WHERE lote=? AND status='Descartado'", (l,)).fetchone()[0]
        st = cur.execute("SELECT c.numero_caixa, c.status, t.nome FROM cabos c LEFT JOIN tecnicos t ON c.tecnico_id=t.id WHERE c.lote=? AND c.status!='Descartado'", (l,)).fetchall()
        h = cur.execute("SELECT c.numero_caixa, t.nome, m.data_movimentacao FROM movimentacoes m JOIN cabos c ON m.cabo_id=c.id LEFT JOIN tecnicos t ON m.tecnico_id=t.id WHERE c.lote=? AND m.tipo_movimentacao='Descarte'", (l,)).fetchall()
    return {'total': t, 'estoque': e, 'tecnicos': tc, 'descartados': d}, st, h

def get_saidas_do_dia_for_export():
    with sqlite3.connect(DB_NAME) as con: return pd.read_sql_query("SELECT m.data_movimentacao, t.nome, t.matricula, c.numero_caixa, c.sap, c.tipo_cabo, c.metragem_total, m.usuario_responsavel FROM movimentacoes m JOIN cabos c ON m.cabo_id=c.id LEFT JOIN tecnicos t ON m.tecnico_id=t.id WHERE m.tipo_movimentacao='Saída' AND DATE(m.data_movimentacao)=DATE('now', 'localtime')", con)

def backup_db(p): shutil.copyfile(DB_NAME, p)

def restore_db(p): shutil.copyfile(p, DB_NAME)

def reset_cabos_db():
    with sqlite3.connect(DB_NAME) as con: con.executescript("DELETE FROM movimentacoes; DELETE FROM ajustes_estoque_tecnico; DELETE FROM cabos;")

def reset_tecnicos_db():
    with sqlite3.connect(DB_NAME) as con: con.executescript("UPDATE cabos SET tecnico_id=NULL; DELETE FROM movimentacoes WHERE tecnico_id IS NOT NULL; DELETE FROM ajustes_estoque_tecnico; DELETE FROM tecnicos;")

def get_notas_fiscais_for_export(filtro_numero, filtro_chave, filtro_reserva):
    with sqlite3.connect(DB_NAME) as con: return pd.read_sql_query("SELECT * FROM notas_fiscais_header", con)

def get_tecnicos_dropdown():
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute("SELECT id, nome, matricula FROM tecnicos ORDER BY nome").fetchall()

def get_lotes_dropdown():
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute("SELECT DISTINCT lote FROM cabos WHERE lote IS NOT NULL AND lote != '' ORDER BY lote").fetchall()

def get_ajustes_admin():
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute("SELECT t.nome, a.sap, a.metragem_ajuste, a.observacao, a.data_ajuste, a.usuario_responsavel FROM ajustes_estoque_tecnico a LEFT JOIN tecnicos t ON a.tecnico_id=t.id ORDER BY a.data_ajuste DESC").fetchall()

# --- FUNÇÃO NOVA: VERIFICAR DUPLICIDADE DE NOTA ---
def check_nota_existe(chave_acesso, numero_nf, serie, fornecedor_id):
    """
    Verifica se existe uma nota com a mesma Chave de Acesso 
    OU com a mesma combinação de Fornecedor + Número + Série.
    Retorna o ID da nota se existir, ou None se não existir.
    """
    try:
        with sqlite3.connect(DB_NAME) as con:
            cur = con.cursor()
            
            # 1. Verifica pela Chave de Acesso (Exata)
            if chave_acesso:
                res_chave = cur.execute("SELECT id FROM notas_fiscais_header WHERE chave_acesso = ?", (chave_acesso,)).fetchone()
                if res_chave:
                    return res_chave[0] # Retorna o ID encontrado
            
            # 2. Verifica pela combinação Fornecedor + Número + Série (Lógica de Negócio)
            query_logica = """
                SELECT id FROM notas_fiscais_header 
                WHERE fornecedor_id = ? AND numero_nf = ? AND serie = ?
            """
            res_logica = cur.execute(query_logica, (fornecedor_id, numero_nf, serie)).fetchone()
            if res_logica:
                return res_logica[0]
                
        return None
    except Exception as e:
        logging.error(f"Erro ao verificar nota existente: {e}")
        return None
    # --- ADICIONE ISTO NO FINAL DO ARQUIVO database.py ---

def check_nota_existe(chave_acesso, numero_nf, serie, fornecedor_id):
    """
    Verifica se existe uma nota com a mesma Chave de Acesso 
    OU com a mesma combinação de Fornecedor + Número + Série.
    Retorna o ID da nota se existir, ou None se não existir.
    """
    try:
        with sqlite3.connect(DB_NAME) as con:
            cur = con.cursor()
            
            # 1. Verifica pela Chave de Acesso (Exata)
            if chave_acesso:
                res_chave = cur.execute("SELECT id FROM notas_fiscais_header WHERE chave_acesso = ?", (chave_acesso,)).fetchone()
                if res_chave:
                    return res_chave[0] # Retorna o ID encontrado
            
            # 2. Verifica pela combinação Fornecedor + Número + Série (Lógica de Negócio)
            # Isso evita duplicidade mesmo se a chave for digitada errada
            query_logica = """
                SELECT id FROM notas_fiscais_header 
                WHERE fornecedor_id = ? AND numero_nf = ? AND serie = ?
            """
            res_logica = cur.execute(query_logica, (fornecedor_id, numero_nf, serie)).fetchone()
            if res_logica:
                return res_logica[0]
                
        return None
    except Exception as e:
        logging.error(f"Erro ao verificar nota existente: {e}")
        return None
    # --- ADICIONE ISTO NO FINAL DO ARQUIVO database.py ---

def search_auditoria(tid, tp, di, df):
    q = "SELECT m.data_movimentacao, c.numero_caixa, c.tipo_cabo, m.tipo_movimentacao, t.nome, m.usuario_responsavel FROM movimentacoes m JOIN cabos c ON m.cabo_id=c.id LEFT JOIN tecnicos t ON m.tecnico_id=t.id WHERE 1=1"
    p = []
    if tid and tid!="TODOS": q+=" AND m.tecnico_id=?"; p.append(tid)
    if tp and tp!="TODOS": q+=" AND m.tipo_movimentacao=?"; p.append(tp)
    if di: q+=" AND DATE(m.data_movimentacao)>=?"; p.append(di)
    if df: q+=" AND DATE(m.data_movimentacao)<=?"; p.append(df)
    q+=" ORDER BY m.data_movimentacao DESC"
    with sqlite3.connect(DB_NAME) as con: return con.cursor().execute(q, p).fetchall()

def get_auditoria_for_export(tid, tp, di, df):
    q = "SELECT m.data_movimentacao, c.numero_caixa, c.tipo_cabo, m.tipo_movimentacao, t.nome, m.usuario_responsavel FROM movimentacoes m JOIN cabos c ON m.cabo_id=c.id LEFT JOIN tecnicos t ON m.tecnico_id=t.id WHERE 1=1"
    p = []
    if tid and tid!="TODOS": q+=" AND m.tecnico_id=?"; p.append(tid)
    if tp and tp!="TODOS": q+=" AND m.tipo_movimentacao=?"; p.append(tp)
    if di: q+=" AND DATE(m.data_movimentacao)>=?"; p.append(di)
    if df: q+=" AND DATE(m.data_movimentacao)<=?"; p.append(df)
    q+=" ORDER BY m.data_movimentacao DESC"
    with sqlite3.connect(DB_NAME) as con: return pd.read_sql_query(q, con, params=p)