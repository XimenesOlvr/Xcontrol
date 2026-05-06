# /SysCabo/ui_components/tab_cadastro_cabos.py
# VERSÃO V38.0 - REGRAS RÍGIDAS DE IMPORTAÇÃO E FILTRO DINÂMICO
# - Filtro por SAP atualiza a tabela instantaneamente.
# - Importação segue regras fixas de metragem (100m, 305m, 500m) por SAP.
# - Colunas obrigatórias: numero_caixa, sap, lote, metragem_inicial.
# - Removido col_span inexistente do Flet.

import flet as ft
import pandas as pd
from flet import FilePickerResultEvent
from datetime import datetime
import logging

import database # Nosso "motor"

# --- VARIAVEIS GLOBAIS DE ESTADO ---
ids_para_excluir = set() # Armazena os IDs marcados

# --- Controles da Aba (Globais) ---
feedback_num_caixa = ft.Text("", size=12, visible=False)

# Campo de Metragem (Editável se Checkbox marcado - Apenas Cadastro Manual)
txt_metragem_real = ft.TextField(
    label="Metragem Total da Caixa",
    value="0",
    read_only=True, # Travado por padrão
    width=150,
    text_style=ft.TextStyle(weight=ft.FontWeight.BOLD, size=16, color=ft.Colors.BLUE_900),
    border=ft.InputBorder.OUTLINE,
    border_radius=8
)

ckb_metragem_custom = ft.Checkbox(
    label="Bobina Picada / Personalizada", 
    value=False,
    label_style=ft.TextStyle(size=12, color=ft.Colors.RED_700, weight=ft.FontWeight.BOLD)
)

dd_sap = ft.Dropdown(
    label="SAP / Tipo do Cabo", 
    options=[], # Será preenchido no build
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    expand=True
)

radio_metragem_fibra = ft.RadioGroup(
    content=ft.Row([
        ft.Radio(value="250", label="250m"), 
        ft.Radio(value="500", label="500m")
    ]), 
    visible=False
)

txt_inicial_cabo = ft.TextField(
    label="Marcação Inicial (Capa)", 
    value="0", 
    input_filter=ft.NumbersOnlyInputFilter(),
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    expand=1,
    helper_text="Apenas referência visual."
)

txt_num_caixa = ft.TextField(
    label="Nº da Caixa/Bobina",
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    prefix_icon=ft.Icons.QR_CODE
)

txt_lote = ft.TextField(
    label="Lote",
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    prefix_icon=ft.Icons.QR_CODE_2 
)

# --- FILTROS DA TABELA ---
txt_filtro_caixa = ft.TextField(label="Filtrar Nº Caixa...", expand=1, border=ft.InputBorder.OUTLINE, border_radius=8, content_padding=10, text_size=12)
txt_filtro_lote = ft.TextField(label="Filtrar Lote...", expand=1, border=ft.InputBorder.OUTLINE, border_radius=8, content_padding=10, text_size=12)

# Filtro SAP (Visualização Instantânea)
dd_filtro_sap = ft.Dropdown(
    label="Filtrar por SAP...",
    expand=1,
    border=ft.InputBorder.OUTLINE,
    border_radius=8,
    content_padding=10,
    text_size=12
)

# Botão de ajuda para o Excel
btn_ajuda_excel = ft.IconButton(
    icon=ft.Icons.HELP_OUTLINE,
    icon_color=ft.Colors.BLUE_700,
    tooltip="Ver modelo OBRIGATÓRIO do Excel"
)

# Botão de Exclusão em Massa
btn_excluir_selecionados = ft.ElevatedButton(
    "Excluir Selecionados (0)", 
    icon=ft.Icons.DELETE_SWEEP, 
    style=ft.ButtonStyle(bgcolor=ft.Colors.RED, color=ft.Colors.WHITE),
    visible=False
)

# Tabela
tabela_cabos = ft.DataTable(
    columns=[
        ft.DataColumn(ft.Text("Sel.")), # Checkbox
        ft.DataColumn(ft.Text("Nº Caixa", weight="bold")), 
        ft.DataColumn(ft.Text("Lote")), 
        ft.DataColumn(ft.Text("SAP")), 
        ft.DataColumn(ft.Text("Tipo")),
        ft.DataColumn(ft.Text("M. Inicial")), 
        ft.DataColumn(ft.Text("M. Total", weight="bold")), 
        ft.DataColumn(ft.Text("Status", weight="bold")), 
        ft.DataColumn(ft.Text("Técnico")), 
        ft.DataColumn(ft.Text("Cadastro")),
        ft.DataColumn(ft.Text("Resp.")), 
    ], 
    rows=[],
    heading_row_color=ft.Colors.BLUE_50,
    border=ft.border.all(1, ft.Colors.GREY_300),
    border_radius=10,
    vertical_lines=ft.border.BorderSide(1, ft.Colors.GREY_100)
)

