# /SysCabo/ui_components/tab_compras.py
# VERSÃO V41.0 - VERIFICAÇÃO INSTANTÂNEA E FIX DE CONGELAMENTO
# - Verifica duplicidade ao sair do campo (on_blur) ou digitar a chave.
# - Corrigido bug que travava o alerta de duplicidade.

import flet as ft
from flet import FilePickerResultEvent 
from datetime import datetime
import logging
import pandas as pd 
import os 

import database # Nosso "motor"

# --- ESTILOS VISUAIS ---
STYLE_COL_SPACING = 30     
STYLE_ROW_HEIGHT = 45      
STYLE_HEADER_HEIGHT = 50   
STYLE_TEXT_SIZE = 13       
STYLE_TEXT_HEADER = 13     

def TextoCabecalho(texto):
    return ft.Container(
        content=ft.Text(texto, size=STYLE_TEXT_HEADER, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
        alignment=ft.alignment.center
    )

def TextoCelula(texto, cor=None, weight=None):
    return ft.Container(
        content=ft.Text(texto, size=STYLE_TEXT_SIZE, color=cor, weight=weight, text_align=ft.TextAlign.CENTER),
        alignment=ft.alignment.center,
        expand=True
    )

# =============================================================================
# DEFINIÇÃO DOS CONTROLES DA INTERFACE
# =============================================================================

# --- Controles Sub-Aba 1: Registrar NF-e ---

dd_nf_fornecedor = ft.Dropdown(
    label="Selecionar Fornecedor", 
    expand=1,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    text_size=13
)

txt_nf_numero = ft.TextField(
    label="Número NF-e", 
    expand=1,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    text_size=13
)

txt_nf_serie = ft.TextField(
    label="Série", 
    width=100,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    text_size=13
)

txt_nf_chave = ft.TextField(
    label="Chave de Acesso (44 dígitos)", 
    expand=3,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    text_size=13,
    max_length=44 # Limita visualmente
)

txt_nf_data_emissao = ft.TextField(
    label="Data Emissão (YYYY-MM-DD)", 
    expand=1, 
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    text_size=13
)

txt_nf_reserva = ft.TextField(
    label="Reserva (Opcional)", 
    expand=1,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    text_size=13
)

txt_nf_cnpj_display = ft.TextField(
    label="CNPJ do Fornecedor", 
    read_only=True, 
    expand=1,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    text_size=13
)

txt_nf_endereco_display = ft.TextField(
    label="Endereço", 
    read_only=True, 
    expand=2,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    text_size=13
)

filtro_decimal = ft.InputFilter(regex_string=r"[0-9.]")

# --- Controles de Itens da Nota ---

txt_item_cod = ft.TextField(
    label="Cod. Produto", 
    width=130,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    text_size=13
)

txt_item_desc = ft.TextField(
    label="Descrição do Produto", 
    expand=3, 
    read_only=False,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    text_size=13
)

txt_item_ncm = ft.TextField(
    label="NCM/SH", 
    width=100, 
    read_only=False,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    text_size=13
)

txt_item_cfop = ft.TextField(
    label="CFOP", 
    width=90, 
    read_only=False,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    text_size=13
)

txt_item_qtd = ft.TextField(
    label="Quantidade", 
    width=100, 
    input_filter=filtro_decimal,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    text_size=13
)

txt_item_vlr_unit = ft.TextField(
    label="Vlr. Unitário", 
    width=120, 
    input_filter=filtro_decimal,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    text_size=13
)

txt_item_icms = ft.TextField(
    label="Vlr. ICMS", 
    width=100, 
    input_filter=filtro_decimal, 
    value="0",
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    text_size=13
)

txt_item_vlr_total_calc = ft.Text(
    value="R$ 0.00", 
    size=16, 
    weight=ft.FontWeight.BOLD
)

# Tabela Temporária de Itens
tabela_itens_nf_temp = ft.DataTable(
    columns=[
        ft.DataColumn(TextoCabecalho("Cod.")), 
        ft.DataColumn(TextoCabecalho("Descrição")), 
        ft.DataColumn(TextoCabecalho("Qtd")),
        ft.DataColumn(TextoCabecalho("Vlr. Unit.")), 
        ft.DataColumn(TextoCabecalho("Vlr. Total")), 
        ft.DataColumn(TextoCabecalho("ICMS")),
        ft.DataColumn(TextoCabecalho("NCM")), 
        ft.DataColumn(TextoCabecalho("CFOP")), 
        ft.DataColumn(TextoCabecalho("Ações")),
    ], 
    rows=[],
    column_spacing=STYLE_COL_SPACING,
    heading_row_height=STYLE_HEADER_HEIGHT,
    data_row_min_height=STYLE_ROW_HEIGHT
)

txt_nf_valor_total_display = ft.Text(
    value="Valor Total dos Itens: R$ 0.00", 
    style=ft.TextThemeStyle.TITLE_MEDIUM, 
    text_align=ft.TextAlign.RIGHT
)

# Botões de Ação
btn_salvar_nf = ft.ElevatedButton(
    "Salvar Nota Fiscal Completa", 
    icon=ft.Icons.SAVE_AS, 
    style=ft.ButtonStyle(bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE)
)

btn_cancelar_edicao = ft.ElevatedButton(
    "Cancelar Edição", 
    icon=ft.Icons.CANCEL, 
    visible=False,
    style=ft.ButtonStyle(bgcolor=ft.Colors.GREY_500, color=ft.Colors.WHITE)
)

# --- Controles Sub-Aba 2: Consultar NF-e ---

txt_filtro_nf_chave = ft.TextField(
    label="Pesquisar por Chave de Acesso (44 dígitos)...", 
    expand=2,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    text_size=13
)

txt_filtro_nf_numero = ft.TextField(
    label="Pesquisar por Nº NF-e...", 
    expand=1,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    text_size=13
)

txt_filtro_nf_reserva = ft.TextField(
    label="Pesquisar por Reserva...", 
    expand=1,
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    text_size=13
)

# Tabela de Consulta
tabela_consulta_nf_header = ft.DataTable(
    columns=[
        ft.DataColumn(ft.Container(ft.Text("Sel.", weight="bold"), alignment=ft.alignment.center)), 
        ft.DataColumn(TextoCabecalho("Data Entrada")), 
        ft.DataColumn(TextoCabecalho("Data Emissão")),
        ft.DataColumn(TextoCabecalho("Nº NF-e")),
        ft.DataColumn(TextoCabecalho("Reserva")), 
        ft.DataColumn(TextoCabecalho("Série")), 
        ft.DataColumn(TextoCabecalho("Fornecedor")), 
        ft.DataColumn(TextoCabecalho("Valor Total")), 
        ft.DataColumn(TextoCabecalho("Status")),
        ft.DataColumn(TextoCabecalho("Registrado Por")), 
        ft.DataColumn(TextoCabecalho("Opções")), 
    ], 
    rows=[],
    column_spacing=STYLE_COL_SPACING, 
    heading_row_height=STYLE_HEADER_HEIGHT,
    data_row_min_height=STYLE_ROW_HEIGHT
)

ids_notas_selecionadas = set()

# --- NOVA SUB-ABA: DETALHES DA NOTA (Itens) ---
tabela_consulta_nf_itens = ft.DataTable(
    columns=[
        ft.DataColumn(TextoCabecalho("Cód. Produto")), 
        ft.DataColumn(TextoCabecalho("Descrição")),
        ft.DataColumn(TextoCabecalho("Qtd.")), 
        ft.DataColumn(TextoCabecalho("Vlr. Unit.")),
        ft.DataColumn(TextoCabecalho("Vlr. Total Item")),
    ], 
    rows=[],
    column_spacing=STYLE_COL_SPACING,
    heading_row_height=STYLE_HEADER_HEIGHT,
    data_row_min_height=STYLE_ROW_HEIGHT
)

txt_titulo_nota_detalhe = ft.Text(
    "Nenhuma nota selecionada", 
    style=ft.TextThemeStyle.HEADLINE_SMALL,
    weight=ft.FontWeight.BOLD
)

btn_voltar_consulta = ft.ElevatedButton(
    "Voltar para Lista de Notas",
    icon=ft.Icons.ARROW_BACK,
    style=ft.ButtonStyle(bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE)
)

# --- Controles Sub-Aba 3: Fornecedores ---

txt_forn_nome = ft.TextField(label="Nome Fantasia", expand=2, border=ft.InputBorder.OUTLINE, border_radius=8, text_size=13)
txt_forn_razao = ft.TextField(label="Razão Social", expand=2, border=ft.InputBorder.OUTLINE, border_radius=8, text_size=13)
txt_forn_cnpj = ft.TextField(label="CNPJ", expand=1, border=ft.InputBorder.OUTLINE, border_radius=8, text_size=13)
txt_forn_endereco = ft.TextField(label="Endereço Completo", expand=1, border=ft.InputBorder.OUTLINE, border_radius=8, text_size=13)
txt_forn_contato = ft.TextField(label="Pessoa de Contato", expand=1, border=ft.InputBorder.OUTLINE, border_radius=8, text_size=13)
txt_forn_tel = ft.TextField(label="Telefone", expand=1, border=ft.InputBorder.OUTLINE, border_radius=8, text_size=13)
txt_forn_email = ft.TextField(label="E-mail", expand=1, border=ft.InputBorder.OUTLINE, border_radius=8, text_size=13)

tabela_fornecedores = ft.DataTable(
    columns=[
        ft.DataColumn(TextoCabecalho("ID")), 
        ft.DataColumn(TextoCabecalho("Nome Fantasia")), 
        ft.DataColumn(TextoCabecalho("CNPJ")), 
        ft.DataColumn(TextoCabecalho("Contato")),
        ft.DataColumn(TextoCabecalho("Cadastrado Por")) 
    ], 
    rows=[],
    column_spacing=STYLE_COL_SPACING,
    heading_row_height=STYLE_HEADER_HEIGHT,
    data_row_min_height=STYLE_ROW_HEIGHT
)

# --- Controle Principal da Aba ---
aba_compras_comercial = ft.Tabs(expand=1) 


# =========================================================================
# FUNÇÕES GLOBAIS
# =========================================================================

def limpar_formulario_nf(limpar_itens=True):
    page = dd_nf_fornecedor.page
    if not page: return
    try: app_state = page.app_state 
    except AttributeError: return

    try:
        if limpar_itens: app_state.itens_da_nota_atual.clear()
        app_state.id_nota_em_edicao = None
        
        dd_nf_fornecedor.value = None; txt_nf_numero.value = ""; txt_nf_serie.value = ""; txt_nf_chave.value = ""
        txt_nf_data_emissao.value = ""; txt_nf_cnpj_display.value = ""; txt_nf_endereco_display.value = ""; txt_nf_reserva.value = ""
        
        txt_item_cod.value = ""; txt_item_desc.value = ""; txt_item_ncm.value = ""; txt_item_cfop.value = ""
        txt_item_qtd.value = ""; txt_item_vlr_unit.value = ""; txt_item_icms.value = "0"
        txt_item_vlr_total_calc.value = "R$ 0.00"; txt_item_desc.read_only = False
        
        btn_salvar_nf.text = "Salvar Nota Fiscal Completa"; btn_salvar_nf.icon = ft.Icons.SAVE_AS
        
        eh_visualizador = False
        if app_state.usuario_atual and app_state.usuario_atual.get('funcao') == 'Visualizador':
             eh_visualizador = True
            
        if not eh_visualizador:
            btn_salvar_nf.style = ft.ButtonStyle(bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE)
        
        btn_cancelar_edicao.style = ft.ButtonStyle(bgcolor=ft.Colors.GREY_500, color=ft.Colors.WHITE)
        btn_cancelar_edicao.visible = False
        
        tabela_itens_nf_temp.rows.clear()
        txt_nf_valor_total_display.value = "Valor Total dos Itens: R$ 0.00"
        
        tabela_itens_nf_temp.rows.append(ft.DataRow(cells=[
            ft.DataCell(TextoCelula("Nenhum item adicionado...", cor=ft.Colors.GREY_500)),
            ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")),
            ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")),
            ft.DataCell(ft.Text("")), ft.DataCell(ft.Text(""))
        ]))
        
        page.update(dd_nf_fornecedor, txt_nf_numero, txt_nf_serie, txt_nf_chave, txt_nf_data_emissao, txt_nf_cnpj_display, txt_nf_endereco_display, txt_item_cod, txt_item_desc, txt_item_ncm, txt_item_cfop, txt_item_qtd, txt_item_vlr_unit, txt_item_icms, btn_salvar_nf, btn_cancelar_edicao, tabela_itens_nf_temp, txt_nf_valor_total_display, txt_item_vlr_total_calc, txt_nf_reserva)
    except Exception as ex: logging.error(f"Erro ao limpar formulário NF: {ex}", exc_info=True)

def carregar_fornecedores_dropdown_ui():
    page = dd_nf_fornecedor.page 
    if not page: return
    try:
        fornecedores_db = database.get_fornecedores_dropdown()
        options = [ft.dropdown.Option(str(f[0]), f"{f[1]} ({f[2]})") for f in fornecedores_db]
        dd_nf_fornecedor.options = options
        page.update(dd_nf_fornecedor)
    except Exception as ex: logging.error(f"Erro dropdown fornecedores: {ex}")

def exportar_nfs_excel(e: FilePickerResultEvent, page: ft.Page):
    if not e.path:
        page.snack_bar = ft.SnackBar(ft.Text("Operação cancelada!"), bgcolor=ft.Colors.ORANGE)
        page.snack_bar.open=True; page.update(); return

    try:
        if ids_notas_selecionadas:
            lista_ids = list(ids_notas_selecionadas)
            df_export = database.get_detalhes_notas_selecionadas(lista_ids)
            msg_sucesso = f"Relatório detalhado de {len(lista_ids)} notas gerado!"
        else:
            df_export = database.get_notas_fiscais_for_export(txt_filtro_nf_numero.value, txt_filtro_nf_chave.value, txt_filtro_nf_reserva.value)
            msg_sucesso = "Relatório geral de notas salvo!"

        if df_export.empty:
            page.snack_bar = ft.SnackBar(ft.Text("Nenhum dado encontrado para exportar."), bgcolor=ft.Colors.ORANGE)
            page.snack_bar.open=True; page.update(); return

        with pd.ExcelWriter(e.path) as writer:
            df_export.to_excel(writer, sheet_name="Relatorio_Notas", index=False)

        if hasattr(page, 'app_state') and page.app_state.usuario_atual:
            user_log = page.app_state.usuario_atual['nome']
            tipo_rel = "DETALHADO" if ids_notas_selecionadas else "GERAL"
            database.registrar_log_seguranca(user_log, "EXPORT_NFS", f"Exportou relatório {tipo_rel}: {os.path.basename(e.path)}")

        page.snack_bar = ft.SnackBar(ft.Text(msg_sucesso), bgcolor=ft.Colors.GREEN_500)
    except Exception as ex:
        logging.error(f"Erro export NFs: {ex}")
        page.snack_bar = ft.SnackBar(ft.Text(f"Erro ao salvar: {ex}"), bgcolor=ft.Colors.RED_500)
    
    page.snack_bar.open = True; page.update()


# =========================================================================
# FUNÇÃO BUILD (CONSTRUÇÃO DA TELA)
# =========================================================================

def build(page: ft.Page, app_state, file_picker_export_nf: ft.FilePicker):
    page.app_state = app_state 
    
    file_picker_export_nf.on_result = lambda e: exportar_nfs_excel(e, page)
    
    eh_visualizador = False
    if app_state.usuario_atual and app_state.usuario_atual.get('funcao') == 'Visualizador':
        eh_visualizador = True
    
    cor_botao_acao = ft.Colors.GREY_400 if eh_visualizador else ft.Colors.BLUE_700
    cor_botao_salvar = ft.Colors.GREY_400 if eh_visualizador else ft.Colors.GREEN_700

    def on_nf_fornecedor_selected(e_or_id):
        fornecedor_id = e_or_id.control.value if isinstance(e_or_id, ft.ControlEvent) else str(e_or_id)
        if not fornecedor_id:
            txt_nf_cnpj_display.value = ""; txt_nf_endereco_display.value = ""
            if page: page.update(txt_nf_cnpj_display, txt_nf_endereco_display)
            return
        try:
            fornecedor = database.get_fornecedor_details(int(fornecedor_id))
            if fornecedor:
                txt_nf_cnpj_display.value = fornecedor[0]
                txt_nf_endereco_display.value = fornecedor[1] or "Endereço não cadastrado"
            if page: page.update(txt_nf_cnpj_display, txt_nf_endereco_display)
        except: pass
        
        # Chama a verificação instantânea ao selecionar o fornecedor
        verificar_existencia_nota_ui(None)

    def atualizar_tabela_fornecedores_ui():
        tabela_fornecedores.rows.clear()
        try:
            fornecedores_db = database.get_fornecedores_tabela()
            if not fornecedores_db:
                 tabela_fornecedores.rows.append(ft.DataRow(cells=[
                     ft.DataCell(TextoCelula("Nenhum fornecedor cadastrado.", cor=ft.Colors.GREY_500)),
                     ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")), ft.DataCell(ft.Text(""))
                 ]))
            else:
                for f in fornecedores_db:
                    user_display = f[4] if len(f) > 4 and f[4] else "Sistema"
                    tabela_fornecedores.rows.append(ft.DataRow(cells=[
                        ft.DataCell(TextoCelula(str(f[0]))), 
                        ft.DataCell(TextoCelula(f[1])),
                        ft.DataCell(TextoCelula(f[2])), 
                        ft.DataCell(TextoCelula(f[3] or "---")),
                        ft.DataCell(TextoCelula(user_display, cor=ft.Colors.BLUE_700, weight="bold"))
                    ]))
        except Exception as ex: logging.error(f"Erro tabela fornecedores: {ex}")
        if page: page.update(tabela_fornecedores)

    def cadastrar_fornecedor_click(e):
        if eh_visualizador:
            page.snack_bar = ft.SnackBar(ft.Text("Acesso Negado: Visualizadores não podem cadastrar."), bgcolor=ft.Colors.RED); page.snack_bar.open=True; page.update(); return

        if not txt_forn_nome.value or not txt_forn_cnpj.value:
            page.snack_bar = ft.SnackBar(ft.Text("Nome Fantasia e CNPJ são obrigatórios!"), bgcolor=ft.Colors.RED); page.snack_bar.open=True; page.update(); return
        
        try:
            usuario_logado = app_state.usuario_atual['nome'] if hasattr(app_state, 'usuario_atual') and app_state.usuario_atual else "Sistema"
            dados_fornecedor = (txt_forn_nome.value, txt_forn_razao.value, txt_forn_cnpj.value, txt_forn_endereco.value, txt_forn_contato.value, txt_forn_tel.value, txt_forn_email.value, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            database.create_fornecedor(dados_fornecedor, usuario_log=usuario_logado)
            
            page.snack_bar = ft.SnackBar(ft.Text("Fornecedor cadastrado com sucesso!"), bgcolor=ft.Colors.GREEN)
            txt_forn_nome.value = ""; txt_forn_razao.value = ""; txt_forn_cnpj.value = ""; txt_forn_endereco.value = ""; txt_forn_contato.value = ""; txt_forn_tel.value = ""; txt_forn_email.value = ""
            atualizar_tabela_fornecedores_ui(); carregar_fornecedores_dropdown_ui()
        except Exception as ex:
            page.snack_bar = ft.SnackBar(ft.Text(f"Erro: {ex}"), bgcolor=ft.Colors.RED)
        page.snack_bar.open = True; page.update()

    def calcular_item_total(e):
        try:
            qtd = float(txt_item_qtd.value) if txt_item_qtd.value else 0
            vlr_unit = float(txt_item_vlr_unit.value) if txt_item_vlr_unit.value else 0
            total = qtd * vlr_unit
            txt_item_vlr_total_calc.value = f"R$ {total:,.2f}"
        except: txt_item_vlr_total_calc.value = "R$ 0.00"
        if page: page.update(txt_item_vlr_total_calc)

    def buscar_produto_catalogo_ui(e):
        cod_produto = e.control.value.strip()
        txt_item_desc.value = ""; txt_item_ncm.value = ""; txt_item_cfop.value = ""; txt_item_vlr_unit.value = ""
        txt_item_desc.read_only = False
        if not cod_produto:
            if page: page.update(txt_item_desc, txt_item_ncm, txt_item_cfop, txt_item_vlr_unit)
            return
        try:
            produto = database.get_produto_catalogo(cod_produto)
            if produto:
                desc, ncm, cfop, valor_unit = produto
                txt_item_desc.value = desc; txt_item_vlr_unit.value = str(valor_unit or 0.0) 
                txt_item_desc.read_only = True; txt_item_ncm.value = ""; txt_item_cfop.value = ""
                calcular_item_total(None); txt_item_ncm.focus() 
            else: txt_item_desc.focus() 
            if page: page.update(txt_item_desc, txt_item_ncm, txt_item_cfop, txt_item_vlr_unit)
        except: pass

    def adicionar_item_temp_click(e):
        if eh_visualizador:
            page.snack_bar = ft.SnackBar(ft.Text("Acesso Negado."), bgcolor=ft.Colors.RED); page.snack_bar.open=True; page.update(); return

        if not all([txt_item_desc.value, txt_item_qtd.value, txt_item_vlr_unit.value]):
            page.snack_bar = ft.SnackBar(ft.Text("Descrição, Qtd e Vlr. Unit. obrigatórios!"), bgcolor=ft.Colors.RED); page.snack_bar.open=True; page.update(); return
        try:
            qtd = float(txt_item_qtd.value); vlr_unit = float(txt_item_vlr_unit.value); vlr_icms = float(txt_item_icms.value) if txt_item_icms.value else 0.0
            item_data = {"cod_produto": txt_item_cod.value.strip() or None, "descricao": txt_item_desc.value, "ncm_sh": txt_item_ncm.value or None, "cfop": txt_item_cfop.value or None, "quantidade": qtd, "valor_unitario": vlr_unit, "valor_total_item": qtd * vlr_unit, "valor_icms": vlr_icms}
            app_state.itens_da_nota_atual.append(item_data)
            atualizar_tabela_temp_itens_ui()
            txt_item_cod.value = ""; txt_item_desc.value = ""; txt_item_ncm.value = ""; txt_item_cfop.value = ""; txt_item_qtd.value = ""; txt_item_vlr_unit.value = ""; txt_item_icms.value = "0"; calcular_item_total(None)
            txt_item_desc.read_only = False; txt_item_cod.focus()
            if page: page.update()
        except: page.snack_bar = ft.SnackBar(ft.Text("Erro valores"), bgcolor=ft.Colors.RED); page.snack_bar.open=True; page.update()

    def remover_item_temp(item_para_remover):
        app_state.itens_da_nota_atual.remove(item_para_remover)
        atualizar_tabela_temp_itens_ui()
        if page: page.update()

    def atualizar_tabela_temp_itens_ui():
        tabela_itens_nf_temp.rows.clear(); valor_total_calculado_nota = 0.0
        if not app_state.itens_da_nota_atual:
            tabela_itens_nf_temp.rows.append(ft.DataRow(cells=[
                ft.DataCell(TextoCelula("Nenhum item adicionado...", cor=ft.Colors.GREY_500)),
                ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")),
                ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")),
                ft.DataCell(ft.Text("")), ft.DataCell(ft.Text(""))
            ]))
        else:
            for item in app_state.itens_da_nota_atual:
                btn_remover = ft.IconButton(icon=ft.Icons.DELETE, icon_color=ft.Colors.RED, on_click=lambda e, item_ref=item: remover_item_temp(item_ref))
                tabela_itens_nf_temp.rows.append(ft.DataRow(cells=[
                    ft.DataCell(TextoCelula(item["cod_produto"] or "---")), 
                    ft.DataCell(TextoCelula(item["descricao"])), 
                    ft.DataCell(TextoCelula(f"{item['quantidade']:.2f}")), 
                    ft.DataCell(TextoCelula(f"R$ {item['valor_unitario']:.2f}")), 
                    ft.DataCell(TextoCelula(f"R$ {item['valor_total_item']:.2f}", weight="bold")), 
                    ft.DataCell(TextoCelula(f"R$ {item['valor_icms']:.2f}")), 
                    ft.DataCell(TextoCelula(item["ncm_sh"] or "---")), 
                    ft.DataCell(TextoCelula(item["cfop"] or "---")), 
                    ft.DataCell(btn_remover)
                ]))
                valor_total_calculado_nota += item['valor_total_item']
        txt_nf_valor_total_display.value = f"Valor Total dos Itens: R$ {valor_total_calculado_nota:,.2f}"
        if page: page.update(tabela_itens_nf_temp, txt_nf_valor_total_display)

    # --- [IMPORTANTE] FUNÇÃO DE VERIFICAÇÃO INSTANTÂNEA ---
    def verificar_existencia_nota_ui(e):
        # Captura os valores
        chave = txt_nf_chave.value.replace(".", "").replace(" ", "").strip()
        num = txt_nf_numero.value
        serie = txt_nf_serie.value
        forn = dd_nf_fornecedor.value

        # Lógica: Verifica se temos dados suficientes para consultar
        should_check = False
        
        # Caso 1: Chave de acesso completa
        if len(chave) == 44: 
            should_check = True
        
        # Caso 2: Combinação Fornecedor + Número + Série preenchida
        if num and serie and forn: 
            should_check = True

        if should_check:
            try:
                forn_id_int = int(forn) if forn else 0
                id_existente = database.check_nota_existe(chave, num, serie, forn_id_int)
                
                if id_existente:
                    # Se estamos editando, e o ID encontrado for o mesmo, não alerta
                    is_editing = app_state.id_nota_em_edicao is not None
                    if is_editing and id_existente == app_state.id_nota_em_edicao:
                        return

                    # ALERTA DE DUPLICIDADE (CORRIGIDO PARA NÃO CONGELAR)
                    dlg = None # Declaração local
                    
                    def fechar_dlg_alerta(e):
                        dlg.open = False
                        page.update()
                        # Opcional: Limpar os campos para forçar o usuário a corrigir
                        # txt_nf_chave.value = ""; txt_nf_numero.value = ""
                        # page.update()

                    dlg = ft.AlertDialog(
                        modal=True, # Bloqueia fundo
                        title=ft.Row([ft.Icon(ft.Icons.WARNING, color=ft.Colors.RED), ft.Text("Nota Fiscal Duplicada!")]),
                        content=ft.Column([
                            ft.Text("O sistema encontrou esta nota já registrada.", weight="bold"),
                            ft.Divider(),
                            ft.Text(f"Chave: {chave}" if len(chave)==44 else f"Nota: {num} / Série: {serie}"),
                            ft.Text("\nPor favor, verifique na aba 'Consultar NF-e' antes de prosseguir."),
                        ], tight=True),
                        actions=[ft.TextButton("Entendi", on_click=fechar_dlg_alerta)],
                        actions_alignment=ft.MainAxisAlignment.END
                    )
                    page.overlay.append(dlg)
                    dlg.open = True
                    page.update()
            except Exception as ex_check:
                logging.error(f"Erro check duplicidade: {ex_check}")

    def salvar_nota_fiscal_click(e):
        # 1. Verificação de Permissão
        if eh_visualizador:
            page.snack_bar = ft.SnackBar(ft.Text("Acesso Negado: Visualizadores não salvam NF."), bgcolor=ft.Colors.RED)
            page.snack_bar.open=True
            page.update()
            return

        # 2. Validações de Campos Vazios
        if not all([dd_nf_fornecedor.value, txt_nf_numero.value, txt_nf_serie.value, txt_nf_chave.value]):
            page.snack_bar = ft.SnackBar(ft.Text("Preencha cabeçalho da NF!"), bgcolor=ft.Colors.RED)
            page.snack_bar.open=True
            page.update()
            return

        # 3. Tratamento da Chave de Acesso
        chave_acesso = txt_nf_chave.value.replace(".", "").replace(" ", "").strip() 
        
        if len(chave_acesso) != 44 or not chave_acesso.isdigit():
            page.snack_bar = ft.SnackBar(ft.Text("Chave inválida (44 dígitos)."), bgcolor=ft.Colors.RED)
            page.snack_bar.open=True
            page.update()
            return
        
        # 4. Verifica se há itens
        if not app_state.itens_da_nota_atual:
            page.snack_bar = ft.SnackBar(ft.Text("Adicione itens!"), bgcolor=ft.Colors.RED)
            page.snack_bar.open=True
            page.update()
            return

        # 5. BLOQUEIO DE DUPLICIDADE FINAL (Segurança extra)
        # Reutilizamos a lógica, mas agora bloqueando o save
        try:
            forn_id_int = int(dd_nf_fornecedor.value)
            id_existente = database.check_nota_existe(chave_acesso, txt_nf_numero.value, txt_nf_serie.value, forn_id_int)
            
            if id_existente:
                is_editing = app_state.id_nota_em_edicao is not None
                if not is_editing or (is_editing and id_existente != app_state.id_nota_em_edicao):
                    # Chama o alerta visual (mesma função)
                    verificar_existencia_nota_ui(None) 
                    return # BLOQUEIA O SALVAMENTO
        except Exception as ex_check:
             logging.error(f"Erro ao verificar duplicidade: {ex_check}")

        # 6. Preparação dos Dados para Salvar
        header_data = {
            "numero_nf": txt_nf_numero.value, 
            "serie": txt_nf_serie.value, 
            "chave_acesso": chave_acesso, 
            "fornecedor_id": int(dd_nf_fornecedor.value), 
            "data_emissao": txt_nf_data_emissao.value or None, 
            "reserva": txt_nf_reserva.value or None, 
            "valor_total_nota": sum(item['valor_total_item'] for item in app_state.itens_da_nota_atual)
        }

        # 7. Gravação no Banco
        try:
            usuario_logado = app_state.usuario_atual['nome'] if hasattr(app_state, 'usuario_atual') and app_state.usuario_atual else "Sistema"
            
            database.salvar_nota_fiscal_db(
                header_data, 
                app_state.itens_da_nota_atual, 
                app_state.id_nota_em_edicao, 
                usuario_log=usuario_logado
            )
            
            page.snack_bar = ft.SnackBar(ft.Text("Nota Fiscal registrada com sucesso!"), bgcolor=ft.Colors.GREEN)
            
            # Limpa tudo e atualiza a tela
            limpar_formulario_nf(limpar_itens=True)
            
            if 'estoque_geral_buscar' in app_state.refresh_funcs: 
                app_state.refresh_funcs['estoque_geral_buscar']()
        
        except Exception as ex:
            # Tratamento de erro final (caso o banco pegue algo)
            msg_erro = f"Erro ao salvar: {ex}"
            if "UNIQUE" in str(ex).upper():
                msg_erro = "Erro: Esta Chave de Acesso já está cadastrada no banco."
            
            page.snack_bar = ft.SnackBar(ft.Text(msg_erro), bgcolor=ft.Colors.RED)
        
        page.snack_bar.open = True
        page.update()

    def carregar_itens_nota_ui(nota_id):
        tabela_consulta_nf_itens.rows.clear()
        try:
            itens = database.get_itens_nota(nota_id)
            for item in itens:
                tabela_consulta_nf_itens.rows.append(ft.DataRow(cells=[
                    ft.DataCell(TextoCelula(item[0] or "---")), 
                    ft.DataCell(TextoCelula(item[1])), 
                    ft.DataCell(TextoCelula(f"{item[2]:,.2f}")), 
                    ft.DataCell(TextoCelula(f"R$ {item[3]:,.2f}")), 
                    ft.DataCell(TextoCelula(f"R$ {item[4]:,.2f}"))
                ]))
            
            # --- LÓGICA DE NAVEGAÇÃO PARA NOVA ABA ---
            txt_titulo_nota_detalhe.value = f"Detalhes da NF ID: {nota_id}"
            
            # Muda para a aba de índice 3 (Detalhes)
            aba_compras_comercial.selected_index = 3
            if page: page.update(aba_compras_comercial, tabela_consulta_nf_itens, txt_titulo_nota_detalhe)
        except: pass

    def iniciar_edicao_nota_ui(nota_id):
        if eh_visualizador:
            page.snack_bar = ft.SnackBar(ft.Text("Acesso Negado: Visualizadores não editam NF."), bgcolor=ft.Colors.RED); page.snack_bar.open=True; page.update(); return

        try:
            header, itens_db = database.get_nota_for_edit(nota_id)
            forn_id, num, serie, chave, data_emissao, reserva = header
            limpar_formulario_nf(limpar_itens=True)
            for item in itens_db:
                cod, desc, ncm, cfop, qtd, vlr_unit, vlr_icms = item
                app_state.itens_da_nota_atual.append({"cod_produto": cod, "descricao": desc, "ncm_sh": ncm, "cfop": cfop, "quantidade": qtd, "valor_unitario": vlr_unit, "valor_total_item": (qtd or 0) * (vlr_unit or 0), "valor_icms": vlr_icms or 0.0})
            dd_nf_fornecedor.value = str(forn_id); txt_nf_numero.value = num; txt_nf_serie.value = serie; txt_nf_chave.value = chave; txt_nf_data_emissao.value = data_emissao or ""; txt_nf_reserva.value = reserva or ""
            app_state.id_nota_em_edicao = nota_id
            btn_salvar_nf.text = "Atualizar Nota Fiscal"; btn_salvar_nf.icon = ft.Icons.SAVE_AS; btn_salvar_nf.style = ft.ButtonStyle(bgcolor=ft.Colors.ORANGE_700, color=ft.Colors.WHITE)
            btn_cancelar_edicao.visible = True; on_nf_fornecedor_selected(str(forn_id)); atualizar_tabela_temp_itens_ui(); aba_compras_comercial.selected_index = 0
            page.snack_bar = ft.SnackBar(ft.Text(f"Modo de Edição: Carregada NF Nº {num}."), bgcolor=ft.Colors.ORANGE); page.snack_bar.open = True
            if page: page.update(aba_compras_comercial, btn_salvar_nf, btn_cancelar_edicao)
        except Exception as ex:
            app_state.id_nota_em_edicao = None; page.snack_bar = ft.SnackBar(ft.Text(f"Erro ao carregar: {ex}"), bgcolor=ft.Colors.RED); page.snack_bar.open=True; page.update()

    # --- LÓGICA DE CHECKBOX DA TABELA ---
    def on_checkbox_change(e, nota_id):
        is_checked = e.control.value
        if is_checked:
            ids_notas_selecionadas.add(nota_id)
        else:
            ids_notas_selecionadas.discard(nota_id)
        
        # Atualiza texto do botão
        qtd = len(ids_notas_selecionadas)
        if qtd > 0:
            btn_exportar_nf.text = f"Exportar Detalhado ({qtd})"
            btn_exportar_nf.style.bgcolor = ft.Colors.BLUE_700
        else:
            btn_exportar_nf.text = "Exportar Resultado para Excel"
            btn_exportar_nf.style.bgcolor = ft.Colors.GREEN_700
        
        btn_exportar_nf.update()

    # Botão de Exportar (Definido aqui para usar na tabela)
    btn_exportar_nf = ft.ElevatedButton(
        "Exportar Resultado para Excel",
        icon=ft.Icons.DOWNLOAD,
        # --- CORREÇÃO IMPORTANTE: Botão agora só ABRE o modal ---
        on_click=lambda _: file_picker_export_nf.save_file(file_name="Relatorio_Notas.xlsx"),
        style=ft.ButtonStyle(bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE)
    )
    
    # Evento do botão voltar da sub-aba detalhes
    btn_voltar_consulta.on_click = lambda e: setattr(aba_compras_comercial, 'selected_index', 1) or page.update(aba_compras_comercial)

    def buscar_notas_fiscais_ui():
        tabela_consulta_nf_header.rows.clear()
        ids_notas_selecionadas.clear()
        btn_exportar_nf.text = "Exportar Resultado para Excel"
        btn_exportar_nf.style.bgcolor = ft.Colors.GREEN_700

        try:
            notas = database.get_notas_fiscais(txt_filtro_nf_numero.value or None, txt_filtro_nf_chave.value.strip() or None, txt_filtro_nf_reserva.value or None)
            if not notas: 
                tabela_consulta_nf_header.rows.append(ft.DataRow(cells=[
                    ft.DataCell(TextoCelula("Nenhuma nota encontrada.")), ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")), ft.DataCell(ft.Text(""))
                ]))
            for nota in notas:
                nota_id, data, data_emissao, num_nf, serie, fornecedor, reserva, valor, status, usuario_resp = nota
                usuario_display = usuario_resp if usuario_resp else "Sistema"
                
                ckb = ft.Checkbox(on_change=lambda e, nid=nota_id: on_checkbox_change(e, nid))
                
                # --- MENU DE AÇÕES (TRÊS PONTINHOS) ---
                menu_acoes = ft.PopupMenuButton(
                    icon=ft.Icons.MORE_VERT,
                    items=[
                        ft.PopupMenuItem(text="Ver Itens", icon=ft.Icons.LIST, on_click=lambda e, n_id=nota_id: carregar_itens_nota_ui(n_id)),
                        ft.PopupMenuItem(text="Editar", icon=ft.Icons.EDIT, on_click=lambda e, n_id=nota_id: iniciar_edicao_nota_ui(n_id), disabled=(status != 'FINALIZADA' or eh_visualizador)),
                    ]
                )
                
                tabela_consulta_nf_header.rows.append(ft.DataRow(cells=[
                    ft.DataCell(ckb), # Checkbox
                    ft.DataCell(TextoCelula(data)), 
                    ft.DataCell(TextoCelula(data_emissao or "---")), 
                    ft.DataCell(TextoCelula(num_nf)), 
                    ft.DataCell(TextoCelula(reserva or "---")), 
                    ft.DataCell(TextoCelula(serie)), 
                    ft.DataCell(TextoCelula(fornecedor)), 
                    ft.DataCell(TextoCelula(f"R$ {valor:,.2f}")), 
                    ft.DataCell(TextoCelula(status)),
                    ft.DataCell(TextoCelula(usuario_display, cor="blue", weight="bold")),
                    ft.DataCell(ft.Container(menu_acoes, alignment=ft.alignment.center)), # Menu
                ]))
            if page: page.update(tabela_consulta_nf_header, btn_exportar_nf)
        except Exception as ex: logging.error(f"Erro busca NF: {ex}")
            
    def on_compras_tab_change_ui(e=None):
        idx = aba_compras_comercial.selected_index
        if idx == 0: carregar_fornecedores_dropdown_ui()
        elif idx == 1: buscar_notas_fiscais_ui()
        elif idx == 2: atualizar_tabela_fornecedores_ui(); carregar_fornecedores_dropdown_ui()

    dd_nf_fornecedor.on_change = on_nf_fornecedor_selected; txt_item_cod.on_blur = buscar_produto_catalogo_ui
    txt_item_qtd.on_change = calcular_item_total; txt_item_vlr_unit.on_change = calcular_item_total
    
    # --- [GATILHOS DE VERIFICAÇÃO] ---
    # Verifica quando sai do campo (blur)
    txt_nf_numero.on_blur = verificar_existencia_nota_ui
    txt_nf_serie.on_blur = verificar_existencia_nota_ui
    
    # Verifica quando muda (se atingir 44 digitos) ou quando sai
    txt_nf_chave.on_blur = verificar_existencia_nota_ui
    txt_nf_chave.on_change = verificar_existencia_nota_ui

    # 4. DEFINIÇÃO DE BOTÕES
    btn_adicionar_item = ft.ElevatedButton(
        "Adicionar Item", 
        icon=ft.Icons.ADD, 
        on_click=adicionar_item_temp_click, 
        disabled=eh_visualizador, 
        style=ft.ButtonStyle(bgcolor=cor_botao_acao, color=ft.Colors.WHITE)
    )
    
    btn_salvar_nf.on_click = salvar_nota_fiscal_click; 
    btn_salvar_nf.disabled = eh_visualizador; 
    if eh_visualizador:
        btn_salvar_nf.style.bgcolor = ft.Colors.GREY_400
    else:
        btn_salvar_nf.style.bgcolor = cor_botao_salvar

    btn_cancelar_edicao.on_click = lambda e: limpar_formulario_nf(limpar_itens=True)
    
    btn_buscar_nf = ft.ElevatedButton(
        "Buscar", 
        icon=ft.Icons.SEARCH, 
        on_click=lambda e: buscar_notas_fiscais_ui(), 
        style=ft.ButtonStyle(bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE)
    )

    txt_filtro_nf_chave.on_submit = lambda e: buscar_notas_fiscais_ui(); txt_filtro_nf_numero.on_submit = lambda e: buscar_notas_fiscais_ui()
    
    btn_salvar_fornecedor = ft.ElevatedButton(
        "Salvar Fornecedor", 
        icon=ft.Icons.SAVE, 
        on_click=cadastrar_fornecedor_click, 
        disabled=eh_visualizador, 
        style=ft.ButtonStyle(bgcolor=cor_botao_acao, color=ft.Colors.WHITE)
    )
    
    app_state.refresh_funcs['compras_limpar_form'] = limpar_formulario_nf
    app_state.refresh_funcs['compras_on_sub_tab_change'] = on_compras_tab_change_ui

    # --- LAYOUT E CONSTRUÇÃO DAS ABAS (COM SCROLL) ---
    
    # Tabela de itens temporários com Scroll
    container_tabela_itens_temp = ft.Container(
        content=ft.Row([tabela_itens_nf_temp], scroll=ft.ScrollMode.ALWAYS),
        border=ft.border.all(1, ft.Colors.GREY_300), 
        border_radius=5
    )
    
    aba_reg_nf = ft.Container(content=ft.Column(scroll=ft.ScrollMode.ADAPTIVE, spacing=20, controls=[
        ft.Text("Registrar Entrada de Nota Fiscal (DANFE)", style=ft.TextThemeStyle.HEADLINE_MEDIUM),
        ft.Card(elevation=4, content=ft.Container(padding=15, content=ft.Column([
            ft.Text("1. Dados do Cabeçalho", style=ft.TextThemeStyle.HEADLINE_SMALL),
            ft.Row([dd_nf_fornecedor, ft.IconButton(icon=ft.Icons.REFRESH, on_click=lambda e: carregar_fornecedores_dropdown_ui())]),
            ft.Row([txt_nf_cnpj_display, txt_nf_endereco_display]), ft.Row([txt_nf_numero, txt_nf_serie]), ft.Row([txt_nf_data_emissao, txt_nf_reserva]), txt_nf_chave]))),
        ft.Card(elevation=4, content=ft.Container(padding=15, content=ft.Column([
            ft.Text("2. Itens da Nota", style=ft.TextThemeStyle.HEADLINE_SMALL), ft.Row([txt_item_cod, txt_item_desc, txt_item_ncm, txt_item_cfop]), ft.Row([txt_item_qtd, txt_item_vlr_unit, txt_item_icms, ft.Container(txt_item_vlr_total_calc, alignment=ft.alignment.center_left, expand=1)]), ft.Row([btn_adicionar_item], alignment=ft.MainAxisAlignment.END)]))),
        ft.Card(elevation=4, content=ft.Container(padding=15, content=ft.Column([
            ft.Text("3. Resumo da Nota", style=ft.TextThemeStyle.HEADLINE_SMALL), container_tabela_itens_temp, ft.Divider(), ft.Row([txt_nf_valor_total_display], alignment=ft.MainAxisAlignment.END), ft.Row([btn_cancelar_edicao, btn_salvar_nf], alignment=ft.MainAxisAlignment.END)])))
    ]), padding=0)
    
    # Tabela de consulta com Scroll
    container_tabela_consulta_header = ft.Container(
        content=ft.Row([tabela_consulta_nf_header], scroll=ft.ScrollMode.ALWAYS),
        border=ft.border.all(1, ft.Colors.GREY_300), 
        border_radius=5, 
        expand=True
    )
    
    aba_consulta_nf = ft.Container(padding=0, content=ft.Column(scroll=ft.ScrollMode.ADAPTIVE, spacing=20, controls=[ft.Text("Consultar Notas Fiscais", style=ft.TextThemeStyle.HEADLINE_MEDIUM), ft.Card(elevation=4, content=ft.Container(padding=15, content=ft.Column([ft.Row([txt_filtro_nf_numero, txt_filtro_nf_reserva, txt_filtro_nf_chave]), ft.Row([btn_exportar_nf, btn_buscar_nf], alignment=ft.MainAxisAlignment.END, spacing=10), container_tabela_consulta_header]))) ]))
    
    # Aba de Detalhes
    aba_detalhes_nf = ft.Container(padding=0, content=ft.Column(scroll=ft.ScrollMode.ADAPTIVE, spacing=20, controls=[
        ft.Row([btn_voltar_consulta, txt_titulo_nota_detalhe]),
        ft.Card(elevation=4, content=ft.Container(padding=15, content=ft.Column([
            ft.Container(
                content=ft.Row([tabela_consulta_nf_itens], scroll=ft.ScrollMode.ALWAYS),
                border=ft.border.all(1, ft.Colors.GREY_300),
                border_radius=5
            )
        ])))
    ]))
    
    # Tabela de fornecedores com Scroll
    container_tabela_fornecedores = ft.Container(
        content=ft.Row([tabela_fornecedores], scroll=ft.ScrollMode.ALWAYS),
        border=ft.border.all(1, ft.Colors.GREY_300), 
        border_radius=5, 
        expand=True
    )
    
    aba_cad_fornecedor = ft.Container(padding=0, content=ft.Column(scroll=ft.ScrollMode.ADAPTIVE, spacing=20, controls=[ft.Text("Gerenciamento de Fornecedores", style=ft.TextThemeStyle.HEADLINE_MEDIUM), ft.Card(elevation=4, content=ft.Container(padding=15, content=ft.Column([ft.Text("Cadastrar Novo Fornecedor", style=ft.TextThemeStyle.HEADLINE_SMALL), ft.Row([txt_forn_nome, txt_forn_razao]), ft.Row([txt_forn_cnpj, txt_forn_endereco]), ft.Row([txt_forn_contato, txt_forn_tel, txt_forn_email]), ft.Row([btn_salvar_fornecedor], alignment=ft.MainAxisAlignment.END)]))), ft.Text("Fornecedores Cadastrados", style=ft.TextThemeStyle.HEADLINE_SMALL), container_tabela_fornecedores]))

    aba_compras_comercial.tabs = [
        ft.Tab("Registrar NF-e", icon=ft.Icons.NOTE_ADD, content=aba_reg_nf), 
        ft.Tab("Consultar NF-e", icon=ft.Icons.MANAGE_SEARCH, content=aba_consulta_nf), 
        ft.Tab("Fornecedores", icon=ft.Icons.BUSINESS, content=aba_cad_fornecedor),
        ft.Tab("Detalhes da Nota", icon=ft.Icons.LIST_ALT, content=aba_detalhes_nf) # Nova aba de detalhes
    ]
    aba_compras_comercial.on_change = on_compras_tab_change_ui
    return aba_compras_comercial