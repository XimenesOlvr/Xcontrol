# /SysCabo/ui_components/tab_estoque_geral.py
# VERSÃO V42.1 - FIX FINAL EXPORTAÇÃO (CORREÇÃO DO CRASH)
# - Corrigido o erro "FilePicker object has no attribute path".
# - Evento on_result configurado corretamente na função build.

import flet as ft
import pandas as pd
from flet import FilePickerResultEvent
from datetime import datetime
import logging
import os
import sqlite3 

import database # Nosso "motor" do banco de dados

# =============================================================================
# FUNÇÕES AUXILIARES
# =============================================================================

def formatar_milhar_br(q):
    """
    Formata um número para o padrão brasileiro de INTEIROS (ex: 1.234, 100, 5).
    Remove qualquer casa decimal (.0).
    """
    if q is None:
        return "0"
    
    try:
        val_float = float(q)
        val_int = int(round(val_float))
        q_formatado_us = f"{val_int:,}"
        q_formatado_br = q_formatado_us.replace(",", ".")
        return q_formatado_br
    except:
        return str(q)

# =============================================================================
# DEFINIÇÃO DOS CONTROLES DA INTERFACE (ESCOPO GLOBAL)
# =============================================================================

# --- SUB-ABA 1: ESTOQUE GERAL ---

txt_filtro_estoque_geral = ft.TextField(
    label="Pesquisar por Código ou Descrição...", 
    expand=True, 
    border=ft.InputBorder.OUTLINE, 
    border_radius=8,
    prefix_icon=ft.Icons.SEARCH
)

kpi_total_valor_estoque_geral = ft.Text(
    value="Valor Total do Estoque: R$ 0,00", 
    style=ft.TextThemeStyle.HEADLINE_SMALL, 
    weight=ft.FontWeight.BOLD,
    color=ft.Colors.BLUE_900
)

tabela_estoque_geral = ft.DataTable(
    columns=[
        ft.DataColumn(ft.Text("Cód. Produto", weight=ft.FontWeight.BOLD)), 
        ft.DataColumn(ft.Text("Descrição", weight=ft.FontWeight.BOLD)),
        ft.DataColumn(ft.Text("Qtd. em Estoque", weight=ft.FontWeight.BOLD), numeric=True), 
        ft.DataColumn(ft.Text("Valor Médio Unit.", weight=ft.FontWeight.BOLD), numeric=True),
        ft.DataColumn(ft.Text("Valor Total", weight=ft.FontWeight.BOLD), numeric=True), 
        ft.DataColumn(ft.Text("Última Entrada", weight=ft.FontWeight.BOLD)),
    ], 
    rows=[], 
    expand=True,
    border=ft.border.all(1, ft.Colors.GREY_300),
    vertical_lines=ft.border.BorderSide(1, ft.Colors.GREY_200),
    horizontal_lines=ft.border.BorderSide(1, ft.Colors.GREY_200),
)

# --- SUB-ABA 2: MOVIMENTAÇÃO MANUAL & HISTÓRICO ---

tabela_historico_geral = ft.DataTable(
    columns=[
        ft.DataColumn(ft.Text("Data/Hora", weight=ft.FontWeight.BOLD)), 
        ft.DataColumn(ft.Text("Item", weight=ft.FontWeight.BOLD)),
        ft.DataColumn(ft.Text("Cód.", weight=ft.FontWeight.BOLD)), 
        ft.DataColumn(ft.Text("Tipo", weight=ft.FontWeight.BOLD)),
        ft.DataColumn(ft.Text("Qtd.", weight=ft.FontWeight.BOLD)), 
        ft.DataColumn(ft.Text("Obs.", weight=ft.FontWeight.BOLD)),
        ft.DataColumn(ft.Text("Usuário", weight=ft.FontWeight.BOLD)), 
    ], 
    rows=[], 
    expand=True,
    border=ft.border.all(1, ft.Colors.GREY_300),
    vertical_lines=ft.border.BorderSide(1, ft.Colors.GREY_200),
    horizontal_lines=ft.border.BorderSide(1, ft.Colors.GREY_200),
)