def formatar_milhar_br(q):
    if q is None: q = 0.0
    try:
        q_int = round(float(q))
        return f"{q_int:,}".replace(",", ".")
    except: return str(q)

# --- Funções de Lógica e UI (Globais) ---

def on_checkbox_change(e, cabo_id):
    if e.control.value: ids_para_excluir.add(cabo_id)
    else: ids_para_excluir.discard(cabo_id)
    
    qtd = len(ids_para_excluir)
    btn_excluir_selecionados.text = f"Excluir Selecionados ({qtd})"
    btn_excluir_selecionados.visible = (qtd > 0)
    btn_excluir_selecionados.update()

def atualizar_tabela_cabos_ui(filtro_caixa=None, filtro_lote=None, filtro_sap=None):
    page = tabela_cabos.page
    if not page: return

    ids_para_excluir.clear()
    btn_excluir_selecionados.visible = False
    
    # Busca configurações de tema
    is_light = (page.theme_mode == ft.ThemeMode.LIGHT)
    
    fc = filtro_caixa if filtro_caixa is not None else txt_filtro_caixa.value
    fl = filtro_lote if filtro_lote is not None else txt_filtro_lote.value
    fs = filtro_sap if filtro_sap is not None else dd_filtro_sap.value
    
    try:
        # Passa os filtros para o banco
        dados = database.get_cabos(fc, fl, fs)
        tabela_cabos.rows.clear()
        
        if not dados:
            # CORREÇÃO: Remoção do col_span e adição de células vazias
            tabela_cabos.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text("Nenhum cabo encontrado com estes filtros.", color=ft.Colors.GREY_500))] + [ft.DataCell(ft.Text("")) for _ in range(10)]))
        else:
            for row in dados:
                cid, num, lote, sap, tipo, m_total, m_ini, st, tec, dt, user = row
                
                # Cores de Status
                c_st = ft.Colors.BLACK
                if st == "Em Estoque": c_st = ft.Colors.GREEN_700 if is_light else ft.Colors.GREEN_400
                elif st == "Com Técnico": c_st = ft.Colors.BLUE_700 if is_light else ft.Colors.BLUE_400
                elif st == "Descartado": c_st = ft.Colors.RED_700 if is_light else ft.Colors.RED_400

                ckb = ft.Checkbox(on_change=lambda e, x=cid: on_checkbox_change(e, x))

                tabela_cabos.rows.append(ft.DataRow(cells=[
                    ft.DataCell(ckb),
                    ft.DataCell(ft.Text(num, weight="bold")), 
                    ft.DataCell(ft.Text(lote or "-")), 
                    ft.DataCell(ft.Text(sap)), 
                    ft.DataCell(ft.Text(tipo, size=12)),
                    ft.DataCell(ft.Text(formatar_milhar_br(m_ini))), 
                    ft.DataCell(ft.Text(formatar_milhar_br(m_total), weight="bold")), 
                    ft.DataCell(ft.Container(content=ft.Text(st, color="white", size=10, weight="bold"), bgcolor=c_st, padding=5, border_radius=5)), 
                    ft.DataCell(ft.Text(tec or "-")), 
                    ft.DataCell(ft.Text(dt, size=12)),
                    ft.DataCell(ft.Text(user or "Sistema", size=11, color=ft.Colors.GREY_600)) 
                ]))
        
        page.update(tabela_cabos, btn_excluir_selecionados)
            
    except Exception as e:
        logging.error(f"Erro tabela cabos: {e}")

def atualizar_dropdown_cabos_ui():
    if not dd_sap.page: return
    try:
        itens = database.get_cabos_config_com_nomes_catalogo()
        dd_sap.options = [ft.dropdown.Option(s, f"{s} - {n}") for s, n in itens]
        dd_sap.update()
    except: pass

