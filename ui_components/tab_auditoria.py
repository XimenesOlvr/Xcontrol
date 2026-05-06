# /SysCabo/ui_components/tab_auditoria.py
# VERSÃO V22.0 - FULL ROBUSTA (SEM OTIMIZAÇÃO)
# - Auditoria de movimentações.
# - Monitoramento de exportação (Log de Segurança).

import flet as ft
import pandas as pd
from flet import FilePickerResultEvent
from datetime import datetime
import logging
import os

import database # Nosso "motor"

# --- Controles da Aba ---

dd_auditoria_tecnico = ft.Dropdown(
    label="Filtrar por Técnico", 
    expand=1,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8
)
dd_auditoria_tipo = ft.Dropdown(
    label="Filtrar por Tipo", 
    expand=1, 
    options=[
        ft.dropdown.Option("TODOS", "Todos os Tipos"), 
        ft.dropdown.Option("Saída", "Saída"),
        ft.dropdown.Option("Devolução", "Devolução"), 
        ft.dropdown.Option("Descarte", "Descarte"),
    ], 
    value="TODOS",
    border=ft.InputBorder.OUTLINE, 
    border_radius=8
)
txt_auditoria_data_inicio = ft.TextField(
    label="Data Início (YYYY-MM-DD)", 
    expand=1, 
    hint_text="Ex: 2025-01-01",
    border=ft.InputBorder.OUTLINE, 
    border_radius=8
)
txt_auditoria_data_fim = ft.TextField(
    label="Data Fim (YYYY-MM-DD)", 
    expand=1, 
    hint_text="Ex: 2025-10-31",
    border=ft.InputBorder.OUTLINE, 
    border_radius=8
)

# Tabela com coluna 'Feito Por'
tabela_auditoria = ft.DataTable(
    columns=[
        ft.DataColumn(ft.Text("Data")), 
        ft.DataColumn(ft.Text("Nº Caixa")), 
        ft.DataColumn(ft.Text("Tipo Cabo")),
        ft.DataColumn(ft.Text("Tipo Mov.")), 
        ft.DataColumn(ft.Text("Técnico")),
        ft.DataColumn(ft.Text("Feito Por", weight=ft.FontWeight.BOLD)), 
    ], 
    rows=[],
    expand=True 
)

# --- [INÍCIO DAS FUNÇÕES GLOBAIS] ---