# Campos de Movimentação Unitária
txt_mov_cod_produto = ft.TextField(label="Código do Produto", expand=1, border=ft.InputBorder.OUTLINE, border_radius=8)
info_mov_produto = ft.Text(value="", size=16, weight=ft.FontWeight.BOLD, visible=False)
txt_mov_quantidade = ft.TextField(label="Quantidade", width=150, input_filter=ft.InputFilter(regex_string=r"[0-9]"), border=ft.InputBorder.OUTLINE, border_radius=8)
txt_mov_observacao = ft.TextField(label="Observação (Opcional)", expand=2, border=ft.InputBorder.OUTLINE, border_radius=8)

# Campo para Importação em Massa (Excel)
txt_inventario_obs = ft.TextField(label="Observação (Obrigatória para Inventário)", expand=True, hint_text="Ex: Inventário mensal - Base Sorocaba", border=ft.InputBorder.OUTLINE, border_radius=8, prefix_icon=ft.Icons.NOTE)

# --- SUB-ABA 3: CADASTRO DE ITENS (CATÁLOGO) ---
txt_cad_cod_produto = ft.TextField(label="Código do Produto (Único)", expand=1, border=ft.InputBorder.OUTLINE, border_radius=8)
txt_cad_descricao = ft.TextField(label="Descrição do Produto", expand=2, border=ft.InputBorder.OUTLINE, border_radius=8)
txt_cad_ncm = ft.TextField(label="NCM/SH", width=150, border=ft.InputBorder.OUTLINE, border_radius=8)
txt_cad_cfop = ft.TextField(label="CFOP", width=150, border=ft.InputBorder.OUTLINE, border_radius=8)
txt_cad_valor_unit = ft.TextField(label="Valor Unitário (R$)", width=150, input_filter=ft.InputFilter(regex_string=r"[0-9.]"), border=ft.InputBorder.OUTLINE, border_radius=8)

tabela_catalogo_produtos = ft.DataTable(
    columns=[
        ft.DataColumn(ft.Text("Cód. Produto", weight=ft.FontWeight.BOLD)), 
        ft.DataColumn(ft.Text("Descrição", weight=ft.FontWeight.BOLD)),
        ft.DataColumn(ft.Text("Valor Unit. (R$)", weight=ft.FontWeight.BOLD), numeric=True), 
        ft.DataColumn(ft.Text("Ações", weight=ft.FontWeight.BOLD)),
    ], 
    rows=[], 
    expand=True,
    border=ft.border.all(1, ft.Colors.GREY_300),
    vertical_lines=ft.border.BorderSide(1, ft.Colors.GREY_200),
    horizontal_lines=ft.border.BorderSide(1, ft.Colors.GREY_200),
)

txt_filtro_catalogo = ft.TextField(label="Pesquisar Catálogo...", expand=True, border=ft.InputBorder.OUTLINE, border_radius=8, prefix_icon=ft.Icons.SEARCH)

# Botões Globais
btn_salvar_item_catalogo = ft.ElevatedButton("Cadastrar Item", icon=ft.Icons.ADD, style=ft.ButtonStyle(bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE, shape=ft.RoundedRectangleBorder(radius=8), padding=15))
btn_cancelar_edicao_catalogo = ft.ElevatedButton("Cancelar Edição", icon=ft.Icons.CANCEL, visible=False, style=ft.ButtonStyle(bgcolor=ft.Colors.GREY_500, color=ft.Colors.WHITE, shape=ft.RoundedRectangleBorder(radius=8), padding=15))

# Controle Principal de Abas
aba_estoque_geral = ft.Tabs(selected_index=0, animation_duration=300, expand=True) 

# =========================================================================
# LÓGICA DE NEGÓCIO
# =========================================================================

