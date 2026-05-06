import ssl
import os

# --- CORREÇÃO PARA ERRO DE SSL EM REDE CORPORATIVA ---
# Isso força o Python a aceitar certificados mesmo que o Firewall da empresa bloqueie.
os.environ["FLET_WS_MAX_MESSAGE_SIZE"] = "8000000"
try:
    _create_unverified_https_context = ssl._create_unverified_context
except AttributeError:
    pass
else:
    ssl._create_default_https_context = _create_unverified_https_context
# -----------------------------------------------------

import flet as ft
# ... o resto do seu código continua aqui ...


import flet as ft
import logging
import database
from datetime import datetime, timedelta
import os

# Importa as abas
from ui_components import (
    tab_cadastro_cabos, tab_tecnicos, tab_movimentacao,
    tab_kpi, tab_auditoria, tab_compras, tab_estoque_geral, tab_admin,
    login_screen
)

import themes 

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s', handlers=[logging.StreamHandler()])

# --- VERIFICAÇÃO DE LICENÇA ---
LICENSE_KEY = "4718"
LICENSE_FILE = "lic.dat"

# --- CONFIGURAÇÃO GLOBAL DE ESTADO ---
class AppState:
    def __init__(self):
        self.refresh_funcs = {}
        self.admin_tecnico_id_selecionado = None
        self.itens_da_nota_atual = []
        self.id_nota_em_edicao = None
        self.id_item_catalogo_em_edicao = None
        self.current_view_index = 0
        self.itens_abaixo_minimo = 0
        self.usuario_atual = None 
        self.current_theme = themes.ModernLightTheme
        
        # Armazena temporariamente os erros da última importação para exportar
        self.ultimos_erros_importacao = [] 

def check_license(page: ft.Page):
    # Configuração Inicial da Página
    page.title = "xControl - Verificação"
    page.padding = 0
    page.theme_mode = ft.ThemeMode.LIGHT 
    page.bgcolor = ft.Colors.TRANSPARENT 
    
    main_background = ft.Container(
        expand=True,
        gradient=themes.ModernLightTheme.PAGE_GRADIENT, 
        content=ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[] 
        )
    )
    
    page.add(main_background)

    def get_expiry():
        try:
            if os.path.exists(LICENSE_FILE):
                with open(LICENSE_FILE, "r") as f: return datetime.strptime(f.read().strip(), "%Y-%m-%d").date()
        except: pass
        return None

    def create_lic():
        try:
            with open(LICENSE_FILE, "w") as f: f.write((datetime.now().date() + timedelta(days=30)).strftime("%Y-%m-%d"))
            return True
        except: return False

    def on_activate(e):
        if txt_key.value == LICENSE_KEY:
            if create_lic():
                iniciar_sistema_login(page, main_background)
            else: txt_err.value = "Erro ao criar licença."; txt_err.visible = True
        else: txt_err.value = "Chave incorreta."; txt_err.visible = True; txt_key.value = ""
        page.update()

    expiry = get_expiry()
    txt_key = ft.TextField(label="Chave de Acesso", width=300, password=True, on_submit=on_activate, border_radius=10, border_color=themes.ModernLightTheme.PRIMARY_COLOR, bgcolor=ft.Colors.WHITE)
    txt_err = ft.Text(visible=False, color="red", weight="bold")
    
    content_licenca = ft.Column([
        ft.Icon(ft.Icons.LOCK_CLOCK, size=80, color=themes.ModernLightTheme.PRIMARY_COLOR),
        ft.Text("Licença Expirada ou Inválida", size=24, weight="bold", color=themes.ModernLightTheme.TEXT_COLOR),
        ft.Text("Entre em contato com o suporte.", color=themes.ModernLightTheme.TEXT_MUTED),
        ft.Divider(height=20, color="transparent"),
        txt_key, 
        ft.ElevatedButton("Ativar Sistema", on_click=on_activate, style=ft.ButtonStyle(bgcolor=themes.ModernLightTheme.PRIMARY_COLOR, color=ft.Colors.WHITE, shape=ft.RoundedRectangleBorder(radius=8), padding=20)),
        txt_err
    ], horizontal_alignment="center", spacing=15)

    if expiry and datetime.now().date() <= expiry:
        iniciar_sistema_login(page, main_background)
    else:
        main_background.content = content_licenca
        page.update()

def iniciar_sistema_login(page: ft.Page, main_bg_container: ft.Container):
    """Carrega a tela de login."""
    page.appbar = None 
    
    if page.theme_mode == ft.ThemeMode.LIGHT:
        main_bg_container.gradient = themes.ModernLightTheme.PAGE_GRADIENT
    else:
        main_bg_container.gradient = themes.ModernDarkTheme.PAGE_GRADIENT

    try:
        database.inicializar_db()
        database.sincronizar_catalogo_com_cabos_config()
    except Exception as e:
        main_bg_container.content = ft.Text(f"Erro Crítico DB: {e}", color="red", size=20)
        page.update()
        return

    def on_login_success(dados_usuario):
        build_app_principal(page, dados_usuario, main_bg_container)

    tela_login = login_screen.LoginScreen(page, on_login_success)
    
    main_bg_container.content = ft.Row(
        [tela_login], 
        alignment=ft.MainAxisAlignment.CENTER, 
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        expand=True
    )
    page.update()