def buscar_auditoria_ui(e=None): 
    """Busca o histórico de movimentações no DB e atualiza a tabela."""
    logging.info("Iniciando busca de auditoria...")
    tabela_auditoria.rows.clear()
    
    page = tabela_auditoria.page 
    if not page: return
    
    tecnico_id = dd_auditoria_tecnico.value
    tipo = dd_auditoria_tipo.value
    data_inicio = txt_auditoria_data_inicio.value or None
    data_fim = txt_auditoria_data_fim.value or None
    
    try:
        # A função search_auditoria retorna 6 colunas
        resultados = database.search_auditoria(tecnico_id, tipo, data_inicio, data_fim)
        
        if not resultados:
            tabela_auditoria.rows.append(ft.DataRow(cells=[
                ft.DataCell(ft.Text("Nenhum resultado encontrado.", text_align=ft.TextAlign.CENTER, color=ft.Colors.GREY_500)),
                ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")), 
                ft.DataCell(ft.Text("")), ft.DataCell(ft.Text(""))
            ]))
        else:
            is_light_mode = (page.theme_mode == ft.ThemeMode.LIGHT)
            
            for row in resultados:
                # Desempacota: data, caixa, tipo_cabo, tipo_mov, tecnico_nome, usuario_resp
                dt, cx, cabo_tipo, mov_tipo, tec_nome, user_resp = row
                
                tec_nome = tec_nome if tec_nome else "(N/A)"
                user_display = user_resp if user_resp else "Sistema"
                
                # Cores dinâmicas
                cor_mov = None
                if mov_tipo == "Saída":
                    cor_mov = ft.Colors.RED_700 if is_light_mode else ft.Colors.RED_400
                elif mov_tipo == "Devolução":
                    cor_mov = ft.Colors.GREEN_700 if is_light_mode else ft.Colors.GREEN_400
                elif mov_tipo == "Descarte":
                    cor_mov = ft.Colors.GREY_500

                tabela_auditoria.rows.append(ft.DataRow(cells=[
                    ft.DataCell(ft.Text(dt)),
                    ft.DataCell(ft.Text(cx)),
                    ft.DataCell(ft.Text(cabo_tipo)),
                    ft.DataCell(ft.Text(mov_tipo, color=cor_mov, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(tec_nome)),
                    ft.DataCell(ft.Text(user_display, color=ft.Colors.BLUE_GREY, size=12, weight=ft.FontWeight.BOLD)),
                ]))
        
        page.update(tabela_auditoria)
        
    except Exception as ex:
        logging.error(f"Erro ao buscar auditoria: {ex}", exc_info=True)
        page.snack_bar = ft.SnackBar(ft.Text(f"Erro na busca: {ex}"), bgcolor=ft.Colors.RED)
        page.snack_bar.open = True
        page.update()

def carregar_tecnicos_dropdown_ui(app_state=None):
    """Busca técnicos no DB e atualiza o dropdown de auditoria."""
    page = dd_auditoria_tecnico.page
    if not page: return
    # Evita recarregar se já tiver opções (exceto o padrão) e não for forçado
    if len(dd_auditoria_tecnico.options) > 1: return

    try:
        tecnicos = database.get_tecnicos_dropdown()
        options = [ft.dropdown.Option("TODOS", "Todos os Técnicos")]
        options.extend([ft.dropdown.Option(str(t[0]), f"{t[1]} ({t[2]})") for t in tecnicos])
        
        dd_auditoria_tecnico.options = options
        dd_auditoria_tecnico.value = "TODOS"
        page.update(dd_auditoria_tecnico)
    except Exception as ex:
        logging.error(f"Erro ao carregar dropdown: {ex}")

# --- [FIM DAS FUNÇÕES GLOBAIS] ---


def build(page: ft.Page, app_state, file_picker_export_auditoria: ft.FilePicker):
    """
    Constrói a VIEW (Tela) de Auditoria de Movimentações.
    """
    # Vincula app_state à página para acesso nas funções de exportação
    page.app_state = app_state

    # --- Configuração de Eventos ---
    
    btn_buscar_auditoria = ft.ElevatedButton(
        "Buscar", 
        icon=ft.Icons.SEARCH, 
        on_click=buscar_auditoria_ui, 
        style=ft.ButtonStyle(bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE)
    )
    
    btn_exportar_auditoria = ft.ElevatedButton(
        "Exportar Resultado para Excel", 
        icon=ft.Icons.TABLE_VIEW,
        on_click=lambda _: file_picker_export_auditoria.save_file(
            dialog_title="Salvar Relatório de Auditoria",
            file_name=f"relatorio_auditoria_{datetime.now().strftime('%Y%m%d')}.xlsx", 
            allowed_extensions=["xlsx"]
        ),
        style=ft.ButtonStyle(bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE)
    )

    # --- Registro de Funções Globais ---
    app_state.refresh_funcs['auditoria_carregar_dropdowns'] = lambda: carregar_tecnicos_dropdown_ui(app_state)
    app_state.refresh_funcs['auditoria_buscar'] = buscar_auditoria_ui

    # --- Layout da View ---
    
    container_tabela = ft.Container(
        content=tabela_auditoria,
        border=ft.border.all(1, ft.Colors.GREY_300),
        border_radius=5,
        expand=True
    )
    
    return ft.Column(
            scroll=ft.ScrollMode.ADAPTIVE, 
            spacing=20, 
            expand=True, 
            controls=[
                ft.Text("Auditoria de Movimentações", style=ft.TextThemeStyle.HEADLINE_MEDIUM),
                ft.Card(
                    elevation=4, 
                    content=ft.Container(
                        padding=15, 
                        content=ft.Column(
                            controls=[
                                ft.Row([dd_auditoria_tecnico, dd_auditoria_tipo]), 
                                ft.Row([txt_auditoria_data_inicio, txt_auditoria_data_fim]),
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.END, 
                                    controls=[btn_exportar_auditoria, btn_buscar_auditoria]
                                )
                            ]
                        )
                    )
                ),
                container_tabela 
            ]
        )

# =========================================================================
# FUNÇÕES DE EXPORTAÇÃO (Chamadas pelo main.py)
# =========================================================================

def exportar_auditoria_excel(e: FilePickerResultEvent, page: ft.Page):
    if not e.path: 
        page.snack_bar = ft.SnackBar(ft.Text("Operação cancelada!"), bgcolor=ft.Colors.ORANGE)
        page.snack_bar.open = True; page.update(); return
    
    tecnico_id = dd_auditoria_tecnico.value
    tipo = dd_auditoria_tipo.value
    data_inicio = txt_auditoria_data_inicio.value or None
    data_fim = txt_auditoria_data_fim.value or None

    try:
        # Busca dataframe
        df_auditoria = database.get_auditoria_for_export(tecnico_id, tipo, data_inicio, data_fim)
        
        with pd.ExcelWriter(e.path) as writer:
            df_auditoria.to_excel(writer, sheet_name="Auditoria_Movimentacoes", index=False)
            
        # --- [SEGURANÇA] REGISTRA LOG ---
        if hasattr(page, 'app_state') and page.app_state.usuario_atual:
            usuario_logado = page.app_state.usuario_atual['nome']
            database.registrar_log_seguranca(
                usuario=usuario_logado,
                acao="EXPORT_AUDITORIA",
                detalhes=f"Exportou histórico. Filtros: Téc={tecnico_id}, Tipo={tipo}"
            )

        logging.info(f"Relatório de auditoria salvo com sucesso em: {e.path}")
        page.snack_bar = ft.SnackBar(ft.Text(f"Relatório salvo em: {e.path}"), bgcolor=ft.Colors.GREEN_500)
        
    except Exception as ex:
        logging.error(f"Erro ao salvar relatório de auditoria: {ex}")
        if isinstance(ex, PermissionError):
             page.snack_bar = ft.SnackBar(ft.Text(f"Erro: Permissão negada. O arquivo '{os.path.basename(e.path)}' pode estar aberto."), bgcolor=ft.Colors.RED_500)
        else:
            page.snack_bar = ft.SnackBar(ft.Text(f"Erro ao salvar relatório: {ex}"), bgcolor=ft.Colors.RED_500)
    
    page.snack_bar.open = True
    page.update()