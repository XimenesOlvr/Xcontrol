# /SysCabo/ui_components/tab_movimentacao.py
# VERSÃO V43.0 - LAYOUT PADRONIZADO E BOTÃO FIXO
# - Reorganização visual: Inputs -> Status -> Painel Azul (Dados + Estoque + Botão).
# - Botão "Confirmar Saída" movido para dentro do container do técnico para garantir visibilidade.
# - Padronização dos cards de estoque.

import flet as ft
from flet import FilePickerResultEvent 
import pandas as pd 
import os 
from datetime import datetime
import logging
import sqlite3 

import database # Nosso "motor"

# =============================================================================
# CONFIGURAÇÕES E ESTADO
# =============================================================================

DASH_CONFIG = {
    "22066906": {"titulo": "COAXIAL PT CX",     "max": 3},
    "22026223": {"titulo": "COAXIAL PT BOBINA", "max": 2},
    "22026219": {"titulo": "COAXIAL BR",        "max": 3},
    "22061736": {"titulo": "FIBRA CINZA",       "max": 2}
}

estado_movimentacao = {
    "tecnico_id": None, "tecnico_nome": None, 
    "cabo_id": None, "cabo_numero": None, 
    "cabo_sap": None, "cabo_metragem": 0
}

# =============================================================================
# COMPONENTES VISUAIS
# =============================================================================

def criar_card_status_topo(texto, cor, icon, subtexto=None):
    """Cria as faixas de status (Verde/Vermelho) logo abaixo dos inputs"""
    content_row = [
        ft.Icon(icon, color=ft.Colors.WHITE, size=20),
        ft.Text(texto, weight="bold", color=ft.Colors.WHITE, size=14)
    ]
    if subtexto:
        content_row.append(ft.Text(f" | {subtexto}", color=ft.Colors.WHITE, size=14))

    return ft.Container(
        padding=10,
        bgcolor=cor, # Fundo sólido para destaque
        border_radius=8,
        content=ft.Row(content_row, alignment="center", spacing=10),
        shadow=ft.BoxShadow(blur_radius=5, color=ft.Colors.with_opacity(0.2, cor))
    )

# --- CONTROLES DE ENTRADA ---
txt_mov_matricula = ft.TextField(
    label="Matrícula do Técnico", 
    autofocus=True, 
    expand=True, 
    border=ft.InputBorder.OUTLINE, 
    border_radius=8, 
    prefix_icon=ft.Icons.BADGE,
    text_size=16,
    content_padding=15
)

txt_mov_caixa = ft.TextField(
    label="Nº da Caixa/Bobina", 
    expand=True, 
    border=ft.InputBorder.OUTLINE, 
    border_radius=8, 
    prefix_icon=ft.Icons.QR_CODE,
    text_size=16,
    content_padding=15
)

# Containers de Feedback (Aparecem entre os inputs e o painel azul)
container_status_tecnico = ft.Container(visible=False)
container_status_cabo = ft.Container(visible=False)

# Botão Principal (Agora ficará dentro do Painel Azul)
btn_registrar_saida = ft.ElevatedButton(
    "CONFIRMAR SAÍDA", 
    disabled=True, 
    icon=ft.Icons.CHECK_CIRCLE, 
    height=55,
    width=250,
    style=ft.ButtonStyle(
        bgcolor={"": ft.Colors.BLUE_700, "disabled": ft.Colors.GREY_300}, 
        color=ft.Colors.WHITE, 
        shape=ft.RoundedRectangleBorder(radius=8),
        elevation={"press": 0, "": 5}
    )
)

# --- PAINEL AZUL (DASHBOARD TÉCNICO) ---
lbl_tecnico_nome_dash = ft.Text("---", size=22, weight=ft.FontWeight.W_900, color=ft.Colors.BLUE_900)
lbl_alerta_limite = ft.Text("", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_600, visible=False)

# Grid de Cards de Estoque
row_cards_detalhados = ft.Row(
    controls=[], 
    alignment=ft.MainAxisAlignment.CENTER, 
    vertical_alignment=ft.CrossAxisAlignment.START,
    wrap=True, 
    spacing=15
)

