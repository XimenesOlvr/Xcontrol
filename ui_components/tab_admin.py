# /SysCabo/ui_components/tab_admin.py
# VERSÃO V66.1 - CORREÇÃO DE ARGUMENTOS BUILD (FIX CRASH)
# - Ajustada assinatura da função build para aceitar os 5 argumentos do main.py.
# - Mantidas todas as funcionalidades de gestão, backup e logs.

import flet as ft
import pandas as pd
from flet import FilePickerResultEvent
from datetime import datetime, timedelta
import logging
import sqlite3 
import database 

# =============================================================================
# VARIAVEIS GLOBAIS DE ESTADO
# =============================================================================
master_tecnicos_list = []
master_lotes_list = []

# =============================================================================
# 0. FUNÇÃO DE CORREÇÃO AUTOMÁTICA DO BANCO
# =============================================================================
def garantir_integridade_banco():
    try:
        with sqlite3.connect(database.DB_NAME) as con:
            cur = con.cursor()
            try: cur.execute("SELECT data_entrada FROM cabos LIMIT 1")
            except sqlite3.OperationalError:
                cur.execute("ALTER TABLE cabos ADD COLUMN data_entrada TEXT")
                cur.execute("UPDATE cabos SET data_entrada = datetime('now', 'localtime') WHERE data_entrada IS NULL")
                con.commit()
            try: cur.execute("SELECT sap FROM cabos LIMIT 1")
            except sqlite3.OperationalError:
                cur.execute("ALTER TABLE cabos ADD COLUMN sap TEXT")
                con.commit()
            cur.execute("UPDATE cabos SET sap = tipo_cabo WHERE sap IS NULL OR sap = ''")
            con.commit()
    except Exception as e: logging.error(f"Erro na migração do banco Admin: {e}")

garantir_integridade_banco()

# =============================================================================
# 1. CONTROLES DE LOGIN
# =============================================================================
txt_admin_senha = ft.TextField(label="Senha Administrativa", password=True, can_reveal_password=True, width=300, text_align=ft.TextAlign.CENTER, border=ft.InputBorder.OUTLINE, border_radius=8, prefix_icon=ft.Icons.LOCK_OUTLINE, content_padding=15)
btn_admin_login = ft.ElevatedButton("ACESSAR PAINEL GERENCIAL", width=300, height=50, style=ft.ButtonStyle(bgcolor=ft.Colors.BLUE_900, color=ft.Colors.WHITE, shape=ft.RoundedRectangleBorder(radius=8), elevation=4))

painel_admin_login = ft.Container(alignment=ft.alignment.center, content=ft.Card(elevation=20, surface_tint_color=ft.Colors.WHITE, content=ft.Container(padding=50, border_radius=15, width=400, content=ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=25, controls=[ft.Icon(ft.Icons.ADMIN_PANEL_SETTINGS, size=60, color=ft.Colors.BLUE_900), ft.Text("Acesso Restrito", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900), ft.Text("Área exclusiva para gestão.", size=14, color=ft.Colors.GREY_500, text_align=ft.TextAlign.CENTER), ft.Divider(height=20, color="transparent"), txt_admin_senha, btn_admin_login]))))

# =============================================================================
# 2. DEFINIÇÃO DOS CONTROLES DO DASHBOARD (BI)
# =============================================================================
txt_dash_users = ft.Text("0", size=26, weight="bold", color=ft.Colors.WHITE)
txt_dash_techs = ft.Text("0", size=26, weight="bold", color=ft.Colors.WHITE)
txt_dash_stock = ft.Text("0", size=26, weight="bold", color=ft.Colors.WHITE)
txt_dash_value = ft.Text("R$ 0,00", size=22, weight="bold", color=ft.Colors.WHITE)
txt_dash_value_rua = ft.Text("R$ 0,00", size=22, weight="bold", color=ft.Colors.WHITE)
txt_dash_perda = ft.Text("0%", size=26, weight="bold", color=ft.Colors.WHITE)

chart_timeline_cabos = ft.LineChart(data_series=[], border=ft.border.all(1, ft.Colors.TRANSPARENT), left_axis=ft.ChartAxis(labels_size=30), bottom_axis=ft.ChartAxis(labels_size=12, labels_interval=1), tooltip_bgcolor=ft.Colors.with_opacity(0.9, ft.Colors.BLUE_GREY_900), min_y=0, expand=True)
chart_distribuicao = ft.PieChart(sections=[], sections_space=2, center_space_radius=40, expand=True)
row_legenda_pizza = ft.Row(wrap=True, alignment=ft.MainAxisAlignment.CENTER, spacing=15)
txt_resumo_fluxo = ft.Text("", size=12, italic=True, color=ft.Colors.GREY_600)

chart_aging = ft.BarChart(bar_groups=[], border=ft.border.all(1, ft.Colors.TRANSPARENT), left_axis=ft.ChartAxis(labels_size=30, title=ft.Text("Qtd", size=10)), bottom_axis=ft.ChartAxis(labels_size=12), horizontal_grid_lines=ft.ChartGridLines(color=ft.Colors.GREY_100, width=1, dash_pattern=[3, 3]), groups_space=50, expand=True)

col_top_itens = ft.Column(spacing=10)
tabela_top_produtividade = ft.DataTable(columns=[ft.DataColumn(ft.Text("Técnico")), ft.DataColumn(ft.Text("Baixas (30d)"), numeric=True), ft.DataColumn(ft.Text("Classificação"))], rows=[], heading_row_height=40, column_spacing=20, expand=True)
tabela_alerta_acumulo = ft.DataTable(columns=[ft.DataColumn(ft.Text("Técnico")), ft.DataColumn(ft.Text("Em Posse"), numeric=True), ft.DataColumn(ft.Text("Risco")), ft.DataColumn(ft.Text("Detalhes"))], rows=[], heading_row_height=40, column_spacing=10, expand=True)
tabela_cobertura_estoque = ft.DataTable(columns=[ft.DataColumn(ft.Text("Material (SAP)")), ft.DataColumn(ft.Text("Estoque Atual"), numeric=True), ft.DataColumn(ft.Text("Saída/Mês"), numeric=True), ft.DataColumn(ft.Text("Cobertura (Dias)"), numeric=True), ft.DataColumn(ft.Text("Status"))], rows=[], heading_row_height=40, column_spacing=15, expand=True)
tabela_sugestao_compras = ft.DataTable(columns=[ft.DataColumn(ft.Text("Item / Material")), ft.DataColumn(ft.Text("Saldo Atual"), numeric=True), ft.DataColumn(ft.Text("Consumo Médio"), numeric=True), ft.DataColumn(ft.Text("Sugestão Compra"), numeric=True), ft.DataColumn(ft.Text("Urgência"))], rows=[], heading_row_height=40, column_spacing=15, expand=True)

cache_produtividade_rows = []
cache_acumulo_rows = []
cache_sugestao_compras_rows = []
cache_top_itens_rows = []

def create_bi_card(titulo, valor_widget, icon, color_start, color_end, subtitle="Visão Geral"):
    return ft.Container(content=ft.Stack([ft.Container(content=ft.Icon(icon, size=100, color=ft.Colors.with_opacity(0.1, ft.Colors.WHITE)), right=-20, bottom=-20), ft.Column([ft.Container(content=ft.Icon(icon, color=ft.Colors.WHITE, size=24), padding=8, bgcolor=ft.Colors.with_opacity(0.2, ft.Colors.WHITE), border_radius=8), ft.Text(titulo, size=11, color=ft.Colors.WHITE70, weight=ft.FontWeight.W_600), valor_widget, ft.Text(subtitle, size=10, color=ft.Colors.WHITE54, italic=True)], spacing=4)]), gradient=ft.LinearGradient(begin=ft.alignment.top_left, end=ft.alignment.bottom_right, colors=[color_start, color_end]), padding=20, border_radius=16, shadow=ft.BoxShadow(blur_radius=15, color=ft.Colors.with_opacity(0.2, color_start), offset=ft.Offset(0, 5)), col={"xs": 12, "sm": 6, "md": 2}, height=160)

def criar_legenda_item(color, text, value):
    return ft.Row([ft.Container(width=12, height=12, bgcolor=color, border_radius=6), ft.Text(text, size=12, weight="bold", color=ft.Colors.GREY_700), ft.Text(f"({value})", size=12, color=ft.Colors.GREY_500)], spacing=5)

def criar_titulo_secao(titulo, icone):
    """Cria um cabeçalho visual para separar seções do dashboard."""
    return ft.Container(
        content=ft.Row([
            ft.Icon(icone, color=ft.Colors.BLUE_GREY_700),
            ft.Text(titulo, size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_GREY_800)
        ], spacing=10),
        padding=ft.padding.only(top=20, bottom=10)
    )