def build_app_principal(page: ft.Page, dados_usuario, main_bg_container: ft.Container):
    """Constrói o sistema completo após login."""
    
    page.title = f"xControl - {dados_usuario['nome'].split()[0]}"
    
    app_state = AppState()
    app_state.usuario_atual = dados_usuario
    page.app_state = app_state 

    # --- FUNÇÃO DE TROCA DE TEMA ---
    def toggle_theme_click(e):
        if app_state.current_theme == themes.ModernLightTheme:
            app_state.current_theme = themes.ModernDarkTheme
            page.theme_mode = ft.ThemeMode.DARK
            main_bg_container.gradient = themes.ModernDarkTheme.PAGE_GRADIENT
            page.appbar.bgcolor = themes.ModernDarkTheme.APPBAR_BG
            btn_theme.icon = ft.Icons.WB_SUNNY_OUTLINED
            header_color = ft.Colors.BLUE_900 
        else:
            app_state.current_theme = themes.ModernLightTheme
            page.theme_mode = ft.ThemeMode.LIGHT
            main_bg_container.gradient = themes.ModernLightTheme.PAGE_GRADIENT
            page.appbar.bgcolor = themes.ModernLightTheme.APPBAR_BG
            btn_theme.icon = ft.Icons.DARK_MODE_OUTLINED
            header_color = ft.Colors.BLUE_50 

        # Atualiza visual das tabelas
        tab_admin.tabela_usuarios_sistema.heading_row_color = header_color
        # [CORREÇÃO] A linha abaixo foi removida pois a tabela foi substituída por Cards
        # tab_admin.tabela_admin_tec_estoque.heading_row_color = header_color 
        
        tab_admin.tabela_admin_lote_status.heading_row_color = header_color
        tab_admin.tabela_admin_tec_descartes.heading_row_color = ft.Colors.RED_900 if page.theme_mode == ft.ThemeMode.DARK else ft.Colors.RED_50
        
        tab_cadastro_cabos.tabela_cabos.heading_row_color = header_color
        tab_tecnicos.tabela_tecnicos.heading_row_color = header_color
        tab_movimentacao.tabela_movimentacoes_recentes.heading_row_color = header_color
        tab_auditoria.tabela_auditoria.heading_row_color = header_color
        tab_compras.tabela_consulta_nf_header.heading_row_color = header_color
        tab_compras.tabela_fornecedores.heading_row_color = header_color
        tab_estoque_geral.tabela_estoque_geral.heading_row_color = header_color
        tab_estoque_geral.tabela_historico_geral.heading_row_color = header_color
        tab_estoque_geral.tabela_catalogo_produtos.heading_row_color = header_color

        page.update()

    # --- HELPERS GLOBAIS ---
    page.close_dialog = lambda e=None: [setattr(d, 'open', False) for d in page.overlay if isinstance(d, ft.AlertDialog)] or page.update()

    # --- FILE PICKERS ---
    fp_cabos = ft.FilePicker(on_result=lambda e: tab_cadastro_cabos.importar_cabos_excel(e, page, app_state))
    fp_tecnicos = ft.FilePicker(on_result=lambda e: tab_tecnicos.importar_tecnicos_excel(e, page, app_state))
    fp_kpi = ft.FilePicker(on_result=lambda e: tab_kpi.salvar_relatorio_excel(e, page))
    fp_auditoria = ft.FilePicker(on_result=lambda e: tab_auditoria.exportar_auditoria_excel(e, page))
    fp_catalogo = ft.FilePicker(on_result=lambda e: tab_estoque_geral.importar_catalogo_excel(e, page, app_state))
    fp_tecnico_export = ft.FilePicker(on_result=lambda e: tab_admin.on_exportar_dados_tecnico_result(e, page, app_state))
    fp_backup = ft.FilePicker(on_result=lambda e: tab_admin.realizar_backup_db(e, page))
    fp_restore = ft.FilePicker(on_result=lambda e: tab_admin.realizar_restauracao_db(e, page, app_state))
    
    # FILE PICKERS DA ABA ESTOQUE GERAL
    fp_ajuste = ft.FilePicker(on_result=lambda e: tab_estoque_geral.importar_ajuste_inventario(e, page, app_state, fp_erro_imp))
    fp_est_geral = ft.FilePicker(on_result=lambda e: tab_estoque_geral.exportar_estoque_geral_excel(e, page))
    fp_erro_imp = ft.FilePicker(on_result=lambda e: tab_estoque_geral.salvar_lista_erros_excel(e, page, app_state))

    fp_saidas = ft.FilePicker(on_result=lambda e: tab_movimentacao.exportar_saidas_dia_excel(e, page))
    fp_nfs = ft.FilePicker(on_result=lambda e: tab_compras.exportar_nfs_excel(e, page))

    # Adiciona todos ao overlay
    page.overlay.extend([
        fp_cabos, fp_tecnicos, fp_kpi, fp_auditoria, fp_catalogo, 
        fp_tecnico_export, fp_backup, fp_restore, fp_ajuste, 
        fp_est_geral, fp_saidas, fp_nfs, fp_erro_imp
    ])

    # --- VIEWS ---
    views = {
        0: tab_kpi.build(page, app_state, fp_kpi),
        1: tab_cadastro_cabos.build(page, app_state, fp_cabos),
        2: tab_tecnicos.build(page, app_state, fp_tecnicos),
        3: tab_movimentacao.build(page, app_state, fp_saidas),
        4: tab_auditoria.build(page, app_state, fp_auditoria),
        5: tab_compras.build(page, app_state, fp_nfs),
        6: tab_estoque_geral.build(page, app_state, fp_catalogo, fp_ajuste, fp_est_geral, fp_erro_imp), 
        7: tab_admin.build(page, app_state, fp_tecnico_export, fp_backup, fp_restore)
    }

    content_area = ft.Container(content=views[0], expand=True, padding=20)

    def on_nav_change(e):
        idx = e.control.selected_index
        app_state.current_view_index = idx
        content_area.content = views[idx]
        page.update()
        
        # Hooks de atualização
        if idx==0 and 'kpi' in app_state.refresh_funcs: app_state.refresh_funcs['kpi']()
        elif idx==1 and 'cabos' in app_state.refresh_funcs: app_state.refresh_funcs['cabos']()
        elif idx==2 and 'tecnicos' in app_state.refresh_funcs: app_state.refresh_funcs['tecnicos']()
        elif idx==3 and 'movimentacao_on_sub_tab_change' in app_state.refresh_funcs: app_state.refresh_funcs['movimentacao_on_sub_tab_change']()
        elif idx==4:    
            if 'auditoria_carregar_dropdowns' in app_state.refresh_funcs: app_state.refresh_funcs['auditoria_carregar_dropdowns']()
            if 'auditoria_buscar' in app_state.refresh_funcs: app_state.refresh_funcs['auditoria_buscar'](None)
        elif idx==5 and 'compras_on_sub_tab_change' in app_state.refresh_funcs: app_state.refresh_funcs['compras_on_sub_tab_change']()
        elif idx==6 and 'estoque_geral_on_sub_tab_change' in app_state.refresh_funcs: app_state.refresh_funcs['estoque_geral_on_sub_tab_change']()
        elif idx==7 and 'admin_check_login' in app_state.refresh_funcs: app_state.refresh_funcs['admin_check_login']()

    nav_rail = ft.NavigationRail(
        selected_index=0, on_change=on_nav_change, label_type=ft.NavigationRailLabelType.ALL,
        min_width=100, min_extended_width=200, group_alignment=-0.9,
        destinations=[
            ft.NavigationRailDestination(icon=ft.Icons.INSIGHTS, label="KPI"),
            ft.NavigationRailDestination(icon=ft.Icons.CABLE, label="Cabos"),
            ft.NavigationRailDestination(icon=ft.Icons.PEOPLE, label="Técnicos"),
            ft.NavigationRailDestination(icon=ft.Icons.SWAP_HORIZ, label="Mover"),
            ft.NavigationRailDestination(icon=ft.Icons.SEARCH, label="Auditoria"),
            ft.NavigationRailDestination(icon=ft.Icons.SHOPPING_CART, label="Compras"),
            ft.NavigationRailDestination(icon=ft.Icons.INVENTORY_2, label="Geral"),
            ft.NavigationRailDestination(icon=ft.Icons.ADMIN_PANEL_SETTINGS, label="Admin"),
        ]
    )

    btn_theme = ft.IconButton(
        ft.Icons.DARK_MODE_OUTLINED, 
        tooltip="Alternar Tema", 
        icon_color=ft.Colors.WHITE,
        on_click=toggle_theme_click
    )
    
    btn_logout = ft.IconButton(
        ft.Icons.LOGOUT, 
        tooltip="Sair", 
        icon_color=ft.Colors.WHITE,
        on_click=lambda e: iniciar_sistema_login(page, main_bg_container)
    )

    page.appbar = ft.AppBar(
        bgcolor=themes.ModernLightTheme.APPBAR_BG,
        color=ft.Colors.WHITE, 
        center_title=True,
        title=ft.Row([
            ft.Icon(ft.Icons.ASSESSMENT, color=ft.Colors.WHITE), 
            ft.Text(f"xControl - {dados_usuario['nome'].split()[0]}", weight="bold", color=ft.Colors.WHITE)
        ], alignment="center"),
        actions=[btn_theme, btn_logout]
    )

    main_bg_container.content = ft.Row([nav_rail, ft.VerticalDivider(width=1), content_area], expand=True)
    
    if 'kpi' in app_state.refresh_funcs: app_state.refresh_funcs['kpi']()
    page.update()

if __name__ == "__main__":
    ft.app(target=check_license, assets_dir="assets")