# Container Principal do Técnico (Azulzinho)
container_info_tecnico_detalhado = ft.Container(
    visible=False, 
    border_radius=15, 
    padding=25, 
    bgcolor=ft.Colors.BLUE_50, 
    border=ft.border.all(1, ft.Colors.BLUE_100),
    content=ft.Column([
        # 1. Cabeçalho (Ícone + Nome)
        ft.Row([
            ft.Container(
                padding=10, bgcolor=ft.Colors.WHITE, border_radius=50, 
                content=ft.Icon(ft.Icons.PERSON, size=35, color=ft.Colors.BLUE_700),
                shadow=ft.BoxShadow(blur_radius=5, color=ft.Colors.BLACK12)
            ),
            ft.Column([lbl_tecnico_nome_dash, lbl_alerta_limite], spacing=0)
        ]),
        
        ft.Divider(height=30, color=ft.Colors.BLUE_200),
        
        # 2. Título da Seção de Estoque
        ft.Text("Inventário em Posse (Detalhado):", size=14, color=ft.Colors.BLUE_GREY_700, weight="bold"),
        
        # 3. Cards de Estoque
        ft.Container(
            content=row_cards_detalhados, 
            padding=ft.padding.symmetric(vertical=10),
            alignment=ft.alignment.center
        ),
        
        ft.Divider(height=30, color=ft.Colors.BLUE_200),
        
        # 4. ÁREA DE AÇÃO (Botão Fixo aqui dentro)
        ft.Row([
            # Espaço vazio na esquerda para empurrar botão para direita
            ft.Container(expand=True),
            btn_registrar_saida
        ], alignment=ft.MainAxisAlignment.END)
        
    ], spacing=5)
)

# --- Outros Controles (Retorno/Ajuste/Histórico) ---
container_status_retorno = ft.Container(visible=False)
txt_mov_retorno_caixa = ft.TextField(label="Ler Código da Caixa para Devolver", border=ft.InputBorder.OUTLINE, border_radius=10, prefix_icon=ft.Icons.QR_CODE_SCANNER)
btn_devolver = ft.ElevatedButton("Triagem / Devolução", icon=ft.Icons.ASSIGNMENT_RETURN, disabled=True, height=45, expand=True, style=ft.ButtonStyle(bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE))
btn_descartar_direto = ft.ElevatedButton("Baixa Total (Perda)", icon=ft.Icons.DELETE_FOREVER, disabled=True, height=45, expand=True, style=ft.ButtonStyle(bgcolor=ft.Colors.RED_900, color=ft.Colors.WHITE))

dd_ajuste_tecnico = ft.Dropdown(label="Selecionar Técnico", expand=True, border=ft.InputBorder.OUTLINE, border_radius=8)
dd_ajuste_sap = ft.Dropdown(label="Selecionar SAP", expand=True, options=[ft.dropdown.Option(sap, f"{sap} - {database.CABOS_CONFIG[sap]['nome']}") for sap in database.CABOS_CONFIG], border=ft.InputBorder.OUTLINE, border_radius=8)
txt_ajuste_metragem = ft.TextField(label="Metragem", input_filter=ft.InputFilter(regex_string=r"[0-9.-]"), border=ft.InputBorder.OUTLINE, border_radius=8)
txt_ajuste_obs = ft.TextField(label="Observação / Motivo", border=ft.InputBorder.OUTLINE, border_radius=8)
btn_registrar_ajuste = ft.ElevatedButton("Salvar Ajuste", icon=ft.Icons.SAVE, style=ft.ButtonStyle(bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE))

tabela_movimentacoes_recentes = ft.DataTable(
    columns=[ft.DataColumn(ft.Text("Data")), ft.DataColumn(ft.Text("Cx")), ft.DataColumn(ft.Text("Tipo")), ft.DataColumn(ft.Text("Mov")), ft.DataColumn(ft.Text("Técnico")), ft.DataColumn(ft.Text("Resp."))],
    rows=[], heading_row_color=ft.Colors.BLUE_50, border=ft.border.all(1, ft.Colors.GREY_200), border_radius=10, expand=True
)
aba_movimentacao_principal = ft.Tabs(expand=1, animation_duration=300)

# =========================================================================
# LÓGICA DE NEGÓCIO
# =========================================================================