# =============================================================================
# 3. CONTROLES DAS OUTRAS ABAS
# =============================================================================
txt_filtro_admin_tecnicos = ft.TextField(label="Filtrar Técnico...", expand=True, suffix_icon=ft.Icons.SEARCH, border=ft.InputBorder.OUTLINE, border_radius=8, content_padding=10, text_size=14)
dd_admin_tecnicos = ft.Dropdown(label="Selecione um Técnico", expand=True, border=ft.InputBorder.OUTLINE, border_radius=8, content_padding=10, text_size=14)
txt_admin_tec_nome = ft.TextField(label="Nome Completo", border=ft.InputBorder.OUTLINE, border_radius=8, expand=2)
txt_admin_tec_matricula = ft.TextField(label="Matrícula", border=ft.InputBorder.OUTLINE, border_radius=8, expand=1)
txt_admin_tec_data_cadastro = ft.Text("---", weight=ft.FontWeight.BOLD, size=16, color=ft.Colors.BLUE_GREY)
coluna_estoque_detalhado = ft.Column(spacing=10, scroll=ft.ScrollMode.ADAPTIVE)
tabela_admin_tec_descartes = ft.DataTable(columns=[ft.DataColumn(ft.Text("Nº Caixa")), ft.DataColumn(ft.Text("Tipo")), ft.DataColumn(ft.Text("Data Descarte"))], rows=[], column_spacing=25, border=ft.border.all(1, ft.Colors.GREY_300), border_radius=8)
container_admin_tec_info = ft.Column(visible=False, spacing=20) 

txt_filtro_admin_lotes = ft.TextField(label="Filtrar Lote...", expand=True, suffix_icon=ft.Icons.SEARCH, border=ft.InputBorder.OUTLINE, border_radius=8)
dd_admin_lotes = ft.Dropdown(label="Selecione um Lote", expand=True, border=ft.InputBorder.OUTLINE, border_radius=8)
txt_lote_total = ft.Text("0", size=22, weight="bold", color=ft.Colors.BLUE_900)
txt_lote_estoque = ft.Text("0", size=22, weight="bold", color=ft.Colors.GREEN_700)
txt_lote_tecnicos = ft.Text("0", size=22, weight="bold", color=ft.Colors.ORANGE_700)
txt_lote_descartados = ft.Text("0", size=22, weight="bold", color=ft.Colors.RED_700)
container_admin_lote_info = ft.Column(visible=False, spacing=20) 
tabela_admin_lote_status = ft.DataTable(columns=[ft.DataColumn(ft.Text("Nº Caixa")), ft.DataColumn(ft.Text("Status")), ft.DataColumn(ft.Text("Local"))], rows=[], border=ft.border.all(1, "grey"), border_radius=8, expand=True)
tabela_admin_lote_descartes = ft.DataTable(columns=[ft.DataColumn(ft.Text("Nº Caixa")), ft.DataColumn(ft.Text("Técnico")), ft.DataColumn(ft.Text("Data"))], rows=[], border=ft.border.all(1, "grey"), border_radius=8, expand=True)

txt_new_user_nome = ft.TextField(label="Nome", expand=2); txt_new_user_login = ft.TextField(label="Login", expand=1)
txt_new_user_senha = ft.TextField(label="Senha", password=True, expand=1); dd_new_user_role = ft.Dropdown(label="Cargo", options=[ft.dropdown.Option("Operador"), ft.dropdown.Option("Admin"), ft.dropdown.Option("Visualizador")], value="Operador", expand=1)
btn_add_user = ft.ElevatedButton("Criar", icon=ft.Icons.ADD)
tabela_usuarios_sistema = ft.DataTable(columns=[ft.DataColumn(ft.Text("Nome")), ft.DataColumn(ft.Text("Login")), ft.DataColumn(ft.Text("Cargo")), ft.DataColumn(ft.Text("Data")), ft.DataColumn(ft.Text("Ações"))], rows=[], border=ft.border.all(1, "grey"), border_radius=8, expand=True)

txt_log_user = ft.TextField(label="User Log", expand=1); dd_log_acao = ft.Dropdown(label="Ação", options=[ft.dropdown.Option("TODOS")], value="TODOS", expand=1)
btn_filter_logs = ft.IconButton(icon=ft.Icons.SEARCH)
tabela_admin_ajustes = ft.DataTable(columns=[ft.DataColumn(ft.Text("Data")), ft.DataColumn(ft.Text("Técnico")), ft.DataColumn(ft.Text("SAP")), ft.DataColumn(ft.Text("Ajuste"), numeric=True), ft.DataColumn(ft.Text("Obs"))], rows=[], border=ft.border.all(1, "grey"), border_radius=8)
tabela_admin_logs_seguranca = ft.DataTable(columns=[ft.DataColumn(ft.Text("Data")), ft.DataColumn(ft.Text("User")), ft.DataColumn(ft.Text("Ação")), ft.DataColumn(ft.Text("Detalhes"))], rows=[], border=ft.border.all(1, "grey"), border_radius=8, expand=True)

def create_kpi_card_lote(titulo, valor_control, icone, cor):
    return ft.Container(padding=15, bgcolor=ft.Colors.with_opacity(0.05, cor), border=ft.border.all(1, cor), border_radius=8, expand=True, content=ft.Column([ft.Row([ft.Icon(icone, color=cor), ft.Text(titulo, color=ft.Colors.GREY_700, weight="bold")], spacing=5), valor_control], horizontal_alignment="center"))

painel_admin_wrapper = ft.Column(visible=False, expand=True)
painel_admin_tabs = ft.Tabs(selected_index=0, animation_duration=300, tabs=[], expand=True)