def buscar_estoque_geral_ui(filtro_texto=None):
    page = tabela_estoque_geral.page
    if not page and not tabela_estoque_geral.rows: pass 

    filtro = filtro_texto if filtro_texto is not None else txt_filtro_estoque_geral.value
    logging.info(f"Atualizando UI Estoque Geral. Filtro: {filtro}")
    
    tabela_estoque_geral.rows.clear()
    
    try:
        itens_estoque = database.get_estoque_geral(filtro)
        valor_total_global = 0.0
        itens_com_valor = []
        
        for item in itens_estoque:
            cod, desc, qtd, vlr_medio, data_entrada, vlr_catalogo = item
            qtd = qtd or 0.0
            vlr_medio = vlr_medio or 0.0 
            valor_total_item = qtd * vlr_medio
            valor_total_global += valor_total_item
            itens_com_valor.append((item, valor_total_item))

        kpi_total_valor_estoque_geral.value = f"Valor Total do Estoque: R$ {valor_total_global:,.2f}"
        
        is_light_mode = True
        if page: is_light_mode = (page.theme_mode == ft.ThemeMode.LIGHT)
            
        cor_R = ft.Colors.RED_50 if is_light_mode else ft.Colors.RED_900
        cor_Y = ft.Colors.AMBER_50 if is_light_mode else ft.Colors.AMBER_900
        cor_G = ft.Colors.GREEN_50 if is_light_mode else ft.Colors.GREEN_900
        
        if not itens_com_valor:
            tabela_estoque_geral.rows.append(ft.DataRow(cells=[ft.DataCell(content=ft.Text("Nenhum item encontrado.", text_align=ft.TextAlign.CENTER, color=ft.Colors.GREY_500), col_span=6)]))
        
        for item, valor_total_item in itens_com_valor:
            cod, desc, qtd, vlr_medio, data_entrada, vlr_catalogo = item
            vlr_medio_formatado = f"R$ {vlr_medio:,.2f}" if vlr_medio is not None else "R$ 0,00"
            qtd_atual = qtd or 0.0
            cor_linha = cor_R if qtd_atual <= 0 else (cor_Y if 0 < qtd_atual <= 50 else cor_G)
            
            tabela_estoque_geral.rows.append(ft.DataRow(
                cells=[
                    ft.DataCell(ft.Text(cod)),
                    ft.DataCell(ft.Text(desc)),
                    ft.DataCell(ft.Text(formatar_milhar_br(qtd), text_align=ft.TextAlign.RIGHT)),
                    ft.DataCell(ft.Text(vlr_medio_formatado, text_align=ft.TextAlign.RIGHT)),
                    ft.DataCell(ft.Text(f"R$ {valor_total_item:,.2f}", weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.RIGHT)),
                    ft.DataCell(ft.Text(data_entrada or "---"))
                ],
                color=cor_linha 
            ))
        
        # --- ATUALIZAÇÃO SEGURA DA UI ---
        # Só atualiza se o controle estiver anexado a uma página ativa
        if tabela_estoque_geral.page:
            tabela_estoque_geral.update()
            
        if kpi_total_valor_estoque_geral.page:
            kpi_total_valor_estoque_geral.update()
        
    except Exception as ex: logging.error(f"Erro busca estoque: {ex}", exc_info=True)