def atualizar_tabela_movimentacoes_recentes_ui():
    if not tabela_movimentacoes_recentes.page: return
    tabela_movimentacoes_recentes.rows.clear()
    try:
        movs = database.get_movimentacoes_recentes(limit=50)
        is_light = (tabela_movimentacoes_recentes.page.theme_mode == ft.ThemeMode.LIGHT)
        for dt, cx, tp, tm, tec, usuario_resp in movs:
            c = ft.Colors.RED_700 if tm == "Saída" else (ft.Colors.GREEN_700 if tm == "Devolução" else ft.Colors.GREY_700)
            if not is_light: c = ft.Colors.RED_400 if tm == "Saída" else (ft.Colors.GREEN_400 if tm == "Devolução" else ft.Colors.GREY_400)
            tabela_movimentacoes_recentes.rows.append(ft.DataRow(cells=[
                ft.DataCell(ft.Text(dt, size=12)), ft.DataCell(ft.Text(cx, weight="bold")), ft.DataCell(ft.Text(tp, size=12)),
                ft.DataCell(ft.Container(content=ft.Text(tm, color="white", size=11, weight="bold"), bgcolor=c, padding=5, border_radius=5)),
                ft.DataCell(ft.Text(tec or "-", size=13)), ft.DataCell(ft.Text(usuario_resp or "Sistema", size=11, color=ft.Colors.GREY_500))
            ]))
        tabela_movimentacoes_recentes.update()
    except: pass

def carregar_tecnicos_dropdown_ui(app_state):
    if not dd_ajuste_tecnico.page: return
    try:
        tecs = database.get_tecnicos_dropdown()
        dd_ajuste_tecnico.options = [ft.dropdown.Option(str(t[0]), f"{t[1]} ({t[2]})") for t in tecs]
        dd_ajuste_tecnico.update()
    except: pass

# =========================================================================
# BUILD PRINCIPAL
# =========================================================================