def build(page: ft.Page, app_state, file_picker_export_tecnico, file_picker_backup, file_picker_restore):
    page.app_state = app_state
    is_dark = (page.theme_mode == ft.ThemeMode.DARK)
    bg_color_bi = ft.Colors.GREY_900 if is_dark else "#f3f4f6"
    eh_visualizador = False
    if app_state.usuario_atual and app_state.usuario_atual.get('funcao') == 'Visualizador': eh_visualizador = True

    # --- FUNÇÕES DE CONTROLE DE DIÁLOGOS ---
    def fechar_dialogos(e):
        dialogos_para_fechar = list(page.overlay)
        page.overlay.clear()
        page.update()

    # --- MODAL DE VISUALIZAÇÃO EXPANDIDA ---
    def mostrar_painel_expandido(e, titulo, conteudo, explicacao_detalhada):
        bg_overlay = ft.Container(expand=True, bgcolor=ft.Colors.with_opacity(0.8, ft.Colors.BLACK), on_click=fechar_dialogos)
        btn_fechar_topo = ft.IconButton(ft.Icons.CLOSE, icon_size=30, icon_color=ft.Colors.RED_500, bgcolor=ft.Colors.WHITE, on_click=fechar_dialogos, tooltip="Fechar Janela")
        btn_fechar_base = ft.ElevatedButton("Fechar Visualização", icon=ft.Icons.CLOSE, on_click=fechar_dialogos, style=ft.ButtonStyle(bgcolor=ft.Colors.RED_600, color=ft.Colors.WHITE, padding=20))

        card_central = ft.Container(
            width=1200, height=800,
            bgcolor=ft.Colors.WHITE if not is_dark else ft.Colors.GREY_900,
            border_radius=15, padding=30,
            shadow=ft.BoxShadow(blur_radius=50, color=ft.Colors.BLACK),
            content=ft.Column([
                ft.Row([
                    ft.Column([
                        ft.Text(titulo, size=28, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                        ft.Text(explicacao_detalhada, size=16, color=ft.Colors.GREY_600)
                    ], expand=True),
                    btn_fechar_topo
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Divider(height=20, thickness=2),
                ft.Container(content=conteudo, expand=True, padding=10),
                ft.Divider(height=20),
                ft.Row([btn_fechar_base], alignment=ft.MainAxisAlignment.END)
            ])
        )
        overlay_stack = ft.Stack([bg_overlay, ft.Container(content=card_central, alignment=ft.alignment.center)], expand=True)
        page.overlay.append(overlay_stack)
        page.update()

    # --- HELPER: CRIAÇÃO DE CONTAINERS COM MENU ---
    def create_chart_wrapper(title, subtitle, content, info_text, height=400, col_span=6, footer_content=None, on_expand=None):
        def fechar_info(e):
            if hasattr(e.control, 'data') and e.control.data:
                e.control.data.open = False
                e.page.update()
            else:
                fechar_dialogos(e)

        def abrir_modal_info(e):
            dlg_info = ft.AlertDialog(
                title=ft.Row([ft.Icon(ft.Icons.INFO, color=ft.Colors.BLUE_700), ft.Text(title)]),
                content=ft.Container(
                    width=400,
                    content=ft.Column([
                        ft.Text(info_text, size=16, text_align=ft.TextAlign.JUSTIFY),
                        ft.Divider(),
                        ft.Text("Dica: Use o botão 'Expandir' para ver detalhes.", size=12, italic=True, color=ft.Colors.GREY)
                    ], tight=True)
                ),
                actions=[ft.TextButton("Entendi", on_click=fechar_info)]
            )
            dlg_info.actions[0].data = dlg_info 
            page.overlay.append(dlg_info)
            dlg_info.open = True
            page.update()

        menu_items = [ft.PopupMenuItem(text="Atualizar Widget", icon=ft.Icons.REFRESH, on_click=lambda e: carregar_dados_dashboard_ui()), ft.PopupMenuItem(text="Sobre este dado", icon=ft.Icons.INFO_OUTLINE, on_click=abrir_modal_info)]
        
        if on_expand:
            menu_items.insert(0, ft.PopupMenuItem(text="Expandir Visualização", icon=ft.Icons.FULLSCREEN, on_click=lambda e: on_expand(e)))

        menu_opcoes = ft.PopupMenuButton(icon=ft.Icons.MORE_HORIZ, tooltip="Opções", items=menu_items)

        main_content = [
            ft.Row([ft.Column([ft.Text(title, size=16, weight="bold", color=ft.Colors.BLUE_GREY_900), ft.Text(subtitle, size=11, color=ft.Colors.GREY_500)], spacing=2), menu_opcoes], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Divider(color="transparent", height=15),
            content
        ]
        if footer_content:
            main_content.append(ft.Container(height=10)); main_content.append(footer_content)

        return ft.Container(content=ft.Column(main_content, expand=True), bgcolor=ft.Colors.WHITE, padding=25, border_radius=16, shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.BLACK12), border=ft.border.all(1, ft.Colors.GREY_100), height=height, col={"xs": 12, "md": col_span})

    # =========================================================================
    # LÓGICA LOGIN
    # =========================================================================
    def fazer_login_admin(e=None):
        if txt_admin_senha.value == database.ADMIN_PASSWORD:
            painel_admin_login.visible = False; painel_admin_wrapper.visible = True 
            carregar_dados_dashboard_ui()
            carregar_admin_tecnicos_dropdown_ui(app_state)
            carregar_tabela_ajustes_admin_ui()
            carregar_admin_lotes_dropdown_ui()
            carregar_tabela_usuarios_ui() 
            carregar_logs_seguranca_ui()
            page.update()
        else:
            txt_admin_senha.error_text = "Senha Incorreta!"; txt_admin_senha.update()

    def bloquear_painel_admin(e=None):
        painel_admin_wrapper.visible = False; painel_admin_login.visible = True; txt_admin_senha.value = ""; page.update()

    # =========================================================================
    # LÓGICA DO DASHBOARD BI
    # =========================================================================
    
    def abrir_detalhes_acumulo(e, nome_tecnico):
        try:
            with sqlite3.connect(database.DB_NAME) as con:
                res_id = con.cursor().execute("SELECT id FROM tecnicos WHERE nome=?", (nome_tecnico,)).fetchone()
                if not res_id: return
                tecnico_id = res_id[0]
                query = """SELECT c.numero_caixa, COALESCE(c.sap, c.tipo_cabo), MAX(m.data_movimentacao) FROM cabos c JOIN movimentacoes m ON c.id = m.cabo_id WHERE c.tecnico_id = ? AND c.status = 'Com Técnico' AND m.tipo_movimentacao = 'Saída' GROUP BY c.id ORDER BY m.data_movimentacao ASC"""
                itens = con.cursor().execute(query, (tecnico_id,)).fetchall()
        except: return

        lista_detalhes = ft.Column(spacing=5, scroll=ft.ScrollMode.AUTO, height=300)
        for cx, tipo, data_str in itens:
            dias = 0; data_fmt = "N/A"
            try:
                dt_obj = datetime.strptime(data_str, "%Y-%m-%d %H:%M:%S")
                dias = (datetime.now() - dt_obj).days; data_fmt = dt_obj.strftime("%d/%m")
            except: pass
            cor = ft.Colors.GREEN_700
            if dias > 30: cor = ft.Colors.RED_700
            elif dias > 15: cor = ft.Colors.ORANGE_700
            lista_detalhes.controls.append(ft.Container(padding=10, border=ft.border.all(1, ft.Colors.GREY_300), border_radius=8, content=ft.Row([ft.Column([ft.Text(f"CX: {cx}", weight="bold"), ft.Text(str(tipo), size=10, color="grey")]), ft.Column([ft.Text(f"{dias} dias", color=cor, weight="bold"), ft.Text(f"Desde {data_fmt}", size=10)])], alignment="spaceBetween")))

        dlg = ft.AlertDialog(title=ft.Text(f"Detalhes: {nome_tecnico}"), content=ft.Container(width=400, content=lista_detalhes), actions=[ft.TextButton("Fechar", on_click=fechar_dialogos)])
        page.overlay.append(dlg); dlg.open = True; page.update()

    def carregar_dados_dashboard_ui():
        # KPIs
        kpis = database.get_admin_dashboard_kpis()
        txt_dash_users.value = str(kpis["usuarios"]); txt_dash_techs.value = str(kpis["tecnicos"]); txt_dash_stock.value = str(kpis["cabos_estoque"])
        txt_dash_value.value = f"R$ {kpis['valor_geral']:,.2f}"; txt_dash_value_rua.value = f"R$ {database.get_kpi_valor_em_posse():,.2f}"
        
        # Timeline
        timeline_data = database.get_analytics_timeline_movimentacoes()
        points = []; labels_x = []; total_movs_periodo = 0
        if timeline_data:
            for i, (data_str, count) in enumerate(timeline_data):
                total_movs_periodo += count
                d_obj = datetime.strptime(data_str, "%Y-%m-%d")
                points.append(ft.LineChartDataPoint(i, count, tooltip=f"{d_obj.strftime('%d/%m')}: {count}", tooltip_style=ft.TextStyle(weight="bold", color="white")))
                labels_x.append(ft.ChartAxisLabel(value=i, label=ft.Text(d_obj.strftime("%d/%m"), size=10)))
        chart_timeline_cabos.data_series = [ft.LineChartData(data_points=points, stroke_width=4, color=ft.Colors.CYAN_500, curved=True, stroke_cap_round=True, below_line_bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.CYAN_500))]
        chart_timeline_cabos.bottom_axis.labels = labels_x
        txt_resumo_fluxo.value = f"Fluxo Total (7d): {total_movs_periodo} | Pico estimado: Manhã (08h-10h)"

        # Pizza
        dist = database.get_analytics_distribuicao_estoque()
        chart_distribuicao.sections = [ft.PieChartSection(value=dist["Em Estoque"], color=ft.Colors.GREEN_500, radius=50), ft.PieChartSection(value=dist["Com Técnico"], color=ft.Colors.BLUE_500, radius=50), ft.PieChartSection(value=dist["Descartado"], color=ft.Colors.RED_400, radius=50)]
        row_legenda_pizza.controls = [criar_legenda_item(ft.Colors.GREEN_500, "Em Estoque", dist["Em Estoque"]), criar_legenda_item(ft.Colors.BLUE_500, "Na Rua", dist["Com Técnico"]), criar_legenda_item(ft.Colors.RED_400, "Descarte/Baixa", dist["Descartado"])]

        # Dados Avançados
        aging_data = [0, 0, 0, 0]; cobertura_rows = []; col_top_itens.controls.clear()
        
        global cache_produtividade_rows, cache_acumulo_rows, cache_sugestao_compras_rows, cache_top_itens_rows
        cache_produtividade_rows = []
        cache_acumulo_rows = []
        cache_sugestao_compras_rows = []
        cache_top_itens_rows = []

        try:
            with sqlite3.connect(database.DB_NAME) as con:
                cur = con.cursor()
                count_desc = cur.execute("SELECT COUNT(*) FROM movimentacoes WHERE tipo_movimentacao='Descarte'").fetchone()[0]
                count_said = cur.execute("SELECT COUNT(*) FROM movimentacoes WHERE tipo_movimentacao='Saída'").fetchone()[0]
                total_flow = count_said + count_desc
                txt_dash_perda.value = f"{(count_desc / total_flow * 100) if total_flow > 0 else 0:.1f}%"
                
                # Aging
                cur.execute("SELECT data_entrada FROM cabos WHERE status = 'Em Estoque'")
                for row in cur.fetchall():
                    try:
                        dt_ent = datetime.strptime(row[0], "%Y-%m-%d %H:%M:%S") if row[0] else datetime.now()
                        dias = (datetime.now() - dt_ent).days
                        if dias <= 30: aging_data[0] += 1
                        elif dias <= 60: aging_data[1] += 1
                        elif dias <= 90: aging_data[2] += 1
                        else: aging_data[3] += 1
                    except: pass
                
                # Cobertura
                est_atual = {}; cur.execute("SELECT COALESCE(sap, tipo_cabo), COUNT(*) FROM cabos WHERE status='Em Estoque' GROUP BY COALESCE(sap, tipo_cabo)")
                for s, qtd in cur.fetchall(): est_atual[s] = qtd
                
                dt_30d = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
                query_top = """SELECT COALESCE(c.sap, c.tipo_cabo), COUNT(*) as qtd FROM movimentacoes m JOIN cabos c ON m.cabo_id = c.id WHERE m.tipo_movimentacao='Saída' AND m.data_movimentacao >= ? GROUP BY COALESCE(c.sap, c.tipo_cabo) ORDER BY qtd DESC"""
                results_saida = cur.execute(query_top, (dt_30d,)).fetchall()
                
                # Top 3
                for i, (item_nome, item_qtd) in enumerate(results_saida[:3]):
                    col_top_itens.controls.append(ft.Container(padding=10, border_radius=5, bgcolor=ft.Colors.BLUE_50, content=ft.Row([ft.Text(f"#{i+1}", weight="bold", color=ft.Colors.BLUE_700), ft.Text(f"{str(item_nome)[:20]}...", size=12), ft.Container(expand=True), ft.Text(f"{item_qtd} un", weight="bold")])))
                if not results_saida: col_top_itens.controls.append(ft.Text("Sem movimentação recente.", size=12, italic=True))

                for i, (item_nome, item_qtd) in enumerate(results_saida[:50]):
                    cache_top_itens_rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(f"#{i+1}", weight="bold", color=ft.Colors.BLUE_700)), ft.DataCell(ft.Text(str(item_nome))), ft.DataCell(ft.Text(f"{item_qtd} un", weight="bold"))]))

                # Sugestão Compras
                query_saida_compras = """SELECT COALESCE(c.sap, c.tipo_cabo), COUNT(*) FROM movimentacoes m JOIN cabos c ON m.cabo_id = c.id WHERE m.tipo_movimentacao='Saída' AND m.data_movimentacao >= ? GROUP BY COALESCE(c.sap, c.tipo_cabo)"""
                for sap, saida_mes in cur.execute(query_saida_compras, (dt_30d,)).fetchall():
                    estoque = est_atual.get(sap, 0)
                    media_dia = saida_mes / 30
                    dias_cobertura = int(estoque / media_dia) if media_dia > 0 else 999
                    
                    if dias_cobertura < 20:
                        sugestao = int(media_dia * 30) - estoque
                        if sugestao > 0:
                            cache_sugestao_compras_rows.append(ft.DataRow(cells=[
                                ft.DataCell(ft.Text(f"CABO: {str(sap)[:20]}")),
                                ft.DataCell(ft.Text(str(estoque))),
                                ft.DataCell(ft.Text(f"{media_dia:.1f}/dia")),
                                ft.DataCell(ft.Text(f"+{sugestao}", color="blue", weight="bold")),
                                ft.DataCell(ft.Text("URGENTE" if dias_cobertura < 7 else "Normal", color="red" if dias_cobertura < 7 else "orange"))
                            ]))
                
                # Estoque Geral
                try:
                    cur.execute("SELECT descricao, quantidade, minimo_ideal FROM estoque_geral")
                    for desc, qtd, min_ideal in cur.fetchall():
                        qtd = int(qtd or 0); min_ideal = int(min_ideal or 0)
                        if qtd < min_ideal:
                            sugestao = min_ideal - qtd + 10
                            cache_sugestao_compras_rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(f"GERAL: {str(desc)[:20]}")), ft.DataCell(ft.Text(str(qtd))), ft.DataCell(ft.Text("-")), ft.DataCell(ft.Text(f"+{sugestao}", color="blue", weight="bold")), ft.DataCell(ft.Text("BAIXO", color="orange"))]))
                except: pass

                tabela_sugestao_compras.rows.clear()
                for row in cache_sugestao_compras_rows[:5]: tabela_sugestao_compras.rows.append(row)
                if not cache_sugestao_compras_rows: tabela_sugestao_compras.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text("Estoque Saudável")), ft.DataCell(ft.Text("-")), ft.DataCell(ft.Text("-")), ft.DataCell(ft.Text("-")), ft.DataCell(ft.Text("-"))]))

                # Cobertura Tabela
                for sap, saida_mes in results_saida:
                    estoque = est_atual.get(sap, 0)
                    dias_cobertura = int(estoque / (saida_mes / 30)) if saida_mes > 0 else 999
                    status = ft.Text("OK", color="green")
                    if dias_cobertura < 7: status = ft.Text("CRÍTICO", color="red", weight="bold")
                    elif dias_cobertura < 15: status = ft.Text("ALERTA", color="orange", weight="bold")
                    cobertura_rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(str(sap)[:40], size=13)), ft.DataCell(ft.Text(str(estoque), text_align="center")), ft.DataCell(ft.Text(str(saida_mes), text_align="center")), ft.DataCell(ft.Text(f"{dias_cobertura} dias", weight="bold", text_align="center")), ft.DataCell(status)]))
        except Exception as e: logging.error(f"Erro BI Avançado: {e}")

        chart_aging.bar_groups = [
            ft.BarChartGroup(x=0, bar_rods=[ft.BarChartRod(from_y=0, to_y=aging_data[0], color=ft.Colors.GREEN_400, width=60, border_radius=5, tooltip=f"Novos: {aging_data[0]}")], ),
            ft.BarChartGroup(x=1, bar_rods=[ft.BarChartRod(from_y=0, to_y=aging_data[1], color=ft.Colors.BLUE_400, width=60, border_radius=5, tooltip=f"Médio: {aging_data[1]}")], ),
            ft.BarChartGroup(x=2, bar_rods=[ft.BarChartRod(from_y=0, to_y=aging_data[2], color=ft.Colors.ORANGE_400, width=60, border_radius=5, tooltip=f"Antigo: {aging_data[2]}")], ),
            ft.BarChartGroup(x=3, bar_rods=[ft.BarChartRod(from_y=0, to_y=aging_data[3], color=ft.Colors.RED_400, width=60, border_radius=5, tooltip=f"Obssoleto: {aging_data[3]}")], ),
        ]
        chart_aging.bottom_axis.labels = [ft.ChartAxisLabel(value=0, label=ft.Text("0-30d")), ft.ChartAxisLabel(value=1, label=ft.Text("30-60d")), ft.ChartAxisLabel(value=2, label=ft.Text("60-90d")), ft.ChartAxisLabel(value=3, label=ft.Text("90d+"))]
        tabela_cobertura_estoque.rows = cobertura_rows

        ranking = database.get_ranking_tecnicos_completo()
        
        tabela_top_produtividade.rows.clear()
        top_prod = sorted(ranking, key=lambda x: x[2], reverse=True)
        for nome, posse, consumo in top_prod[:5]:
            if consumo > 0: tabela_top_produtividade.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(nome, size=12)), ft.DataCell(ft.Text(str(consumo), weight="bold")), ft.DataCell(ft.Container(content=ft.Text("Alta Performance", size=10, color="white"), bgcolor="green", padding=5, border_radius=4))]))
        for nome, posse, consumo in top_prod:
            cache_produtividade_rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(nome)), ft.DataCell(ft.Text(str(consumo), weight="bold")), ft.DataCell(ft.Text("Alta" if consumo > 10 else "Média" if consumo > 5 else "Baixa")), ft.DataCell(ft.Text(str(posse)))]))

        tabela_alerta_acumulo.rows.clear()
        acumuladores = [r for r in ranking if r[1] >= 1]
        acumuladores.sort(key=lambda x: x[1], reverse=True)
        for nome, posse, consumo in acumuladores[:6]:
            risco = "Baixo"; cor_risco = ft.Colors.GREEN
            if posse > 3: risco = "Médio"; cor_risco = ft.Colors.ORANGE
            if posse > 5 and consumo < 2: risco = "CRÍTICO"; cor_risco = ft.Colors.RED
            btn_detalhes = ft.IconButton(icon=ft.Icons.ZOOM_IN, icon_color=ft.Colors.BLUE_600, tooltip="Ver detalhes", on_click=lambda e, n=nome: abrir_detalhes_acumulo(e, n))
            tabela_alerta_acumulo.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(nome, size=12, weight="bold")), ft.DataCell(ft.Text(str(posse), weight="bold", size=13)), ft.DataCell(ft.Text(risco, color=cor_risco, size=11, weight="bold")), ft.DataCell(btn_detalhes)]))
        for nome, posse, consumo in acumuladores:
            risco = "Baixo"; cor_risco = ft.Colors.GREEN
            if posse > 3: risco = "Médio"; cor_risco = ft.Colors.ORANGE
            if posse > 5 and consumo < 2: risco = "CRÍTICO"; cor_risco = ft.Colors.RED
            cache_acumulo_rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(nome)), ft.DataCell(ft.Text(str(posse), weight="bold")), ft.DataCell(ft.Text(risco, color=cor_risco, weight="bold")), ft.DataCell(ft.Text(f"Uso: {consumo}/mês"))]))

        # --- FUNÇÕES DE EXPANSÃO (MODAIS) ---
        def expandir_aging(e):
            chart_big = ft.BarChart(
                bar_groups=[
                    ft.BarChartGroup(x=0, bar_rods=[ft.BarChartRod(from_y=0, to_y=aging_data[0], color=ft.Colors.GREEN_400, width=120, border_radius=10, tooltip=f"{aging_data[0]} caixas novas")]), 
                    ft.BarChartGroup(x=1, bar_rods=[ft.BarChartRod(from_y=0, to_y=aging_data[1], color=ft.Colors.BLUE_400, width=120, border_radius=10, tooltip=f"{aging_data[1]} caixas média")]), 
                    ft.BarChartGroup(x=2, bar_rods=[ft.BarChartRod(from_y=0, to_y=aging_data[2], color=ft.Colors.ORANGE_400, width=120, border_radius=10, tooltip=f"{aging_data[2]} caixas antigas")]), 
                    ft.BarChartGroup(x=3, bar_rods=[ft.BarChartRod(from_y=0, to_y=aging_data[3], color=ft.Colors.RED_400, width=120, border_radius=10, tooltip=f"{aging_data[3]} caixas obsoletas")]), 
                ],
                border=ft.border.all(1, ft.Colors.TRANSPARENT),
                left_axis=ft.ChartAxis(labels_size=50, title=ft.Text("Quantidade de Caixas", size=16)),
                bottom_axis=ft.ChartAxis(labels_size=16, labels=[ft.ChartAxisLabel(value=0, label=ft.Text("0-30 DIAS")), ft.ChartAxisLabel(value=1, label=ft.Text("30-60 DIAS")), ft.ChartAxisLabel(value=2, label=ft.Text("60-90 DIAS")), ft.ChartAxisLabel(value=3, label=ft.Text("+90 DIAS"))]),
                horizontal_grid_lines=ft.ChartGridLines(color=ft.Colors.GREY_300, width=1, dash_pattern=[5, 5]),
                expand=True
            )
            mostrar_painel_expandido(e, "Envelhecimento do Estoque (Aging)", ft.Container(content=chart_big, padding=30, expand=True), "Este gráfico classifica seu estoque pela data de entrada. Barras vermelhas representam dinheiro parado há mais de 3 meses. Ação sugerida: Identifique estes itens e force o uso antes de compras novas.")

        def expandir_cobertura(e):
            tabela_big = ft.DataTable(
                columns=[ft.DataColumn(ft.Text("Material (SAP)", weight="bold")), ft.DataColumn(ft.Text("Estoque Atual", weight="bold"), numeric=True), ft.DataColumn(ft.Text("Saída Mensal", weight="bold"), numeric=True), ft.DataColumn(ft.Text("Cobertura (Dias)", weight="bold"), numeric=True), ft.DataColumn(ft.Text("Status", weight="bold"))],
                rows=cobertura_rows, heading_row_height=60, data_row_min_height=50, column_spacing=30, expand=True
            )
            mostrar_painel_expandido(e, "Relatório de Cobertura de Estoque (Cabos)", ft.Column([tabela_big], scroll=ft.ScrollMode.AUTO, expand=True), "Analisa o consumo dos últimos 30 dias para prever quando seu estoque vai acabar. Use para antecipar compras antes que falte.")

        def expandir_produtividade(e):
            tabela_big = ft.DataTable(
                columns=[ft.DataColumn(ft.Text("Técnico", weight="bold")), ft.DataColumn(ft.Text("Baixas (30d)", weight="bold"), numeric=True), ft.DataColumn(ft.Text("Classificação", weight="bold")), ft.DataColumn(ft.Text("Em Posse", weight="bold"), numeric=True)],
                rows=cache_produtividade_rows, heading_row_height=60, data_row_min_height=50, column_spacing=30, expand=True
            )
            mostrar_painel_expandido(e, "Ranking de Produtividade Completo", ft.Column([tabela_big], scroll=ft.ScrollMode.AUTO, expand=True), "Lista de todos os técnicos ordenados por volume de baixas realizadas. Use para bonificações ou cobranças de meta.")

        def expandir_acumulo(e):
            tabela_big = ft.DataTable(
                columns=[ft.DataColumn(ft.Text("Técnico", weight="bold")), ft.DataColumn(ft.Text("Em Posse", weight="bold"), numeric=True), ft.DataColumn(ft.Text("Risco", weight="bold")), ft.DataColumn(ft.Text("Detalhes de Consumo", weight="bold"))],
                rows=cache_acumulo_rows, heading_row_height=60, data_row_min_height=50, column_spacing=30, expand=True
            )
            mostrar_painel_expandido(e, "Relatório de Acúmulo e Risco (Completo)", ft.Column([tabela_big], scroll=ft.ScrollMode.AUTO, expand=True), "Técnicos com material em posse. Atenção para Riscos Críticos (Muito material, pouco uso). Pode indicar 'estoque paralelo' na viatura.")

        def expandir_top3(e): 
            tabela_big = ft.DataTable(
                columns=[ft.DataColumn(ft.Text("Ranking", weight="bold")), ft.DataColumn(ft.Text("Material / Cabo", weight="bold")), ft.DataColumn(ft.Text("Volume de Saída (30d)", weight="bold"), numeric=True)],
                rows=cache_top_itens_rows, heading_row_height=60, data_row_min_height=50, column_spacing=30, expand=True
            )
            mostrar_painel_expandido(e, "Curva ABC Completa (Top 50 - Cabos)", ft.Column([tabela_big], scroll=ft.ScrollMode.AUTO, expand=True), "Lista dos 50 materiais com maior volume de saída nos últimos 30 dias. Estes itens representam a maior parte do seu custo operacional.")

        def expandir_timeline(e):
            chart_big = ft.LineChart(
                data_series=[ft.LineChartData(data_points=points, stroke_width=5, color=ft.Colors.CYAN_500, curved=True, stroke_cap_round=True, below_line_bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.CYAN_500))],
                border=ft.border.all(1, ft.Colors.TRANSPARENT), left_axis=ft.ChartAxis(labels_size=40), bottom_axis=ft.ChartAxis(labels_size=14, labels_interval=1), tooltip_bgcolor=ft.Colors.with_opacity(0.9, ft.Colors.BLUE_GREY_900), min_y=0, expand=True
            )
            mostrar_painel_expandido(e, "Fluxo Detalhado (7 Dias)", ft.Container(content=chart_big, padding=30, expand=True), "Evolução diária de movimentação. Use para identificar dias de pico (ex: Segunda-feira) e preparar a equipe do almoxarifado.")

        def expandir_distribuicao(e):
            chart_big = ft.PieChart(
                sections=[
                    ft.PieChartSection(value=dist["Em Estoque"], color=ft.Colors.GREEN_500, radius=100, title=f"{dist['Em Estoque']}", title_style=ft.TextStyle(size=18, weight="bold", color="white")),
                    ft.PieChartSection(value=dist["Com Técnico"], color=ft.Colors.BLUE_500, radius=100, title=f"{dist['Com Técnico']}", title_style=ft.TextStyle(size=18, weight="bold", color="white")),
                    ft.PieChartSection(value=dist["Descartado"], color=ft.Colors.RED_400, radius=100, title=f"{dist['Descartado']}", title_style=ft.TextStyle(size=18, weight="bold", color="white"))
                ],
                sections_space=5, center_space_radius=80, expand=True
            )
            mostrar_painel_expandido(e, "Distribuição Atual do Estoque", ft.Container(content=chart_big, padding=30, expand=True), "Visão macro da alocação de ativos. Idealmente, a maior parte deve estar 'Em Estoque' (Verde) ou 'Com Técnico' (Azul) girando rápido.")

        def expandir_sugestao(e):
            tabela_big = ft.DataTable(
                columns=[
                    ft.DataColumn(ft.Text("Item / Material", weight="bold")),
                    ft.DataColumn(ft.Text("Saldo Atual", weight="bold"), numeric=True),
                    ft.DataColumn(ft.Text("Consumo Médio (Dia)", weight="bold"), numeric=True),
                    ft.DataColumn(ft.Text("Sugestão Compra", weight="bold"), numeric=True),
                    ft.DataColumn(ft.Text("Nível de Urgência", weight="bold")),
                ],
                rows=cache_sugestao_compras_rows, 
                heading_row_height=60, data_row_min_height=50, column_spacing=30, expand=True
            )
            mostrar_painel_expandido(e, "Relatório de Compras (IA Forecast)", ft.Column([tabela_big], scroll=ft.ScrollMode.AUTO, expand=True), "Lista de materiais que precisam de reposição. 'Urgente' significa risco de ruptura iminente (estoque < 7 dias).")

        # Configuração dos Cards com os textos de Ajuda Detalhados
        card_aging_wrapper = create_chart_wrapper("Envelhecimento (Aging)", "Tempo de estoque parado", chart_aging, "Este gráfico mostra há quanto tempo suas caixas estão paradas no estoque. \n\n- Verde: <30 dias (Giro Rápido)\n- Vermelho: >90 dias (Dinheiro Parado)\n\nFoque em usar o estoque antigo primeiro (FIFO).", col_span=6, on_expand=expandir_aging)
        
        card_compras_wrapper = create_chart_wrapper(
            "Sugestão de Compras (IA)", 
            "Baseado no giro e estoque mínimo", 
            tabela_sugestao_compras, 
            "O sistema analisa o consumo dos últimos 30 dias. Se o seu estoque atual durar menos de 20 dias, ele sugere uma compra para repor o nível de segurança. \n\nTambém monitora itens do catálogo geral abaixo do mínimo.", 
            col_span=6, 
            height=400, 
            on_expand=expandir_sugestao
        )

        card_cobertura_wrapper = create_chart_wrapper(
            "Cobertura de Estoque (Cabos)", 
            "Dias restantes estimados", 
            tabela_cobertura_estoque, 
            "Cálculo: Estoque Atual / Média de Saída Diária.\nEx: Se você tem 100 bobinas e usa 10 por dia, sua cobertura é de 10 dias.\n\nUse isso para planejar compras com antecedência.", 
            col_span=12, height=250, on_expand=expandir_cobertura
        )
        
        card_top3_wrapper = create_chart_wrapper(
            "Curva ABC (Cabos)", 
            "Materiais com maior saída", 
            col_top_itens, 
            "Princípio de Pareto: 20% dos itens geram 80% do movimento.\nEstes são os itens que não podem faltar jamais na sua operação.", 
            col_span=12, height=140, on_expand=expandir_top3
        )

        card_produtividade_wrapper = create_chart_wrapper("Eficiência Operacional", "Quem mais produz (baixas)", tabela_top_produtividade, "Técnicos que mais consomem material. Alto consumo geralmente indica alta produtividade em instalações.", col_span=6, on_expand=expandir_produtividade)
        card_acumulo_wrapper = create_chart_wrapper("Alerta de Acúmulo", "Técnicos segurando material", tabela_alerta_acumulo, "Técnicos que retiraram material mas não deram baixa.\nRisco: Material esquecido no carro, perda ou furto.\nAção: Cobrar devolução ou baixa.", col_span=6, on_expand=expandir_acumulo)

        row_novos_paineis.controls = [
            criar_titulo_secao("Inteligência de Estoque", ft.Icons.QUERY_STATS),
            card_aging_wrapper, 
            card_compras_wrapper,
            ft.Container(content=ft.Column([card_cobertura_wrapper, card_top3_wrapper]), col={"xs": 12, "md": 12}) # Reorganizado para caber melhor
        ]
        
        # Atualiza a Row inferior (Gestão de Equipe)
        row_equipe = ft.ResponsiveRow([
            criar_titulo_secao("Gestão de Equipe", ft.Icons.PEOPLE),
            card_produtividade_wrapper, 
            card_acumulo_wrapper
        ])

        # Atualiza o layout principal
        # Recria estrutura da Tab Dashboard para inserir os títulos e novos containers
        
        # Cabeçalho dos Gráficos Top
        row_graficos_top = ft.ResponsiveRow([
            criar_titulo_secao("Análise Financeira e Fluxo", ft.Icons.MONETIZATION_ON),
            create_chart_wrapper("Distribuição de Estoque (Cabos)", "Visão geral", chart_distribuicao, "Visão macro da alocação de ativos.", col_span=4, footer_content=row_legenda_pizza, on_expand=expandir_distribuicao),
            create_chart_wrapper("Fluxo de Cabos (7 Dias)", "Saídas diárias", chart_timeline_cabos, "Movimentação diária.", col_span=8, footer_content=txt_resumo_fluxo, on_expand=expandir_timeline)
        ])

        # Atualiza container principal
        # Índice 4 era onde estavam os gráficos. Vamos reconstruir a lista de controles
        controles_dash = tab_dashboard.content.controls
        
        # Mantém cabeçalho e cards (índices 0, 1, 2)
        novos_controles = controles_dash[:3] 
        novos_controles.append(row_graficos_top)
        novos_controles.append(ft.Divider(height=20, color="transparent"))
        novos_controles.append(row_novos_paineis)
        novos_controles.append(ft.Divider(height=20, color="transparent"))
        novos_controles.append(row_equipe)
        
        tab_dashboard.content.controls = novos_controles
        
        if page: page.update()

    # =========================================================================
    # LÓGICA DE TÉCNICOS E OUTROS (MANTIDO IGUAL À V63)
    # =========================================================================
    def filtrar_admin_tecnicos(e):
        texto_filtro = e.control.value.lower()
        if not texto_filtro: dd_admin_tecnicos.options = master_tecnicos_list
        else: dd_admin_tecnicos.options = [o for o in master_tecnicos_list if texto_filtro in o.text.lower()]
        dd_admin_tecnicos.update()

    def on_admin_tecnico_selected(e):
        tecnico_id_str = e.control.value
        app_state.admin_tecnico_id_selecionado = None 
        if not tecnico_id_str: container_admin_tec_info.visible = False; page.update(container_admin_tec_info); return
        try:
            tecnico_id = int(tecnico_id_str)
            app_state.admin_tecnico_id_selecionado = tecnico_id
            dados = database.get_tecnico_details_admin(tecnico_id)
            if not dados: return
            info, _, ajustes, descartes = dados.values()
            txt_admin_tec_nome.value = info[0]
            txt_admin_tec_matricula.value = info[1]
            txt_admin_tec_data_cadastro.value = info[2] or "N/D"
            coluna_estoque_detalhado.controls.clear()
            with sqlite3.connect(database.DB_NAME) as con:
                itens = con.cursor().execute("SELECT numero_caixa, tipo_cabo, metragem_total FROM cabos WHERE tecnico_id=? AND status='Com Técnico'", (tecnico_id,)).fetchall()
                if not itens: coluna_estoque_detalhado.controls.append(ft.Text("Sem itens"))
                else: 
                     for it in itens: coluna_estoque_detalhado.controls.append(ft.Text(f"{it[0]} - {it[1]} ({it[2]}m)"))
            tabela_admin_tec_descartes.rows.clear()
            for item in descartes: tabela_admin_tec_descartes.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(item[0])), ft.DataCell(ft.Text(item[1])), ft.DataCell(ft.Text(item[2]))]))
            container_admin_tec_info.visible = True; page.update()
        except: pass

    def atualizar_tecnico_admin_click(e):
        if eh_visualizador: return
        tid = app_state.admin_tecnico_id_selecionado
        if not tid: return
        try:
            database.update_tecnico(tid, txt_admin_tec_nome.value, txt_admin_tec_matricula.value.upper())
            page.snack_bar = ft.SnackBar(ft.Text("Atualizado!"), bgcolor=ft.Colors.GREEN); page.snack_bar.open=True; page.update()
        except Exception as ex: page.snack_bar = ft.SnackBar(ft.Text(f"Erro: {ex}"), bgcolor=ft.Colors.RED); page.snack_bar.open=True; page.update()

    def confirmar_exclusao_tecnico_click(e):
        if eh_visualizador: return
        tid = app_state.admin_tecnico_id_selecionado
        if not tid: return
        def on_confirm(ev):
            database.delete_tecnico(tid); fechar_dialogos(ev); bloquear_painel_admin()
        dlg = ft.AlertDialog(title=ft.Text("Excluir?"), content=ft.Text("Irreversível."), actions=[ft.TextButton("Cancelar", on_click=fechar_dialogos), ft.FilledButton("Sim", on_click=on_confirm, style=ft.ButtonStyle(bgcolor=ft.Colors.RED))])
        page.overlay.append(dlg); dlg.open=True; page.update()

    def exportar_dados_tecnico_click(e):
        if not app_state.admin_tecnico_id_selecionado: return
        file_picker_export_tecnico.save_file(dialog_title="Salvar Relatório", file_name=f"tecnico_report.xlsx", allowed_extensions=["xlsx"])

    def filtrar_admin_lotes(e):
        tf = e.control.value.lower()
        if not tf: dd_admin_lotes.options = master_lotes_list
        else: dd_admin_lotes.options = [o for o in master_lotes_list if tf in o.text.lower()]
        dd_admin_lotes.update()
    
    def on_admin_lote_selected(e):
        lote = e.control.value
        if not lote: container_admin_lote_info.visible = False; page.update(); return
        try:
            stats, status_lote, descartes_lote = database.get_lote_details(lote)
            txt_lote_total.value, txt_lote_estoque.value = str(stats['total']), str(stats['estoque'])
            txt_lote_tecnicos.value, txt_lote_descartados.value = str(stats['tecnicos']), str(stats['descartados'])
            tabela_admin_lote_status.rows.clear()
            for r in status_lote: tabela_admin_lote_status.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(r[0])), ft.DataCell(ft.Text(r[1])), ft.DataCell(ft.Text(r[2] or "---"))]))
            tabela_admin_lote_descartes.rows.clear()
            for r in descartes_lote: tabela_admin_lote_descartes.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(r[0])), ft.DataCell(ft.Text(r[1] or "(N/A)")), ft.DataCell(ft.Text(r[2]))]))
            container_admin_lote_info.visible = True; page.update()
        except: pass

    def editar_funcao_click(uid, cur, nom):
        if eh_visualizador: return
        dd = ft.Dropdown(options=[ft.dropdown.Option("Operador"), ft.dropdown.Option("Visualizador"), ft.dropdown.Option("Admin")], value=cur)
        def save(e):
            database.update_user_role(uid, dd.value)
            database.registrar_log_seguranca("Admin", "ALTERAR_ROLE", f"Alterou função de {nom} para {dd.value}")
            fechar_dialogos(e); carregar_tabela_usuarios_ui()
        dlg = ft.AlertDialog(title=ft.Text(f"Função de {nom}"), content=dd, actions=[ft.TextButton("Cancelar", on_click=fechar_dialogos), ft.FilledButton("Salvar", on_click=save)])
        page.overlay.append(dlg); dlg.open = True; page.update()

    def resetar_senha_usuario_click(uid):
        if eh_visualizador: return
        def conf(e):
            database.reset_password_admin(uid, "123456"); fechar_dialogos(e)
            page.snack_bar = ft.SnackBar(ft.Text("Senha virou 123456"), bgcolor="green"); page.snack_bar.open=True; page.update()
        dlg = ft.AlertDialog(title=ft.Text("Resetar?"), content=ft.Text("Senha será 123456."), actions=[ft.TextButton("Cancelar", on_click=fechar_dialogos), ft.FilledButton("Resetar", on_click=conf)])
        page.overlay.append(dlg); dlg.open = True; page.update()

    def excluir_usuario_click(uid):
        if eh_visualizador: return
        def conf(e):
            database.delete_user_admin(uid); fechar_dialogos(e); carregar_tabela_usuarios_ui()
        dlg = ft.AlertDialog(title=ft.Text("Excluir?"), content=ft.Text("Irreversível."), actions=[ft.TextButton("Cancelar", on_click=fechar_dialogos), ft.FilledButton("Excluir", on_click=conf, style=ft.ButtonStyle(bgcolor="red"))])
        page.overlay.append(dlg); dlg.open = True; page.update()

    def carregar_tabela_usuarios_ui():
        tabela_usuarios_sistema.rows.clear()
        try:
            for u in database.get_users_admin():
                if len(u) == 6: uid, nome, login, email, dt, func = u
                else: uid, nome, login, email, dt = u; func = "Operador"
                tabela_usuarios_sistema.rows.append(ft.DataRow(cells=[
                    ft.DataCell(ft.Text(nome)), ft.DataCell(ft.Text(login, weight="bold")), ft.DataCell(ft.Text(func)), ft.DataCell(ft.Text(dt)),
                    ft.DataCell(ft.Row([ft.IconButton(ft.Icons.LOCK_RESET, on_click=lambda e, i=uid: resetar_senha_usuario_click(i)), ft.IconButton(ft.Icons.BADGE, on_click=lambda e, i=uid, f=func, n=nome: editar_funcao_click(i,f,n)), ft.IconButton(ft.Icons.DELETE_FOREVER, icon_color="red", on_click=lambda e, i=uid: excluir_usuario_click(i))]))
                ]))
            if page: page.update(tabela_usuarios_sistema)
        except: pass

    def salvar_novo_usuario_admin(e):
        if eh_visualizador: return
        n, l, s, r = txt_new_user_nome.value, txt_new_user_login.value, txt_new_user_senha.value, dd_new_user_role.value
        if not all([n, l, s, r]): return
        hoje = datetime.now().strftime("%Y-%m-%d")
        suc, msg = database.cadastrar_usuario_sistema(n, l, s, "", hoje, hoje, funcao=r)
        if suc:
            txt_new_user_nome.value = ""; txt_new_user_login.value = ""; txt_new_user_senha.value = ""; carregar_tabela_usuarios_ui()
            page.snack_bar = ft.SnackBar(ft.Text(f"Usuário {l} criado!"), bgcolor="green"); page.snack_bar.open=True; page.update()
        else: page.snack_bar = ft.SnackBar(ft.Text(f"Erro: {msg}"), bgcolor="red"); page.snack_bar.open=True; page.update()

    def carregar_logs_seguranca_ui(e=None):
        tabela_admin_logs_seguranca.rows.clear()
        try:
            logs = database.get_logs_seguranca_admin(filtro_user=txt_log_user.value, filtro_acao=dd_log_acao.value, limit=100)
            for row in logs: tabela_admin_logs_seguranca.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(row[0], size=12)), ft.DataCell(ft.Text(row[1], weight="bold")), ft.DataCell(ft.Text(row[2])), ft.DataCell(ft.Text(row[3], size=12))]))
            if page: page.update(tabela_admin_logs_seguranca)
        except: pass

    # Eventos
    txt_admin_senha.on_submit = fazer_login_admin; btn_admin_login.on_click = fazer_login_admin
    txt_filtro_admin_tecnicos.on_change = filtrar_admin_tecnicos; dd_admin_tecnicos.on_change = on_admin_tecnico_selected
    txt_filtro_admin_lotes.on_change = filtrar_admin_lotes; dd_admin_lotes.on_change = on_admin_lote_selected
    btn_add_user.on_click = salvar_novo_usuario_admin
    btn_filter_logs.on_click = carregar_logs_seguranca_ui; txt_log_user.on_submit = carregar_logs_seguranca_ui; dd_log_acao.on_change = carregar_logs_seguranca_ui
    
    app_state.refresh_funcs['admin_atualizar_dados'] = carregar_dados_dashboard_ui
    app_state.refresh_funcs['admin_carregar_dropdowns_tec'] = lambda: carregar_admin_tecnicos_dropdown_ui(app_state)
    app_state.refresh_funcs['admin_carregar_dropdowns_lote'] = carregar_admin_lotes_dropdown_ui
    app_state.refresh_funcs['admin_check_login'] = lambda: page.update(painel_admin_login, painel_admin_wrapper)

    # --- MONTAGEM DAS ABAS ---
    
    # 1. ABA DASHBOARD (NOVO VISUAL)
    # Inicializa variáveis vazias para serem populadas
    row_novos_paineis = ft.ResponsiveRow(controls=[], spacing=20)
    row_equipe = ft.ResponsiveRow(controls=[], spacing=20)
    row_graficos_top = ft.ResponsiveRow(controls=[], spacing=20)

    tab_dashboard = ft.Container(
        padding=20, bgcolor=bg_color_bi,
        content=ft.Column(scroll=ft.ScrollMode.HIDDEN, controls=[
            ft.Row([
                ft.Text("Centro de Comando", size=28, weight="bold", color=ft.Colors.BLUE_GREY_900),
                ft.IconButton(ft.Icons.REFRESH, on_click=lambda e: carregar_dados_dashboard_ui(), tooltip="Atualizar Dados")
            ], alignment="spaceBetween"),
            ft.Divider(height=20, color="transparent"),
            
            # Cards
            ft.ResponsiveRow(controls=[
                create_bi_card("VALOR EM ESTOQUE", txt_dash_value, ft.Icons.MONETIZATION_ON, "#10b981", "#059669"),
                create_bi_card("VALOR NA RUA", txt_dash_value_rua, ft.Icons.MONEY_OFF, "#ef4444", "#b91c1c", "Risco Financeiro"),
                create_bi_card("PERDA (DESCARTE)", txt_dash_perda, ft.Icons.DELETE_FOREVER, "#f59e0b", "#d97706"), 
                create_bi_card("USUÁRIOS", txt_dash_users, ft.Icons.GROUP, "#3b82f6", "#2563eb"),
                create_bi_card("ESTOQUE (UN)", txt_dash_stock, ft.Icons.INVENTORY_2, "#8b5cf6", "#7c3aed"),
            ], spacing=15, run_spacing=15),
            
            ft.Divider(height=20, color="transparent"),
            
            # Gráficos (Placeholder)
            row_graficos_top,
            
            ft.Divider(height=20, color="transparent"),
            
            # Novos Painéis (Placeholder)
            row_novos_paineis,

            ft.Divider(height=20, color="transparent"),
            
            # Tabelas Equipe (Placeholder)
            row_equipe
        ])
    )

    # 2. ABA TÉCNICOS
    btn_save_tec = ft.FilledButton("Salvar Alterações", icon=ft.Icons.SAVE, on_click=atualizar_tecnico_admin_click, disabled=eh_visualizador)
    btn_del_tec = ft.FilledButton("Excluir Técnico", icon=ft.Icons.DELETE_FOREVER, style=ft.ButtonStyle(bgcolor=ft.Colors.RED), on_click=confirmar_exclusao_tecnico_click, disabled=eh_visualizador)
    btn_export_tec = ft.OutlinedButton("Exportar Relatório", icon=ft.Icons.DOWNLOAD, on_click=exportar_dados_tecnico_click)
    
    container_admin_tec_info.controls = [
        ft.Row([txt_admin_tec_nome, txt_admin_tec_matricula, ft.Column([ft.Text("Cadastrado em:", size=10), txt_admin_tec_data_cadastro])]),
        ft.Row([btn_save_tec, btn_del_tec, btn_export_tec]),
        ft.Divider(), ft.Text("Estoque em Posse", weight="bold"), 
        ft.Container(content=coluna_estoque_detalhado, height=300, padding=10, border=ft.border.all(1, ft.Colors.GREY_300), border_radius=8),
        ft.Divider(), ft.Text("Histórico de Descartes", weight="bold"),
        ft.Container(content=tabela_admin_tec_descartes, height=200, border=ft.border.all(1, ft.Colors.GREY_300), border_radius=8, padding=10)
    ]
    
    tab_tecnicos = ft.Container(padding=20, content=ft.Column(scroll=ft.ScrollMode.ADAPTIVE, controls=[
        ft.Text("Gestão de Técnicos", size=28, weight="bold"), 
        ft.Card(elevation=2, content=ft.Container(padding=15, content=ft.Column([ft.Text("Selecionar Técnico", weight="bold"), ft.Row([txt_filtro_admin_tecnicos, ft.IconButton(icon=ft.Icons.REFRESH, on_click=lambda e: carregar_admin_tecnicos_dropdown_ui(app_state))]), dd_admin_tecnicos]))), 
        ft.Container(height=10), 
        ft.Container(bgcolor=ft.Colors.WHITE, padding=25, border_radius=10, shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.BLACK12), content=container_admin_tec_info)
    ]))

    # 3. ABA LOTES
    container_admin_lote_info.controls = [
        ft.Row([create_kpi_card_lote("Total no Lote", txt_lote_total, ft.Icons.ALL_INBOX, ft.Colors.BLUE), create_kpi_card_lote("Em Estoque", txt_lote_estoque, ft.Icons.INVENTORY_2, ft.Colors.GREEN), create_kpi_card_lote("Com Técnicos", txt_lote_tecnicos, ft.Icons.PERSON, ft.Colors.ORANGE), create_kpi_card_lote("Descartados", txt_lote_descartados, ft.Icons.DELETE, ft.Colors.RED)]),
        ft.Divider(), ft.Text("Status Individual das Caixas", weight="bold"),
        ft.Container(content=tabela_admin_lote_status, height=300, border=ft.border.all(1, ft.Colors.GREY_300), border_radius=8),
        ft.Divider(), ft.Text("Histórico de Descartes deste Lote", weight="bold"),
        ft.Container(content=tabela_admin_lote_descartes, height=200, border=ft.border.all(1, ft.Colors.GREY_300), border_radius=8)
    ]
    tab_lotes = ft.Container(padding=20, content=ft.Column(scroll=ft.ScrollMode.ADAPTIVE, controls=[
        ft.Text("Rastreabilidade", size=28, weight="bold"), 
        ft.Row([txt_filtro_admin_lotes, ft.IconButton(icon=ft.Icons.REFRESH, on_click=carregar_admin_lotes_dropdown_ui)]), 
        dd_admin_lotes, 
        ft.Container(bgcolor=ft.Colors.WHITE, padding=20, border_radius=10, shadow=ft.BoxShadow(blur_radius=8, color=ft.Colors.BLACK12), content=container_admin_lote_info)
    ]))

    # 4. ABA USUÁRIOS
    tab_usuarios = ft.Container(padding=20, content=ft.Column(scroll=ft.ScrollMode.ADAPTIVE, controls=[
        ft.Text("Gestão de Acesso", size=28, weight="bold"),
        ft.Card(elevation=2, content=ft.Container(padding=15, content=ft.Column([ft.Row([ft.Icon(ft.Icons.PERSON_ADD), ft.Text("Novo Acesso", weight="bold")]), ft.Row([txt_new_user_nome, txt_new_user_login]), ft.Row([txt_new_user_senha, dd_new_user_role, btn_add_user])]))),
        ft.Divider(), ft.Row([ft.Text("Usuários Cadastrados", size=18, weight="bold"), ft.IconButton(ft.Icons.REFRESH, on_click=lambda e: carregar_tabela_usuarios_ui())], alignment="spaceBetween"),
        ft.Container(bgcolor=ft.Colors.WHITE, padding=10, border_radius=10, shadow=ft.BoxShadow(blur_radius=5, color=ft.Colors.BLACK12), content=tabela_usuarios_sistema)
    ]))

    # 5. ABA SISTEMA
    def open_reset_confirm_dialog(action):
        if eh_visualizador: return
        def conf(e):
            if action=="cabos": database.reset_cabos_db()
            else: database.reset_tecnicos_db()
            database.registrar_log_seguranca("Admin", "RESET_BANCO", f"Zerar tabela {action}"); fechar_dialogos(e); bloquear_painel_admin()
        dlg = ft.AlertDialog(title=ft.Text("PERIGO"), content=ft.Text(f"Zerar {action}?"), actions=[ft.TextButton("Cancelar", on_click=fechar_dialogos), ft.FilledButton("SIM", on_click=conf, style=ft.ButtonStyle(bgcolor="red"))])
        page.overlay.append(dlg); dlg.open=True; page.update()

    tab_sistema = ft.Container(padding=20, content=ft.Column(scroll=ft.ScrollMode.ADAPTIVE, controls=[
        ft.Text("Sistema & Auditoria", size=28, weight="bold"),
        ft.Card(elevation=2, content=ft.Container(padding=20, content=ft.Column([
            ft.Row([ft.Icon(ft.Icons.SECURITY, color=ft.Colors.RED_700), ft.Text("Logs de Segurança", weight="bold", size=18)]),
            ft.Row([txt_log_user, dd_log_acao, ft.Container(btn_filter_logs, padding=5, border=ft.border.all(1, ft.Colors.BLUE_200), border_radius=8)], alignment="center", spacing=10),
            ft.Container(content=ft.Row([tabela_admin_logs_seguranca], scroll=ft.ScrollMode.ADAPTIVE), height=250, border=ft.border.all(1, ft.Colors.GREY_300), border_radius=8)
        ]))),
        ft.Divider(),
        ft.Card(elevation=2, content=ft.Container(padding=20, content=ft.Column([ft.Row([ft.Icon(ft.Icons.HISTORY, color="blue"), ft.Text("Auditoria de Ajustes Manuais", weight="bold", size=18)]), ft.Container(content=ft.Row([tabela_admin_ajustes], scroll=ft.ScrollMode.ADAPTIVE), height=200, border=ft.border.all(1, ft.Colors.GREY_300), border_radius=8)]))),
        ft.Divider(),
        ft.Text("Manutenção", weight="bold", size=18),
        ft.Row([
            ft.ElevatedButton("Backup", icon=ft.Icons.CLOUD_UPLOAD, on_click=lambda e: file_picker_backup.save_file(file_name=f"backup.db"), style=ft.ButtonStyle(bgcolor="blue", color="white"), disabled=eh_visualizador),
            ft.ElevatedButton("Restaurar", icon=ft.Icons.CLOUD_DOWNLOAD, on_click=lambda e: file_picker_restore.pick_files(allow_multiple=False), style=ft.ButtonStyle(bgcolor="orange", color="white"), disabled=eh_visualizador)
        ]),
        ft.Divider(),
        ft.Container(bgcolor=ft.Colors.RED_50, padding=20, border_radius=10, border=ft.border.all(1, ft.Colors.RED_200), content=ft.Column([
            ft.Row([ft.Icon(ft.Icons.WARNING, color="red"), ft.Text("ZONA DE PERIGO", color="red", weight="bold")]),
            ft.Row([ft.OutlinedButton("Zerar Estoque Cabos", icon=ft.Icons.DELETE_SWEEP, on_click=lambda e: open_reset_confirm_dialog("cabos"), style=ft.ButtonStyle(color="red"), disabled=eh_visualizador), ft.OutlinedButton("Zerar Técnicos", icon=ft.Icons.GROUP_REMOVE, on_click=lambda e: open_reset_confirm_dialog("tecnicos"), style=ft.ButtonStyle(color="red"), disabled=eh_visualizador)])
        ]))
    ]))

    painel_admin_tabs.tabs = [
        ft.Tab("Visão Geral", icon=ft.Icons.PIE_CHART, content=tab_dashboard),
        ft.Tab("Usuários", icon=ft.Icons.SUPERVISED_USER_CIRCLE, content=tab_usuarios),
        ft.Tab("Técnicos", icon=ft.Icons.PERSON_SEARCH, content=tab_tecnicos),
        ft.Tab("Lotes", icon=ft.Icons.QR_CODE, content=tab_lotes),
        ft.Tab("Sistema", icon=ft.Icons.SETTINGS_APPLICATIONS, content=tab_sistema),
    ]

    btn_sair = ft.Container(content=ft.IconButton(icon=ft.Icons.EXIT_TO_APP, tooltip="Sair Admin", icon_color="red", on_click=bloquear_painel_admin), alignment=ft.alignment.top_right, padding=10)
    painel_admin_wrapper.controls = [btn_sair, painel_admin_tabs]

    return ft.Stack(controls=[painel_admin_login, painel_admin_wrapper], expand=True)