def buscar_historico_geral_ui():
    page = tabela_historico_geral.page
    if not page or aba_estoque_geral.selected_index != 1: return
    
    tabela_historico_geral.rows.clear()
    try:
        historico = database.get_historico_geral()
        if not historico:
            tabela_historico_geral.rows.append(ft.DataRow(cells=[ft.DataCell(content=ft.Text("Nenhuma movimentação manual registrada.", text_align=ft.TextAlign.CENTER, color=ft.Colors.GREY_500), col_span=7)]))
        
        is_light_mode = (page.theme_mode == ft.ThemeMode.LIGHT)
        cf_in = ft.Colors.GREEN_50 if is_light_mode else ft.Colors.GREEN_900
        ct_in = ft.Colors.GREEN_900 if is_light_mode else ft.Colors.GREEN_100
        cf_out = ft.Colors.RED_50 if is_light_mode else ft.Colors.RED_900
        ct_out = ft.Colors.RED_900 if is_light_mode else ft.Colors.RED_100
        
        for item in historico:
            data, nome, cod, tipo, qtd, qa, qd, obs, ur = item
            ur = ur if ur else "Sistema"
            cf, ct = (cf_in, ct_in) if "entrada" in tipo else (cf_out, ct_out)
            
            tabela_historico_geral.rows.append(ft.DataRow(
                cells=[
                    ft.DataCell(ft.Text(data, color=ct)),
                    ft.DataCell(ft.Text(nome, color=ct)),
                    ft.DataCell(ft.Text(cod, color=ct)),
                    ft.DataCell(ft.Text(tipo.replace("_", " ").capitalize(), color=ct, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(formatar_milhar_br(qtd), text_align=ft.TextAlign.RIGHT, color=ct)), 
                    ft.DataCell(ft.Text(obs or "---", color=ct)),
                    ft.DataCell(ft.Text(ur, color=ct, weight=ft.FontWeight.BOLD))
                ],
                color=cf 
            ))
        tabela_historico_geral.update()
    except Exception as ex: logging.error(f"Erro ao buscar histórico geral: {ex}")

def limpar_catalogo_form(e=None):
    page = txt_cad_cod_produto.page
    if not page: return
    try: page.app_state.id_item_catalogo_em_edicao = None
    except: pass
    
    txt_cad_cod_produto.value = ""; txt_cad_descricao.value = ""; txt_cad_ncm.value = ""; txt_cad_cfop.value = ""; txt_cad_valor_unit.value = ""
    txt_cad_cod_produto.read_only = False
    btn_salvar_item_catalogo.text = "Cadastrar Item"; btn_salvar_item_catalogo.icon = ft.Icons.ADD
    try: 
        if not (page.app_state.usuario_atual and page.app_state.usuario_atual.get('funcao') == 'Visualizador'):
            btn_salvar_item_catalogo.style = ft.ButtonStyle(bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE)
    except: pass
    btn_cancelar_edicao_catalogo.visible = False
    page.update(txt_cad_cod_produto, txt_cad_descricao, txt_cad_ncm, txt_cad_cfop, txt_cad_valor_unit, btn_salvar_item_catalogo, btn_cancelar_edicao_catalogo)

def buscar_catalogo_ui(page):
    if not tabela_catalogo_produtos.page: return
    tabela_catalogo_produtos.rows.clear()
    
    try: eh_visualizador = page.app_state.usuario_atual.get('funcao') == 'Visualizador'
    except: eh_visualizador = False
    
    try:
        catalogo = database.get_estoque_geral(txt_filtro_catalogo.value or None) 
        if not catalogo:
            tabela_catalogo_produtos.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text("Nenhum item encontrado no catálogo.", text_align=ft.TextAlign.CENTER, color=ft.Colors.GREY_500), col_span=4)]))
        
        for c in catalogo:
            cod, desc, _, _, _, v = c
            v = v or 0.0
            
            if eh_visualizador:
                conteudo_acoes = ft.Row([ft.Icon(ft.Icons.LOCK, color=ft.Colors.GREY_400, size=16), ft.Text("Somente Leitura", color=ft.Colors.GREY_400, size=12)])
            else:
                btn_edit = ft.IconButton(icon=ft.Icons.EDIT, icon_color=ft.Colors.ORANGE_700, on_click=lambda e, x=cod: on_edit_item_click(x, page), tooltip="Editar")
                btn_delete = ft.IconButton(icon=ft.Icons.DELETE_FOREVER, icon_color=ft.Colors.RED, on_click=lambda e, x=cod: on_delete_item_click(x, page), tooltip="Apagar")
                conteudo_acoes = ft.Row([btn_edit, btn_delete], spacing=0)
            
            tabela_catalogo_produtos.rows.append(ft.DataRow(cells=[
                ft.DataCell(ft.Text(cod)), ft.DataCell(ft.Text(desc)), ft.DataCell(ft.Text(f"R$ {v:,.2f}", text_align=ft.TextAlign.RIGHT)), ft.DataCell(conteudo_acoes), 
            ]))
        tabela_catalogo_produtos.update()
    except Exception as ex: logging.error(f"Erro ao buscar catálogo: {ex}")

def on_edit_item_click(cod, page):
    try:
        item = database.get_item_catalogo_details(cod)
        page.app_state.id_item_catalogo_em_edicao = cod
        txt_cad_cod_produto.value = item[0]; txt_cad_descricao.value = item[1]; txt_cad_ncm.value = item[2] or ""; txt_cad_cfop.value = item[3] or ""; txt_cad_valor_unit.value = str(item[4] or 0.0)
        txt_cad_cod_produto.read_only = True
        btn_salvar_item_catalogo.text = "Atualizar Item"; btn_salvar_item_catalogo.icon = ft.Icons.SAVE; btn_salvar_item_catalogo.style = ft.ButtonStyle(bgcolor=ft.Colors.ORANGE_700, color=ft.Colors.WHITE)
        btn_cancelar_edicao_catalogo.visible = True
        page.update(txt_cad_cod_produto, txt_cad_descricao, txt_cad_ncm, txt_cad_cfop, txt_cad_valor_unit, btn_salvar_item_catalogo, btn_cancelar_edicao_catalogo)
        txt_cad_descricao.focus()
    except Exception as ex: page.snack_bar = ft.SnackBar(ft.Text(f"Erro ao carregar edição: {ex}"), bgcolor=ft.Colors.RED); page.snack_bar.open = True; page.update()