def calcular_metragem_total(e=None):
    if ckb_metragem_custom.value: return # Se for manual, não calcula

    sap = dd_sap.value
    total = 0
    
    if sap:
        config = database.CABOS_CONFIG.get(sap)
        if config:
            if "metragem_soma" in config:
                total = config["metragem_soma"]
                radio_metragem_fibra.visible = False
            elif "metragem_variavel" in config:
                radio_metragem_fibra.visible = True
                total = int(radio_metragem_fibra.value) if radio_metragem_fibra.value else 0
            else:
                radio_metragem_fibra.visible = False
    else:
        radio_metragem_fibra.visible = False
        
    txt_metragem_real.value = str(total)
    
    if txt_metragem_real.page:
        txt_metragem_real.update()
        radio_metragem_fibra.update()

def toggle_metragem_custom(e):
    is_custom = ckb_metragem_custom.value
    txt_metragem_real.read_only = not is_custom
    
    if is_custom:
        txt_metragem_real.border_color = ft.Colors.RED_700
        txt_metragem_real.focus()
    else:
        txt_metragem_real.border_color = None
        calcular_metragem_total()
        
    txt_metragem_real.update()

def build(page: ft.Page, app_state, file_picker_cabos: ft.FilePicker):
    
    # Carregamento Inicial dos Dropdowns
    try:
        itens_db = database.get_cabos_config_com_nomes_catalogo()
        dd_sap.options = [ft.dropdown.Option(s, f"{s} - {n}") for s, n in itens_db]
        
        # Preenche o filtro com opção "TODOS"
        opcoes_filtro = [ft.dropdown.Option("TODOS", "Todos os Tipos")]
        opcoes_filtro.extend([ft.dropdown.Option(s, f"{s} - {n}") for s, n in itens_db])
        dd_filtro_sap.options = opcoes_filtro
        dd_filtro_sap.value = "TODOS"
    except Exception as ex:
        logging.error(f"Erro ao carregar dropdown no build: {ex}")
    
    eh_visualizador = False
    if app_state.usuario_atual and app_state.usuario_atual.get('funcao') == 'Visualizador':
        eh_visualizador = True
        
    btn_style = ft.ButtonStyle(bgcolor=ft.Colors.GREY_400) if eh_visualizador else ft.ButtonStyle(bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE)

    def verificar_num_caixa(e):
        if not e.control.value: feedback_num_caixa.visible = False; page.update(feedback_num_caixa); return
        try:
            existe = database.check_numero_caixa_exists(e.control.value)
            if existe: feedback_num_caixa.value = "JÁ CADASTRADO!"; feedback_num_caixa.color = "red"
            else: feedback_num_caixa.value = "Disponível"; feedback_num_caixa.color = "green"
            feedback_num_caixa.visible = True; page.update(feedback_num_caixa)
        except: pass

    def cadastrar_cabo_click(e):
        if eh_visualizador: return

        if feedback_num_caixa.color == "red":
            page.snack_bar = ft.SnackBar(ft.Text("Erro: Número de caixa já existe!"), bgcolor="red"); page.snack_bar.open=True; page.update(); return
        
        if not all([txt_num_caixa.value, dd_sap.value]):
            page.snack_bar = ft.SnackBar(ft.Text("Preencha Nº Caixa e SAP!"), bgcolor="red"); page.snack_bar.open=True; page.update(); return
        
        try:
            metragem_total = int(txt_metragem_real.value)
            metragem_inicial = int(txt_inicial_cabo.value or "0")
            
            if metragem_total <= 0:
                page.snack_bar = ft.SnackBar(ft.Text("Metragem total inválida!"), bgcolor="red"); page.snack_bar.open=True; page.update(); return
                
            u = app_state.usuario_atual['nome'] if app_state.usuario_atual else "Sistema"
            
            database.create_cabo(
                txt_num_caixa.value, txt_lote.value, dd_sap.value, database.CABOS_CONFIG[dd_sap.value]['nome'],
                metragem_inicial, metragem_total, datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                usuario_log=u
            )
            
            page.snack_bar = ft.SnackBar(ft.Text(f"Caixa {txt_num_caixa.value} ({metragem_total}m) cadastrada!"), bgcolor="green")
            
            txt_num_caixa.value = ""; txt_lote.value = ""; txt_inicial_cabo.value = "0"
            ckb_metragem_custom.value = False; toggle_metragem_custom(None)
            feedback_num_caixa.visible = False
            
            # Recarrega a tabela respeitando os filtros atuais
            atualizar_tabela_cabos_ui()
            
        except Exception as ex:
            page.snack_bar = ft.SnackBar(ft.Text(f"Erro: {ex}"), bgcolor="red")
        
        page.snack_bar.open=True; page.update()
    
    def excluir_selecionados_click(e):
        if eh_visualizador or not ids_para_excluir: return
        def confirmar(ev):
            u = app_state.usuario_atual['nome'] if app_state.usuario_atual else "Sistema"
            for cid in list(ids_para_excluir): database.delete_cabo_id(cid, usuario_log=u)
            page.close_dialog(); atualizar_tabela_cabos_ui()
            page.snack_bar = ft.SnackBar(ft.Text("Itens excluídos!"), bgcolor="green"); page.snack_bar.open=True; page.update()

        dlg = ft.AlertDialog(title=ft.Text("Excluir Definitivamente?"), content=ft.Text(f"Apagar {len(ids_para_excluir)} itens e seu histórico?"), actions=[ft.TextButton("Não", on_click=page.close_dialog), ft.FilledButton("Sim", on_click=confirmar, style=ft.ButtonStyle(bgcolor="red"))])
        page.overlay.append(dlg); dlg.open=True; page.update()

    def abrir_ajuda_excel(e):
        dlg_help = ft.AlertDialog(
            title=ft.Text("Modelo OBRIGATÓRIO de Importação"),
            content=ft.Column([
                ft.Text("Colunas necessárias (Cabeçalho Linha 1):", weight="bold"),
                ft.Text("• numero_caixa", color="blue"),
                ft.Text("• sap", color="blue"),
                ft.Text("• lote", color="blue"),
                ft.Text("• metragem_inicial", color="blue"),
                ft.Divider(),
                ft.Text("Regras Automáticas de Metragem:", weight="bold"),
                ft.Text("SAP 22026219 -> 100m"),
                ft.Text("SAP 22066906 -> 100m"),
                ft.Text("SAP 22026223 -> 305m (Fixo)"),
                ft.Text("SAP 22061736 -> 500m (Fixo)"),
            ], tight=True, spacing=5),
            actions=[ft.TextButton("Entendi", on_click=lambda e: page.close_dialog())]
        )
        page.overlay.append(dlg_help)
        dlg_help.open = True
        page.update()

    # Eventos
    txt_num_caixa.on_blur = verificar_num_caixa
    dd_sap.on_change = calcular_metragem_total
    radio_metragem_fibra.on_change = calcular_metragem_total
    ckb_metragem_custom.on_change = toggle_metragem_custom
    btn_ajuda_excel.on_click = abrir_ajuda_excel
    
    # Eventos de Filtro (Atualização imediata)
    txt_filtro_caixa.on_change = lambda e: atualizar_tabela_cabos_ui(filtro_caixa=e.control.value)
    txt_filtro_lote.on_change = lambda e: atualizar_tabela_cabos_ui(filtro_lote=e.control.value)
    dd_filtro_sap.on_change = lambda e: atualizar_tabela_cabos_ui(filtro_sap=e.control.value)

    btn_excluir_selecionados.on_click = excluir_selecionados_click

    app_state.refresh_funcs['cabos'] = atualizar_tabela_cabos_ui
    app_state.refresh_funcs['dropdown_cabos_nomes'] = atualizar_dropdown_cabos_ui
    
    btn_cadastrar = ft.ElevatedButton("Cadastrar", icon=ft.Icons.ADD_BOX, on_click=cadastrar_cabo_click, disabled=eh_visualizador, style=btn_style, height=50)
    btn_importar = ft.ElevatedButton("Importar Excel", icon=ft.Icons.UPLOAD_FILE, on_click=lambda _: file_picker_cabos.pick_files(allow_multiple=False, allowed_extensions=["xlsx"]), disabled=eh_visualizador)
    
    # --- Layout ---
    card_cadastro = ft.Card(elevation=4, content=ft.Container(padding=20, content=ft.Column([
        ft.Text("Novo Item no Estoque", style=ft.TextThemeStyle.HEADLINE_SMALL, weight="bold", color=ft.Colors.BLUE_900),
        ft.Divider(),
        ft.Row([
            ft.Column([txt_num_caixa, feedback_num_caixa], expand=1),
            ft.Column([txt_lote], expand=1)
        ]),
        ft.Row([dd_sap, txt_inicial_cabo]),
        radio_metragem_fibra,
        ft.Container(height=10),
        ft.Row([
            ft.Column([
                ft.Text("Metragem Total", weight="bold"),
                txt_metragem_real,
                ckb_metragem_custom # Checkbox aqui
            ]),
            btn_cadastrar
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER)
    ])))
    
    coluna_direita = ft.Container(
        content=ft.Column([
            ft.Text("Ações em Massa", weight="bold"),
            ft.Row([btn_importar, btn_ajuda_excel], spacing=0),
            ft.Divider(),
            txt_filtro_caixa,
            txt_filtro_lote,
            dd_filtro_sap, # Dropdown de Filtro SAP aqui
            btn_excluir_selecionados
        ]),
        padding=20,
        bgcolor=ft.Colors.WHITE,
        border_radius=10,
        expand=1
    )
    
    return ft.Column(scroll=ft.ScrollMode.ADAPTIVE, spacing=15, controls=[
        ft.Row([ft.Container(card_cadastro, expand=2), coluna_direita], vertical_alignment=ft.CrossAxisAlignment.START),
        ft.Text("Inventário Atual", style=ft.TextThemeStyle.HEADLINE_SMALL),
        ft.Container(content=tabela_cabos, border=ft.border.all(1, ft.Colors.GREY_300), border_radius=10, padding=5)
    ], expand=True)

# Importação Excel com REGRAS RÍGIDAS DE METRAGEM E COLUNAS
def importar_cabos_excel(e: FilePickerResultEvent, page: ft.Page, app_state):
    if app_state.usuario_atual and app_state.usuario_atual.get('funcao') == 'Visualizador': return
    if not e.files: return
    
    try:
        df = pd.read_excel(e.files[0].path)
        # Normaliza colunas
        df.columns = [c.lower().strip() for c in df.columns]

        # REQUISITO 2: Colunas Obrigatórias (Agora incluindo lote e metragem_inicial)
        colunas_necessarias = {'numero_caixa', 'sap', 'lote', 'metragem_inicial'}
        if not colunas_necessarias.issubset(df.columns):
            msg = f"Excel INVÁLIDO! Faltam colunas: {colunas_necessarias - set(df.columns)}"
            page.snack_bar = ft.SnackBar(ft.Text(msg), bgcolor="red"); page.snack_bar.open=True; page.update(); return
        
        imp = []
        u = app_state.usuario_atual['nome'] if app_state.usuario_atual else "Sistema"
        
        for _, r in df.iterrows():
            try:
                # Tratamento do SAP
                sap_raw = str(r['sap']).replace(".0", "").strip()
                
                # --- REQUISITO: REGRAS FIXAS DE METRAGEM EM MASSA ---
                mt = 0
                if sap_raw == "22026219": mt = 100
                elif sap_raw == "22066906": mt = 100
                elif sap_raw == "22026223": mt = 305 # Sempre 305 na importação
                elif sap_raw == "22061736": mt = 500 # Sempre 500 na importação
                else:
                    # Fallback para configuração do banco se não for um dos 4 fixos
                    conf = database.CABOS_CONFIG.get(sap_raw)
                    mt = conf.get("metragem_soma", 305) if conf else 305

                # Dados Obrigatórios
                mi = int(r['metragem_inicial'])
                lote = str(r['lote'])
                num_cx = str(r['numero_caixa'])
                
                # Nome do cabo
                nome_cabo = "Cabo Importado"
                if sap_raw in database.CABOS_CONFIG:
                    nome_cabo = database.CABOS_CONFIG[sap_raw]['nome']

                imp.append((num_cx, lote, sap_raw, nome_cabo, mi, mt, "Em Estoque", datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            except Exception as ex_linha:
                logging.error(f"Erro linha Excel: {ex_linha}")
                continue
        
        if not imp:
            page.snack_bar = ft.SnackBar(ft.Text("Nenhuma linha válida para importar."), bgcolor="orange")
        else:
            s, f = database.importar_cabos_excel_db(imp, usuario_log=u)
            page.snack_bar = ft.SnackBar(ft.Text(f"Processado! Sucesso: {s} | Duplicados/Erro: {f}"), bgcolor="green" if f==0 else "orange")
            
        page.snack_bar.open=True; page.update()
        atualizar_tabela_cabos_ui()
        
    except Exception as ex:
        logging.error(f"Erro global imp: {ex}")
        page.snack_bar = ft.SnackBar(ft.Text(f"Erro crítico no arquivo: {ex}"), bgcolor="red")
        page.snack_bar.open=True; page.update()