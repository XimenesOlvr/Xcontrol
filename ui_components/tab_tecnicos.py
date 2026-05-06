# /SysCabo/ui_components/tab_tecnicos.py
# VERSÃO V22.0 - FULL ROBUSTA E CORREÇÃO COL_SPAN
# - Gestão de Técnicos com segurança RBAC.
# - Suporte a Tema Escuro/Claro nas tabelas.
# - Importação Excel com validação.
# - Removido col_span inexistente do Flet.

import flet as ft
import pandas as pd
from flet import FilePickerResultEvent
from datetime import datetime
import logging

import database # Nosso "motor"
from ui_components import tab_movimentacao, tab_auditoria, tab_admin

# --- Controles da Aba (Globais) ---
txt_filtro_tecnico = ft.TextField(
    label="Filtrar por Nome ou Matrícula...",
    expand=True,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8
)

tabela_tecnicos = ft.DataTable(
    columns=[ 
        ft.DataColumn(ft.Text("ID", size=14, weight=ft.FontWeight.BOLD)), 
        ft.DataColumn(ft.Text("Nome", size=14, weight=ft.FontWeight.BOLD)), 
        ft.DataColumn(ft.Text("Matrícula", size=14, weight=ft.FontWeight.BOLD)),
        ft.DataColumn(ft.Text("Caixas em Posse", size=14, weight=ft.FontWeight.BOLD), numeric=True),
        ft.DataColumn(ft.Text("Cadastrado Por", size=14, weight=ft.FontWeight.BOLD)), 
    ], 
    rows=[],
    expand=True, 
    column_spacing=25
)

txt_nome_tecnico = ft.TextField(
    label="Nome do Técnico", 
    expand=True,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8
) 
txt_matricula_tecnico = ft.TextField(
    label="Matrícula", 
    width=200,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8
)

# --- [INÍCIO DAS FUNÇÕES GLOBAIS] ---

def atualizar_tabela_tecnicos_ui(filtro=None):
    logging.info("Atualizando tabela de técnicos UI...")
    
    page = tabela_tecnicos.page
    if not page: return

    filtro_valor = filtro if filtro is not None else txt_filtro_tecnico.value
    
    try:
        dados_tecnicos = database.get_tecnicos(filtro_valor)
        tabela_tecnicos.rows.clear()
        
        if not dados_tecnicos:
            # CORREÇÃO: Remoção do col_span e adição de células vazias
            tabela_tecnicos.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text("Nenhum técnico cadastrado.", text_align=ft.TextAlign.CENTER, color=ft.Colors.GREY_500))] + [ft.DataCell(ft.Text("")) for _ in range(4)]))
        else:
            for row in dados_tecnicos:
                tecnico_id, nome, matricula, caixas_em_posse, usuario_criador = row
                usuario_display = usuario_criador if usuario_criador else "Sistema"
                
                tabela_tecnicos.rows.append(ft.DataRow(cells=[
                    ft.DataCell(ft.Text(str(tecnico_id), size=14)), 
                    ft.DataCell(ft.Text(nome, size=14)), 
                    ft.DataCell(ft.Text(matricula, size=14)),
                    ft.DataCell(ft.Text(str(caixas_em_posse), size=14, text_align=ft.TextAlign.RIGHT)),
                    ft.DataCell(ft.Text(usuario_display, size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_700))
                ]))
        
        page.update(tabela_tecnicos)
    
    except Exception as e:
        logging.error(f"Erro ao atualizar tabela de técnicos: {e}", exc_info=True)
        if page:
            page.snack_bar = ft.SnackBar(ft.Text(f"Erro ao buscar técnicos: {e}"), bgcolor=ft.Colors.RED); page.snack_bar.open=True; page.update()

# --- [FIM DAS FUNÇÕES GLOBAIS] ---