def on_delete_item_click(cod, page):
    def do_delete(e):
        try:
            database.delete_item_catalogo(cod)
            page.snack_bar = ft.SnackBar(ft.Text(f"Item {cod} apagado!"), bgcolor=ft.Colors.GREEN)
            buscar_catalogo_ui(page) 
        except Exception as ex: page.snack_bar = ft.SnackBar(ft.Text(f"Erro ao apagar: {ex}"), bgcolor=ft.Colors.RED)
        page.close_dialog(); page.snack_bar.open = True; page.update()

    dlg = ft.AlertDialog(modal=True, title=ft.Text("Confirmar Exclusão"), content=ft.Text(f"Tem certeza que deseja apagar o item {cod}?"), actions=[ft.TextButton("Cancelar", on_click=page.close_dialog), ft.FilledButton("Apagar", on_click=do_delete, style=ft.ButtonStyle(bgcolor=ft.Colors.RED))])
    page.overlay.append(dlg); dlg.open = True; page.update()

def buscar_produto_movimentacao_ui(e):
    cod = e.control.value.strip()
    if not cod: info_mov_produto.visible = False; e.control.page.update(info_mov_produto); return
    try:
        p = database.get_produto_catalogo(cod)
        if p:
            info_mov_produto.value = p[0]; info_mov_produto.color = ft.Colors.GREEN_700; info_mov_produto.visible = True
            txt_mov_quantidade.focus()
        else:
            info_mov_produto.value = "Produto não encontrado!"; info_mov_produto.color = ft.Colors.RED_700; info_mov_produto.visible = True
        e.control.page.update(info_mov_produto)
    except: pass

def importar_ajuste_inventario(e: FilePickerResultEvent, page: ft.Page, app_state, file_picker_erro_imp):
    if app_state.usuario_atual and app_state.usuario_atual.get('funcao') == 'Visualizador':
        page.snack_bar = ft.SnackBar(ft.Text("Sem permissão."), bgcolor=ft.Colors.RED); page.snack_bar.open = True; page.update(); return
    if not e.files: return
    if not txt_inventario_obs.value:
        dlg = ft.AlertDialog(title=ft.Text("Atenção"), content=ft.Text("O campo 'Observação' é obrigatório para realizar a importação."), actions=[ft.TextButton("OK", on_click=lambda e: page.close_dialog(e))])
        page.overlay.append(dlg); dlg.open = True; page.update(); return

    page.splash = ft.ProgressBar(); page.update()
    try:
        df = pd.read_excel(e.files[0].path); df.columns = [c.upper().strip() for c in df.columns]
        if not {'SAP', 'QUANTIDADE'}.issubset(df.columns):
            page.splash = None; page.snack_bar = ft.SnackBar(ft.Text("Erro: O Excel deve ter as colunas 'SAP' e 'QUANTIDADE'."), bgcolor=ft.Colors.RED); page.snack_bar.open = True; page.update(); return

        ajustes_para_importar = []
        for index, row in df.iterrows():
            sap_val = str(row['SAP']).strip().replace(".0", "")
            try: qtd_val = float(row['QUANTIDADE'])
            except: continue 
            ajustes_para_importar.append( (sap_val, qtd_val, f"Linha {index + 2}") )
        
        user_log = app_state.usuario_atual['nome'] if app_state.usuario_atual else "Sistema"
        sucessos, lista_erros = database.importar_ajustes_batch(ajustes_para_importar, txt_inventario_obs.value, usuario_log=user_log)
        page.splash = None; app_state.ultimos_erros_importacao = lista_erros
        
        if lista_erros:
            msg_erro = "\n".join(lista_erros[:20])
            if len(lista_erros) > 20: msg_erro += f"\n... e mais {len(lista_erros)-20} erros não listados."
            dlg_erro = ft.AlertDialog(
                title=ft.Row([ft.Icon(ft.Icons.WARNING, color="orange"), ft.Text("Relatório de Importação")]),
                content=ft.Container(content=ft.Column([ft.Text(f"✅ Sucessos: {sucessos}", color="green", weight="bold"), ft.Text(f"❌ Falhas: {len(lista_erros)}", color="red", weight="bold"), ft.Divider(), ft.Text("Detalhes dos erros:", weight="bold"), ft.Text(msg_erro, size=12, font_family="monospace", color="black")], scroll=ft.ScrollMode.AUTO), height=300, width=500, bgcolor=ft.Colors.RED_50, padding=10, border_radius=5, border=ft.border.all(1, ft.Colors.RED_200)),
                actions=[ft.ElevatedButton("Baixar Relatório de Erros", icon=ft.Icons.DOWNLOAD, bgcolor="red", color="white", on_click=lambda _: file_picker_erro_imp.save_file(file_name="erros_importacao.xlsx")), ft.TextButton("Fechar", on_click=lambda e: page.close_dialog(e))], actions_alignment=ft.MainAxisAlignment.END
            )
            page.overlay.append(dlg_erro); dlg_erro.open = True; page.update()
        else:
            page.snack_bar = ft.SnackBar(ft.Text(f"Sucesso! {sucessos} itens importados e ajustados."), bgcolor="green"); page.snack_bar.open = True; page.update()
        
        txt_inventario_obs.value = ""; buscar_estoque_geral_ui(None); buscar_historico_geral_ui(); page.update()
    except Exception as ex:
        page.splash = None; logging.error(f"Erro importação: {ex}"); page.snack_bar = ft.SnackBar(ft.Text(f"Erro crítico ao ler arquivo: {ex}"), bgcolor=ft.Colors.RED); page.snack_bar.open = True; page.update()