# Suporte e Exports
def carregar_tabela_ajustes_admin_ui():
    try:
        tabela_admin_ajustes.rows.clear()
        for r in database.get_ajustes_admin(): tabela_admin_ajustes.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text(str(r[4]))), ft.DataCell(ft.Text(str(r[0] or "-"))), ft.DataCell(ft.Text(str(r[1]))), ft.DataCell(ft.Text(f"{r[2]:.1f}", weight="bold")), ft.DataCell(ft.Text(str(r[3])))]))
    except: pass

def carregar_admin_tecnicos_dropdown_ui(app_state):
    global master_tecnicos_list
    try: 
        items = database.get_tecnicos_dropdown()
        master_tecnicos_list = [ft.dropdown.Option(str(t[0]), f"{t[1]} ({t[2]})") for t in items]
        dd_admin_tecnicos.options = master_tecnicos_list[:] 
        dd_admin_tecnicos.update()
    except: pass

def carregar_admin_lotes_dropdown_ui():
    global master_lotes_list
    try: 
        items = database.get_lotes_dropdown()
        master_lotes_list = [ft.dropdown.Option(l[0], l[0]) for l in items]
        dd_admin_lotes.options = master_lotes_list[:] 
        dd_admin_lotes.update()
    except: pass

def on_exportar_dados_tecnico_result(e: FilePickerResultEvent, page: ft.Page, app_state):
    tid = app_state.admin_tecnico_id_selecionado; 
    if not e.path or not tid: return
    try:
        d1, d2, d3 = database.get_dataframes_for_tecnico_export(tid)
        with pd.ExcelWriter(e.path) as w: d1.to_excel(w, "Info", index=False); d2.to_excel(w, "Estoque", index=False); d3.to_excel(w, "Descartes", index=False)
        page.snack_bar = ft.SnackBar(ft.Text("Salvo!"), bgcolor="green"); page.snack_bar.open=True; page.update()
    except: pass

def realizar_backup_db(e: FilePickerResultEvent, page: ft.Page):
    if not e.path: return
    try: database.backup_db(e.path); page.snack_bar = ft.SnackBar(ft.Text("Backup OK!"), bgcolor="green"); page.snack_bar.open=True; page.update()
    except: pass

def realizar_restauracao_db(e: FilePickerResultEvent, page: ft.Page, app_state):
    if not e.files: return
    p = e.files[0].path
    def c(ev):
        try: database.restore_db(p); ev.control.page.close_dialog(); ev.control.page.snack_bar = ft.SnackBar(ft.Text("Restaurado!"), bgcolor="green"); ev.control.page.snack_bar.open=True; ev.control.page.update()
        except: pass
    dlg = ft.AlertDialog(title=ft.Text("Restaurar?"), content=ft.Text("Substituirá dados atuais."), actions=[ft.TextButton("Cancelar", on_click=lambda e: setattr(dlg, 'open', False) or page.update()), ft.FilledButton("Sim", on_click=c)])
    page.overlay.append(dlg); dlg.open=True; page.update()