def build(page: ft.Page, app_state, file_picker_tecnicos: ft.FilePicker):
    
    # --- [SEGURANÇA] LÓGICA DE PERMISSÃO ---
    eh_visualizador = False
    if app_state.usuario_atual and app_state.usuario_atual.get('funcao') == 'Visualizador':
        eh_visualizador = True
    
    # Define cores e estados baseados na permissão
    cor_botao_cadastro = ft.Colors.GREY_400 if eh_visualizador else ft.Colors.BLUE_700
    cor_botao_importar = ft.Colors.GREY_400 if eh_visualizador else ft.Colors.GREEN_700
    msg_tooltip = "Você não tem permissão para cadastrar" if eh_visualizador else "Cadastrar novo técnico"

    def cadastrar_tecnico_click(e):
        # Bloqueio de segurança no click
        if eh_visualizador:
            page.snack_bar = ft.SnackBar(ft.Text("Acesso Negado: Visualizadores não podem cadastrar."), bgcolor=ft.Colors.RED)
            page.snack_bar.open = True
            page.update()
            return

        nome = txt_nome_tecnico.value
        matricula = txt_matricula_tecnico.value
        
        if not nome or not matricula:
            page.snack_bar = ft.SnackBar(ft.Text("Nome e Matrícula são obrigatórios!"), bgcolor=ft.Colors.RED_500); page.snack_bar.open=True; page.update(); return
        
        try:
            usuario_logado = app_state.usuario_atual['nome'] if hasattr(app_state, 'usuario_atual') and app_state.usuario_atual else "Sistema"
            
            database.create_tecnico(
                nome,
                matricula,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                usuario_log=usuario_logado 
            )
            
            logging.info(f"Técnico '{nome}' cadastrado por {usuario_logado}.")
            page.snack_bar = ft.SnackBar(ft.Text(f"Técnico {nome} cadastrado!"), bgcolor=ft.Colors.GREEN_500)
            
            txt_nome_tecnico.value = ""
            txt_matricula_tecnico.value = ""
            
            atualizar_tabela_tecnicos_ui()
            
        except (ValueError, Exception) as ex:
            logging.warning(f"Erro ao cadastrar técnico: {ex}")
            page.snack_bar = ft.SnackBar(ft.Text(f"Erro: {ex}"), bgcolor=ft.Colors.RED_500)
        
        page.snack_bar.open = True; page.update()

    txt_filtro_tecnico.on_change = lambda e: atualizar_tabela_tecnicos_ui(e.control.value)
    
    app_state.refresh_funcs['tecnicos'] = atualizar_tabela_tecnicos_ui
    app_state.refresh_funcs['dropdown_tecnicos'] = lambda: (
        tab_movimentacao.carregar_tecnicos_dropdown_ui(app_state),
        tab_auditoria.carregar_tecnicos_dropdown_ui(app_state),
        tab_admin.carregar_admin_tecnicos_dropdown_ui(app_state)
    )

    # Botão com lógica de permissão aplicada
    btn_cadastrar_tecnico = ft.ElevatedButton(
        "Cadastrar Técnico", 
        icon=ft.Icons.ADD, 
        on_click=cadastrar_tecnico_click, 
        disabled=eh_visualizador, # Desativa se for visualizador
        tooltip=msg_tooltip,
        style=ft.ButtonStyle(bgcolor=cor_botao_cadastro, color=ft.Colors.WHITE)
    )
    
    # Botão de importação com lógica de permissão aplicada
    btn_importar_excel = ft.ElevatedButton(
        "Importar do Excel", 
        icon=ft.Icons.UPLOAD_FILE, 
        on_click=lambda _: file_picker_tecnicos.pick_files(allow_multiple=False, allowed_extensions=["xlsx"]), 
        disabled=eh_visualizador, # Desativa se for visualizador
        style=ft.ButtonStyle(bgcolor=cor_botao_importar, color=ft.Colors.WHITE)
    )
    
    # --- [CORREÇÃO VISUAL PARA MODO ESCURO] ---
    instrucoes_excel = ft.Container(
        bgcolor=ft.Colors.BLUE_50,
        padding=10,
        border_radius=5,
        border=ft.border.all(1, ft.Colors.BLUE_200),
        content=ft.Column([
            ft.Row([
                ft.Icon(ft.Icons.INFO, size=16, color=ft.Colors.BLUE_900), 
                ft.Text("Requisitos do Excel:", weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900)
            ]),
            ft.Text("O arquivo deve conter as colunas:", size=12, color=ft.Colors.BLUE_900),
            ft.Text("• nome", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
            ft.Text("• matricula", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
        ], spacing=2)
    )

    card_acoes_tecnico = ft.Card(elevation=4, content=ft.Container(padding=20, content=ft.Column([
        ft.Text("Gerenciamento de Técnicos", style=ft.TextThemeStyle.TITLE_LARGE),
        ft.Row([txt_nome_tecnico, txt_matricula_tecnico]),
        ft.Row([btn_importar_excel, btn_cadastrar_tecnico], alignment=ft.MainAxisAlignment.END),
        ft.Divider(height=10, color="transparent"),
        instrucoes_excel
    ])))
    
    container_tabela = ft.Container(content=tabela_tecnicos, border=ft.border.all(1, ft.Colors.GREY_300), border_radius=5, expand=True, padding=10)
    
    return ft.Column(scroll=ft.ScrollMode.ADAPTIVE, spacing=20, controls=[
        card_acoes_tecnico,
        ft.Text("Visão Geral de Técnicos", style=ft.TextThemeStyle.HEADLINE_MEDIUM), 
        txt_filtro_tecnico, container_tabela
    ], expand=True)

# =========================================================================
# FUNÇÕES DE IMPORTAÇÃO
# =========================================================================

def importar_tecnicos_excel(e: FilePickerResultEvent, page: ft.Page, app_state):
    # --- [SEGURANÇA] Bloqueio backend ---
    if app_state.usuario_atual and app_state.usuario_atual.get('funcao') == 'Visualizador':
        page.snack_bar = ft.SnackBar(ft.Text("Acesso Negado: Você não tem permissão para importar dados."), bgcolor=ft.Colors.RED)
        page.snack_bar.open = True
        page.update()
        return

    if not e.files:
        page.snack_bar = ft.SnackBar(ft.Text("Nenhum arquivo selecionado!"), bgcolor=ft.Colors.ORANGE); page.snack_bar.open=True; page.update(); return
        
    caminho_arquivo = e.files[0].path
    
    try:
        df = pd.read_excel(caminho_arquivo)
        colunas_necessarias = {'nome', 'matricula'}
        
        if not colunas_necessarias.issubset(df.columns):
            page.snack_bar = ft.SnackBar(ft.Text("O Excel deve conter as colunas: nome, matricula"), bgcolor=ft.Colors.RED); page.snack_bar.open=True; page.update(); return
            
        tecnicos_para_importar = []
        for index, row in df.iterrows():
            tecnicos_para_importar.append((
                str(row['nome']), 
                str(row['matricula']).upper(), 
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))
        
        usuario_logado = app_state.usuario_atual['nome'] if hasattr(app_state, 'usuario_atual') and app_state.usuario_atual else "Sistema"

        sucesso, falha = database.importar_tecnicos_excel_db(tecnicos_para_importar, usuario_log=usuario_logado)
        
        # Dialog corrigido (sem travar)
        dlg = ft.AlertDialog(title=ft.Text("Importação Concluída"), content=ft.Text(f"{sucesso} técnicos importados.\n{falha} falharam (prováveis duplicados)."), actions=[ft.TextButton("OK", on_click=lambda e: page.close_dialog())])
        page.overlay.append(dlg); dlg.open = True; page.update()
        
        atualizar_tabela_tecnicos_ui()
        
    except Exception as ex:
        logging.error(f"Erro ao ler arquivo excel de técnicos: {ex}")
        page.snack_bar = ft.SnackBar(ft.Text(f"Erro ao ler o arquivo: {ex}"), bgcolor=ft.Colors.RED); page.snack_bar.open=True; page.update()