def build(page: ft.Page, app_state, file_picker_export_saidas_dia: ft.FilePicker):
    usuario = app_state.usuario_atual
    eh_visualizador = usuario and usuario.get('funcao') == 'Visualizador'
    
    # --- Limpeza e Validação ---
    def limpar_movimentacao_ui():
        global estado_movimentacao
        estado_movimentacao = {"tecnico_id": None, "tecnico_nome": None, "cabo_id": None, "cabo_numero": None, "cabo_sap": None, "cabo_metragem": 0}
        txt_mov_matricula.value = ""; txt_mov_caixa.value = ""
        container_status_tecnico.visible = False; container_status_cabo.visible = False; container_info_tecnico_detalhado.visible = False
        verificar_prontidao_saida()
        page.update(txt_mov_matricula, txt_mov_caixa, container_status_tecnico, container_status_cabo, btn_registrar_saida, container_info_tecnico_detalhado)
        txt_mov_matricula.focus()

    def verificar_prontidao_saida():
        ok = (estado_movimentacao["tecnico_id"] is not None) and (estado_movimentacao["cabo_id"] is not None)
        btn_registrar_saida.disabled = not ok or eh_visualizador
        btn_registrar_saida.style.bgcolor = ft.Colors.BLUE_700 if (ok and not eh_visualizador) else ft.Colors.GREY_300
        if btn_registrar_saida.page: btn_registrar_saida.update()

    def buscar_tecnico_saida(e):
        global estado_movimentacao
        m = e.control.value.strip().upper()
        if not m: container_status_tecnico.visible=False; page.update(container_status_tecnico); return
        try:
            t = database.get_tecnico_by_matricula(m)
            if t:
                tecnico_id = t[0]
                estado_movimentacao["tecnico_id"] = tecnico_id; estado_movimentacao["tecnico_nome"] = t[1]
                
                # Feedback Visual no Topo
                container_status_tecnico.content = criar_card_status_topo(f"Técnico: {t[1]}", ft.Colors.GREEN_700, ft.Icons.CHECK_CIRCLE)
                
                # Lógica dos Cards (Mantida da V42, apenas renderização visual ajustada)
                de = database.get_cabos_com_tecnico(tecnico_id)
                dados_agrupados = {sap: [] for sap in DASH_CONFIG.keys()}
                total_metros_por_sap = {sap: 0 for sap in DASH_CONFIG.keys()}
                for cx_num, tipo, metros, sap in de['lista']:
                    if sap in dados_agrupados: dados_agrupados[sap].append({"cx": cx_num, "mts": metros}); total_metros_por_sap[sap] += metros
                
                row_cards_detalhados.controls.clear()
                for sap, config in DASH_CONFIG.items():
                    itens = dados_agrupados.get(sap, [])
                    qtd = len(itens); total_mts = total_metros_por_sap.get(sap, 0)
                    is_over_limit = qtd > config['max']
                    
                    bg_col = ft.Colors.RED_50 if is_over_limit else ft.Colors.WHITE
                    border_col = ft.Colors.RED_400 if is_over_limit else ft.Colors.BLUE_GREY_200
                    
                    lista_caixas_ui = ft.Column(spacing=4)
                    if not itens: lista_caixas_ui.controls.append(ft.Text("Sem itens", size=12, color=ft.Colors.GREY_400, italic=True))
                    else:
                        for it in itens: lista_caixas_ui.controls.append(ft.Row([ft.Text(f"CX {it['cx']}", size=12, weight="bold"), ft.Text(f"| {it['mts']}m", size=12, color=ft.Colors.TEAL_800)], spacing=5))

                    card = ft.Container(width=190, padding=15, bgcolor=bg_col, border_radius=10, border=ft.border.all(1, border_col), shadow=ft.BoxShadow(blur_radius=4, color=ft.Colors.BLACK12), content=ft.Column([
                        ft.Text(config['titulo'], size=11, weight="bold", color=ft.Colors.BLUE_900, text_align="center"),
                        ft.Text(f"Limite: {config['max']}", size=10, italic=True),
                        ft.Divider(height=10, color="transparent"),
                        ft.Container(content=lista_caixas_ui, padding=ft.padding.symmetric(vertical=5)),
                        ft.Divider(height=10),
                        ft.Row([ft.Text("Total:", size=11), ft.Text(f"{total_mts}m", size=13, weight="bold", color=ft.Colors.BLUE_700)], alignment="spaceBetween")
                    ]))
                    row_cards_detalhados.controls.append(card)

                lbl_tecnico_nome_dash.value = t[1]
                container_status_tecnico.visible=True; container_info_tecnico_detalhado.visible=True
                txt_mov_caixa.focus()
            else:
                estado_movimentacao["tecnico_id"] = None
                container_status_tecnico.content = criar_card_status_topo("Técnico não encontrado", ft.Colors.RED_700, ft.Icons.ERROR)
                container_status_tecnico.visible=True; container_info_tecnico_detalhado.visible=False
        except: pass
        verificar_prontidao_saida(); page.update(container_status_tecnico, container_info_tecnico_detalhado)

    def buscar_cabo_saida(e):
        cx = e.control.value.strip()
        if not cx: container_status_cabo.visible=False; estado_movimentacao["cabo_id"] = None; verificar_prontidao_saida(); page.update(container_status_cabo); return
        try:
            c = database.get_cabo_by_numero(cx)
            if c and c[3] == "Em Estoque":
                estado_movimentacao.update({"cabo_id": c[0], "cabo_numero": cx, "cabo_metragem": c[2], "cabo_sap": c[4]})
                container_status_cabo.content = criar_card_status_topo(f"Caixa: {cx}", ft.Colors.GREEN_700, ft.Icons.CHECK_CIRCLE, subtexto=f"{c[1]} ({c[2]}m)")
            else:
                estado_movimentacao["cabo_id"] = None
                msg = f"Status: {c[3]}" if c else "Não cadastrada"
                container_status_cabo.content = criar_card_status_topo(msg, ft.Colors.RED_700, ft.Icons.ERROR)
            container_status_cabo.visible=True
        except: pass
        verificar_prontidao_saida(); page.update(container_status_cabo)

    def atribuir_click(e):
        if eh_visualizador: return
        try:
            u = app_state.usuario_atual['nome'] if app_state.usuario_atual else "Sistema"
            with sqlite3.connect(database.DB_NAME) as con:
                database.movimentar_estoque_geral(con.cursor(), estado_movimentacao["cabo_sap"], estado_movimentacao["cabo_metragem"], "saida_manual", f"Saída {estado_movimentacao['cabo_numero']}", u)
                database.atribuir_cabo_tecnico(con.cursor(), estado_movimentacao["cabo_id"], estado_movimentacao["tecnico_id"], u)
            page.snack_bar = ft.SnackBar(ft.Text(f"Saída da caixa {estado_movimentacao['cabo_numero']} registrada!"), bgcolor="green"); page.snack_bar.open=True
            limpar_movimentacao_ui(); atualizar_tabela_movimentacoes_recentes_ui()
        except Exception as ex: page.snack_bar = ft.SnackBar(ft.Text(f"Erro: {ex}"), bgcolor="red"); page.snack_bar.open=True
        page.update()

    # --- Lógica de Retorno ---
    def abrir_modal_triagem(e, num_caixa, saldo_saida):
        if eh_visualizador: return
        txt_triagem_metragem = ft.TextField(label="Sobrou (m)", value=str(saldo_saida), text_align="center", text_size=20, text_style=ft.TextStyle(weight="bold", color="blue"))
        dd_triagem_condicao = ft.Dropdown(label="Condição", options=[ft.dropdown.Option("Bom"), ft.dropdown.Option("Danificado"), ft.dropdown.Option("Sucata/Lixo")], value="Bom")
        
        def confirmar_triagem(e):
            try:
                u = app_state.usuario_atual['nome'] if app_state.usuario_atual else "Sistema"
                msg = database.realizar_devolucao_detalhada(num_caixa, int(txt_triagem_metragem.value), dd_triagem_condicao.value, usuario_log=u)
                page.close_dialog(); page.snack_bar = ft.SnackBar(ft.Text(msg), bgcolor="green"); page.snack_bar.open=True
                txt_mov_retorno_caixa.value = ""; container_status_retorno.visible = False; atualizar_tabela_movimentacoes_recentes_ui(); page.update()
            except Exception as ex: page.snack_bar = ft.SnackBar(ft.Text(str(ex)), bgcolor="red"); page.snack_bar.open=True; page.update()

        dlg = ft.AlertDialog(title=ft.Text(f"Triagem: {num_caixa}"), content=ft.Container(height=150, content=ft.Column([txt_triagem_metragem, dd_triagem_condicao])), actions=[ft.TextButton("Cancelar", on_click=page.close_dialog), ft.ElevatedButton("Confirmar", on_click=confirmar_triagem)])
        page.overlay.append(dlg); dlg.open = True; page.update()

    def buscar_cabo_retorno(e):
        cx = e.control.value.strip()
        if not cx: container_status_retorno.visible = False; page.update(container_status_retorno); return
        try:
            res = database.get_cabo_para_retorno(cx)
            if res:
                st, nm, m_total = res
                ok = (st == "Com Técnico")
                container_status_retorno.content = criar_card_status_topo(f"Com: {nm} ({m_total}m)", ft.Colors.BLUE_700, ft.Icons.INFO) if ok else criar_card_status_topo(f"Status: {st}", ft.Colors.ORANGE_700, ft.Icons.WARNING)
                container_status_retorno.visible = True
                btn_devolver.disabled = not ok; btn_devolver.on_click = lambda e: abrir_modal_triagem(e, cx, m_total) if ok else None
                btn_descartar_direto.disabled = not ok; btn_descartar_direto.on_click = lambda e: abrir_modal_triagem(e, cx, 0)
            else:
                container_status_retorno.content = criar_card_status_topo("Não encontrado", ft.Colors.RED, ft.Icons.ERROR)
                container_status_retorno.visible=True; btn_devolver.disabled = True; btn_descartar_direto.disabled = True
        except: pass
        page.update(container_status_retorno, btn_devolver, btn_descartar_direto)

    def reg_ajuste(e):
        if eh_visualizador: return
        try:
            u = app_state.usuario_atual['nome'] if app_state.usuario_atual else "Sistema"
            database.create_ajuste_manual(int(dd_ajuste_tecnico.value), dd_ajuste_sap.value, float(txt_ajuste_metragem.value), txt_ajuste_obs.value, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), u)
            page.snack_bar = ft.SnackBar(ft.Text("Ajuste Salvo"), bgcolor="green"); page.snack_bar.open=True; dd_ajuste_tecnico.value=None; txt_ajuste_metragem.value=""; page.update(dd_ajuste_tecnico, txt_ajuste_metragem)
        except: pass

    # Eventos
    txt_mov_matricula.on_change = buscar_tecnico_saida
    txt_mov_caixa.on_change = buscar_cabo_saida
    btn_registrar_saida.on_click = atribuir_click
    txt_mov_retorno_caixa.on_change = buscar_cabo_retorno
    btn_registrar_ajuste.on_click = reg_ajuste
    if eh_visualizador: btn_registrar_ajuste.style.bgcolor = ft.Colors.GREY_400

    app_state.refresh_funcs['movimentacao_on_sub_tab_change'] = lambda: (carregar_tecnicos_dropdown_ui(app_state) if aba_movimentacao_principal.selected_index==2 else atualizar_tabela_movimentacoes_recentes_ui() if aba_movimentacao_principal.selected_index==3 else None)

    def wrap(c): return ft.Container(content=c, alignment=ft.alignment.top_center, padding=20)

    # --- MONTAGEM DO LAYOUT PRINCIPAL DA ABA ---
    card_saida = ft.Column(scroll=ft.ScrollMode.ADAPTIVE, controls=[
        ft.Text("REGISTRAR SAÍDA", weight="bold", color=ft.Colors.BLUE_900, size=20),
        ft.Row([txt_mov_matricula, txt_mov_caixa]),
        container_status_tecnico, # Feedback Técnico
        container_status_cabo,    # Feedback Cabo
        ft.Container(height=10),
        container_info_tecnico_detalhado # Painel Azul com Botão dentro
    ])

    card_retorno = ft.Card(elevation=2, content=ft.Container(padding=25, content=ft.Column([
        ft.Text("TRIAGEM E RETORNO", weight="bold", color=ft.Colors.BLUE_900, size=18),
        txt_mov_retorno_caixa, container_status_retorno, ft.Container(height=20),
        ft.Row([btn_devolver, ft.Container(width=10), btn_descartar_direto], alignment=ft.MainAxisAlignment.CENTER)
    ])))

    card_ajuste = ft.Card(elevation=2, content=ft.Container(padding=25, content=ft.Column([
        ft.Text("AJUSTE DE SALDO", weight="bold", color=ft.Colors.BLUE_900, size=18),
        ft.Row([dd_ajuste_tecnico, ft.IconButton(ft.Icons.REFRESH, on_click=lambda e: carregar_tecnicos_dropdown_ui(app_state))]),
        dd_ajuste_sap, ft.Row([txt_ajuste_metragem, txt_ajuste_obs]), ft.Row([btn_registrar_ajuste], alignment=ft.MainAxisAlignment.END)
    ])))

    btn_export = ft.ElevatedButton("Exportar", icon=ft.Icons.DOWNLOAD, on_click=lambda _: file_picker_export_saidas_dia.save_file(file_name="hist.xlsx"))
    card_hist = ft.Container(padding=10, content=ft.Column([
        ft.Row([ft.Text("Histórico Recente", weight="bold", size=18), ft.Row([btn_export, ft.IconButton(ft.Icons.REFRESH, on_click=lambda e: atualizar_tabela_movimentacoes_recentes_ui())])], alignment="spaceBetween"),
        tabela_movimentacoes_recentes
    ], expand=True))

    aba_movimentacao_principal.tabs = [
        ft.Tab("Atribuir", icon=ft.Icons.ARROW_CIRCLE_UP, content=wrap(card_saida)),
        ft.Tab("Retornar", icon=ft.Icons.ASSIGNMENT_RETURN, content=wrap(card_retorno)),
        ft.Tab("Ajuste", icon=ft.Icons.EDIT, content=wrap(card_ajuste)),
        ft.Tab("Histórico", icon=ft.Icons.HISTORY, content=card_hist)
    ]
    return aba_movimentacao_principal

def exportar_saidas_dia_excel(e: FilePickerResultEvent, page: ft.Page): 
    if not e.path: return
    try:
        df = database.get_saidas_do_dia_for_export()
        with pd.ExcelWriter(e.path) as w: df.to_excel(w, index=False)
        page.snack_bar = ft.SnackBar(ft.Text("Salvo!"), bgcolor="green"); page.snack_bar.open=True; page.update()
    except: pass