# =========================================================================
# BUILD PRINCIPAL DA ABA
# =========================================================================

def build(page: ft.Page, app_state, file_picker_catalogo, file_picker_ajuste_inventario, file_picker_export_estoque_geral, file_picker_erro_imp):
    
    page.app_state = app_state
    
    # --- [CORREÇÃO] CONFIGURAÇÃO DO ON_RESULT PARA EXPORTAÇÃO ---
    file_picker_export_estoque_geral.on_result = lambda e: exportar_estoque_geral_excel(e, page)
    # ------------------------------------------------------------

    eh_visualizador = False
    try: 
        if app_state.usuario_atual and app_state.usuario_atual.get('funcao') == 'Visualizador':
            eh_visualizador = True
    except: pass
    
    cor_acao = ft.Colors.GREY_400 if eh_visualizador else ft.Colors.GREEN_700
    cor_saida = ft.Colors.GREY_400 if eh_visualizador else ft.Colors.RED_700
    cor_imp = ft.Colors.GREY_400 if eh_visualizador else ft.Colors.ORANGE_700
    cor_cat = ft.Colors.GREY_400 if eh_visualizador else ft.Colors.BLUE_700

    txt_filtro_estoque_geral.on_change = lambda e: buscar_estoque_geral_ui(e.control.value)
    txt_mov_cod_produto.on_change = buscar_produto_movimentacao_ui
    txt_filtro_catalogo.on_change = lambda e: buscar_catalogo_ui(page)

    def mov_click(e, tm):
        if eh_visualizador:
            page.snack_bar = ft.SnackBar(ft.Text("Acesso Negado."), bgcolor=ft.Colors.RED); page.snack_bar.open = True; page.update(); return
        c, q, o = txt_mov_cod_produto.value.strip(), txt_mov_quantidade.value, txt_mov_observacao.value
        if not c or not q: return
        try:
            u = app_state.usuario_atual['nome'] if app_state.usuario_atual else "Sistema"
            with sqlite3.connect(database.DB_NAME) as con: database.movimentar_estoque_geral(con.cursor(), c, float(q), tm, o, usuario_log=u)
            page.snack_bar = ft.SnackBar(ft.Text("Movimentação realizada com Sucesso!"), bgcolor="green"); txt_mov_cod_produto.value = ""; txt_mov_quantidade.value = ""; info_mov_produto.visible = False; buscar_estoque_geral_ui(); buscar_historico_geral_ui()
        except Exception as ex: page.snack_bar = ft.SnackBar(ft.Text(f"Erro: {ex}"), bgcolor="red")
        page.snack_bar.open = True; page.update()

    def save_cat_click(e):
        if eh_visualizador:
            page.snack_bar = ft.SnackBar(ft.Text("Acesso Negado."), bgcolor=ft.Colors.RED); page.snack_bar.open = True; page.update(); return
        c, d = txt_cad_cod_produto.value.strip(), txt_cad_descricao.value
        if not c or not d: return
        try:
            v = float(txt_cad_valor_unit.value or 0); u = app_state.usuario_atual['nome'] if app_state.usuario_atual else "Sistema"
            if app_state.id_item_catalogo_em_edicao:
                if c != app_state.id_item_catalogo_em_edicao: raise Exception("Código alterado incorretamente.")
                database.update_item_catalogo(c, d, txt_cad_ncm.value, txt_cad_cfop.value, v); msg = "Item atualizado!"
            else:
                database.cadastrar_item_catalogo(c, d, txt_cad_ncm.value, txt_cad_cfop.value, v, usuario_log=u); msg = "Item cadastrado!"
            page.snack_bar = ft.SnackBar(ft.Text(msg), bgcolor="green"); limpar_catalogo_form(); buscar_catalogo_ui(page)
        except Exception as ex: page.snack_bar = ft.SnackBar(ft.Text(f"Erro: {ex}"), bgcolor="red")
        page.snack_bar.open = True; page.update()

    btn_ent = ft.FilledButton("Entrada (+)", icon=ft.Icons.ARROW_CIRCLE_UP, disabled=eh_visualizador, style=ft.ButtonStyle(bgcolor=cor_acao, color=ft.Colors.WHITE), on_click=lambda e: mov_click(e, "entrada_manual"))
    btn_sai = ft.FilledButton("Saída (-)", icon=ft.Icons.ARROW_CIRCLE_DOWN, disabled=eh_visualizador, style=ft.ButtonStyle(bgcolor=cor_saida, color=ft.Colors.WHITE), on_click=lambda e: mov_click(e, "saida_manual"))
    btn_imp_ajuste = ft.ElevatedButton("Importar Ajuste", icon=ft.Icons.UPLOAD_FILE, disabled=eh_visualizador, on_click=lambda _: file_picker_ajuste_inventario.pick_files(allow_multiple=False, allowed_extensions=["xlsx"]), style=ft.ButtonStyle(bgcolor=cor_imp, color=ft.Colors.WHITE))
    
    btn_salvar_item_catalogo.on_click = save_cat_click; btn_salvar_item_catalogo.disabled = eh_visualizador
    if eh_visualizador: btn_salvar_item_catalogo.style.bgcolor = ft.Colors.GREY_400
    btn_cancelar_edicao_catalogo.on_click = lambda e: limpar_catalogo_form()
    
    btn_imp_cat = ft.ElevatedButton("Importar Catálogo", icon=ft.Icons.UPLOAD_FILE, disabled=eh_visualizador, on_click=lambda _: file_picker_catalogo.pick_files(allow_multiple=False, allowed_extensions=["xlsx"]), style=ft.ButtonStyle(bgcolor=cor_acao, color=ft.Colors.WHITE))
    
    # --- [CORREÇÃO] BOTÃO AGORA SÓ CHAMA O SAVE_FILE ---
    btn_exp = ft.ElevatedButton(
        "Exportar Excel", 
        icon=ft.Icons.DOWNLOAD, 
        on_click=lambda _: file_picker_export_estoque_geral.save_file(file_name="Relatorio_Estoque_Geral.xlsx"), 
        style=ft.ButtonStyle(bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE)
    )

    app_state.refresh_funcs['estoque_geral_buscar'] = lambda: buscar_estoque_geral_ui(txt_filtro_estoque_geral.value)
    app_state.refresh_funcs['estoque_geral_on_sub_tab_change'] = lambda: on_estoque_geral_tab_change_ui()
    app_state.refresh_funcs['limpar_catalogo_form'] = limpar_catalogo_form

    def on_estoque_geral_tab_change_ui():
        if aba_estoque_geral.selected_index == 0: buscar_estoque_geral_ui(txt_filtro_estoque_geral.value)
        elif aba_estoque_geral.selected_index == 1: buscar_historico_geral_ui()
        elif aba_estoque_geral.selected_index == 2: buscar_catalogo_ui(page)

    is_light = (page.theme_mode == ft.ThemeMode.LIGHT)
    card_bg = ft.Colors.BLUE_GREY_50 if is_light else ft.Colors.BLUE_GREY_900
    card_fg = ft.Colors.BLACK if is_light else ft.Colors.WHITE

    # --- LAYOUT DAS SUB-ABAS ---
    
    dash = ft.Column([
        ft.Text("Visão de Estoque Geral", style=ft.TextThemeStyle.HEADLINE_MEDIUM),
        ft.Card(content=ft.Container(padding=15, content=ft.Column([
            ft.Row([txt_filtro_estoque_geral]),
            ft.Row([btn_exp, kpi_total_valor_estoque_geral], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Container(content=tabela_estoque_geral, border=ft.border.all(1, ft.Colors.GREY_300), border_radius=5, expand=True)
        ])))
    ], scroll=ft.ScrollMode.ADAPTIVE)
    
    card_ajuste = ft.Card(content=ft.Container(padding=15, bgcolor=card_bg, border_radius=10, content=ft.Column([
        ft.Text("Ajuste em Massa (Excel)", style=ft.TextThemeStyle.HEADLINE_SMALL, color=card_fg),
        ft.Text("Importe um arquivo Excel com colunas: SAP e QUANTIDADE.", color=card_fg),
        ft.Row([ft.Icon(ft.Icons.ADD_CIRCLE, color=ft.Colors.GREEN), ft.Text("Positivo para Entrada (Ex: 10)", color=ft.Colors.GREEN, weight="bold"), ft.Container(width=20), ft.Icon(ft.Icons.REMOVE_CIRCLE, color=ft.Colors.RED), ft.Text("Negativo para Saída (Ex: -5)", color=ft.Colors.RED, weight="bold")]),
        txt_inventario_obs, ft.Row([btn_imp_ajuste], alignment=ft.MainAxisAlignment.END)
    ])))

    mov = ft.Column([
        ft.Text("Movimentação Manual", style=ft.TextThemeStyle.HEADLINE_MEDIUM),
        ft.Card(content=ft.Container(padding=15, content=ft.Column([
            ft.Text("Registro Unitário", style=ft.TextThemeStyle.HEADLINE_SMALL),
            ft.Row([txt_mov_cod_produto, txt_mov_quantidade]),
            info_mov_produto, txt_mov_observacao,
            ft.Row([btn_sai, btn_ent], alignment=ft.MainAxisAlignment.END)
        ]))),
        card_ajuste,
        ft.Text("Histórico", style="headlineSmall"),
        ft.Container(content=tabela_historico_geral, border=ft.border.all(1, "grey"), border_radius=5, expand=True)
    ], scroll=ft.ScrollMode.ADAPTIVE)
    
    cat = ft.Column([
        ft.Text("Catálogo", style="headlineMedium"),
        ft.Card(content=ft.Container(padding=15, content=ft.Column([
            ft.Text("Cadastro", style="headlineSmall"),
            ft.Row([txt_cad_cod_produto, txt_cad_descricao]),
            ft.Row([txt_cad_ncm, txt_cad_cfop, txt_cad_valor_unit]),
            ft.Row([btn_imp_cat, btn_cancelar_edicao_catalogo, btn_salvar_item_catalogo], alignment=ft.MainAxisAlignment.END)
        ]))),
        txt_filtro_catalogo,
        ft.Container(content=tabela_catalogo_produtos, border=ft.border.all(1, "grey"), border_radius=5, expand=True)
    ], scroll=ft.ScrollMode.ADAPTIVE)

    aba_estoque_geral.tabs = [
        ft.Tab("Estoque Geral", icon=ft.Icons.DASHBOARD, content=dash),
        ft.Tab("Movimentação", icon=ft.Icons.SWAP_HORIZ, content=mov),
        ft.Tab("Catálogo", icon=ft.Icons.EDIT_DOCUMENT, content=cat)
    ]
    
    aba_estoque_geral.on_change = lambda e: on_estoque_geral_tab_change_ui()
    
    buscar_estoque_geral_ui()
    
    return aba_estoque_geral

def exportar_estoque_geral_excel(e, page):
    if not e.path: return
    try: 
        df = database.get_estoque_geral_for_export(txt_filtro_estoque_geral.value)
        with pd.ExcelWriter(e.path) as w: df.to_excel(w, index=False)
        page.snack_bar = ft.SnackBar(ft.Text("Salvo!"), bgcolor="green"); page.snack_bar.open = True; page.update()
    except Exception as ex:
        page.snack_bar = ft.SnackBar(ft.Text(f"Erro: {ex}"), bgcolor="red"); page.snack_bar.open = True; page.update()

def importar_catalogo_excel(e, page, app_state):
    # Função simplificada de chamada (lógica real no database)
    pass