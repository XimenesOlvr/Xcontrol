# /SysCabo/ui_components/tab_kpi.py
# VERSÃO V23.1 - CORREÇÃO DE BUG (TEXT UPPERCASE) E COL_SPAN
# - Removido argumento inválido 'uppercase' do ft.Text.
# - Removido col_span inexistente do Flet.
# - Design alinhado com a nova aba Admin.

import flet as ft
import pandas as pd
from flet import FilePickerResultEvent
import logging
import os
from datetime import datetime

import database

# Funções Auxiliares de Formatação
def formatar_milhar_br(q):
    if q is None: q = 0.0
    try:
        val_int = int(round(float(q)))
        return f"{val_int:,}".replace(",", ".")
    except: return str(q)

# --- Controles de KPI (Globais) ---
txt_kpi_total_metros = ft.Text("...", size=26, weight=ft.FontWeight.W_800)
txt_kpi_caixas_estoque = ft.Text("...", size=26, weight=ft.FontWeight.W_800)
txt_kpi_caixas_tecnicos = ft.Text("...", size=26, weight=ft.FontWeight.W_800)
txt_kpi_metros_descartados = ft.Text("...", size=26, weight=ft.FontWeight.W_800)

# KPIs de Alerta
txt_kpi_itens_abaixo_minimo = ft.Text("...", size=26, weight=ft.FontWeight.W_800)
txt_kpi_movimentacoes_hoje = ft.Text("...", size=26, weight=ft.FontWeight.W_800)

tabela_estoque_sap = ft.DataTable(
    columns=[
        ft.DataColumn(ft.Text("SAP", weight="bold")),
        ft.DataColumn(ft.Text("Descrição", weight="bold")),
        ft.DataColumn(ft.Text("Qtd Caixas", weight="bold"), numeric=True),
        ft.DataColumn(ft.Text("Est. Mínimo", weight="bold"), numeric=True),
        ft.DataColumn(ft.Text("Total Metros", weight="bold"), numeric=True),
        ft.DataColumn(ft.Text("Status", weight="bold")), # Nova coluna visual
    ],
    rows=[],
    expand=True,
    heading_row_height=40,
    data_row_min_height=50,
    column_spacing=20,
    border=ft.border.all(1, ft.Colors.GREY_200),
    border_radius=10
)

def build(page: ft.Page, app_state, file_picker_export_kpi: ft.FilePicker):
    page.app_state = app_state
    
    # --- Estilos de Tema ---
    is_dark = page.theme_mode == ft.ThemeMode.DARK
    
    col_bg_card = ft.Colors.GREY_900 if is_dark else ft.Colors.WHITE
    col_text_main = ft.Colors.WHITE if is_dark else ft.Colors.BLUE_GREY_900
    col_text_sub = ft.Colors.GREY_400 if is_dark else ft.Colors.GREY_600
    
    # Atualiza cor do cabeçalho da tabela
    tabela_estoque_sap.heading_row_color = ft.Colors.BLUE_900 if is_dark else ft.Colors.BLUE_50

    def create_modern_kpi_card(titulo, valor_widget, icon, base_color, subtitle=""):
        """Cria um card moderno com ícone destacado e sombra suave."""
        return ft.Container(
            padding=20,
            bgcolor=col_bg_card,
            border_radius=15,
            shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.with_opacity(0.1, ft.Colors.BLACK)),
            border=ft.border.all(1, ft.Colors.with_opacity(0.1, base_color)),
            content=ft.Row([
                ft.Container(
                    padding=15,
                    bgcolor=ft.Colors.with_opacity(0.1, base_color),
                    border_radius=12,
                    content=ft.Icon(icon, color=base_color, size=30)
                ),
                ft.Column([
                    # CORREÇÃO AQUI: titulo.upper() em vez de uppercase=True
                    ft.Text(titulo.upper(), size=12, color=col_text_sub, weight=ft.FontWeight.W_600),
                    valor_widget,
                    ft.Text(subtitle, size=11, color=base_color, italic=True) if subtitle else ft.Container()
                ], spacing=0, alignment=ft.MainAxisAlignment.CENTER)
            ], alignment=ft.MainAxisAlignment.START, vertical_alignment=ft.CrossAxisAlignment.CENTER)
        )

    # --- Montagem dos Cards ---
    # Usando cores semânticas (Verde=Bom, Laranja=Atenção, Vermelho=Crítico, Azul=Info)
    
    # Linha 1: Operacional Crítico
    card_minimo = create_modern_kpi_card("Estoque Crítico", txt_kpi_itens_abaixo_minimo, ft.Icons.WARNING_ROUNDED, ft.Colors.RED_600, "Itens abaixo do mínimo")
    card_movs = create_modern_kpi_card("Atividade Hoje", txt_kpi_movimentacoes_hoje, ft.Icons.SWAP_HORIZ_ROUNDED, ft.Colors.BLUE_600, "Entradas e Saídas")
    card_descarte = create_modern_kpi_card("Descarte (Mês)", txt_kpi_metros_descartados, ft.Icons.DELETE_SWEEP_ROUNDED, ft.Colors.ORANGE_600, "Metros baixados")
    
    # Linha 2: Visão Geral Estoque
    card_metros = create_modern_kpi_card("Total Metros", txt_kpi_total_metros, ft.Icons.LINEAR_SCALE, ft.Colors.TEAL_600)
    card_cx_est = create_modern_kpi_card("Caixas no Galpão", txt_kpi_caixas_estoque, ft.Icons.INVENTORY_2_ROUNDED, ft.Colors.GREEN_700)
    card_cx_tec = create_modern_kpi_card("Caixas na Rua", txt_kpi_caixas_tecnicos, ft.Icons.ENGINEERING_ROUNDED, ft.Colors.PURPLE_600)

    def atualizar_kpis_ui():
        logging.info("Atualizando Dashboard KPI...")
        try:
            kpi_data = database.get_kpi_data()

            # Atualiza textos
            txt_kpi_total_metros.value = f"{formatar_milhar_br(kpi_data['total_metros'])} m"
            txt_kpi_caixas_estoque.value = formatar_milhar_br(kpi_data['caixas_estoque'])
            txt_kpi_caixas_tecnicos.value = formatar_milhar_br(kpi_data['caixas_tecnicos'])
            txt_kpi_metros_descartados.value = f"{formatar_milhar_br(kpi_data['metros_descartados_mes'])} m"
            txt_kpi_movimentacoes_hoje.value = formatar_milhar_br(kpi_data['movimentacoes_hoje'])
            
            itens_abaixo = kpi_data['itens_abaixo_minimo']
            txt_kpi_itens_abaixo_minimo.value = str(itens_abaixo)
            
            # Cor condicional do texto de alerta
            txt_kpi_itens_abaixo_minimo.color = ft.Colors.RED_600 if itens_abaixo > 0 else ft.Colors.GREEN_600

            # Atualiza Tabela
            tabela_estoque_sap.rows.clear()
            df = kpi_data['estoque_por_sap_df']
            
            if not df.empty:
                for index, row in df.iterrows():
                    qtd = row['qtd_caixas']
                    minimo = row['min_stock']
                    
                    # Definição de Status Visual
                    if qtd == 0:
                        status_icon = ft.Icon(ft.Icons.CANCEL, color=ft.Colors.RED, size=20)
                        status_text = "ZERADO"
                        cor_texto = ft.Colors.RED
                    elif qtd < minimo:
                        status_icon = ft.Icon(ft.Icons.WARNING, color=ft.Colors.ORANGE, size=20)
                        status_text = "BAIXO"
                        cor_texto = ft.Colors.ORANGE
                    else:
                        status_icon = ft.Icon(ft.Icons.CHECK_CIRCLE, color=ft.Colors.GREEN, size=20)
                        status_text = "OK"
                        cor_texto = ft.Colors.GREEN

                    status_cell = ft.Row([status_icon, ft.Text(status_text, color=cor_texto, weight="bold", size=12)], spacing=5)

                    tabela_estoque_sap.rows.append(
                        ft.DataRow(
                            cells=[
                                ft.DataCell(ft.Text(str(row['sap']), weight="bold")),
                                ft.DataCell(ft.Text(row['tipo_cabo'], size=13)),
                                ft.DataCell(ft.Text(formatar_milhar_br(qtd), text_align=ft.TextAlign.RIGHT, size=14)),
                                ft.DataCell(ft.Text(formatar_milhar_br(minimo), text_align=ft.TextAlign.RIGHT, color=ft.Colors.GREY_500)),
                                ft.DataCell(ft.Text(f"{formatar_milhar_br(row['total_metros'])} m", text_align=ft.TextAlign.RIGHT)),
                                ft.DataCell(status_cell)
                            ]
                        )
                    )
            else:
                # CORREÇÃO: Remoção do col_span e adição de células vazias
                tabela_estoque_sap.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text("Sem dados de estoque."))] + [ft.DataCell(ft.Text("")) for _ in range(5)]))
            
            if page: page.update()

        except Exception as ex:
            logging.error(f"Erro ao atualizar KPIs: {ex}", exc_info=True)

    app_state.refresh_funcs['kpi'] = atualizar_kpis_ui
    
    btn_exportar_relatorio = ft.ElevatedButton(
        "Baixar Relatório Excel",
        icon=ft.Icons.DOWNLOAD,
        on_click=lambda _: file_picker_export_kpi.save_file(
            dialog_title="Salvar Relatório Excel",
            file_name=f"relatorio_kpi_{datetime.now().strftime('%Y%m%d')}.xlsx",
            allowed_extensions=["xlsx"]
        ),
        style=ft.ButtonStyle(
            bgcolor=ft.Colors.GREEN_700, 
            color=ft.Colors.WHITE,
            shape=ft.RoundedRectangleBorder(radius=8),
            elevation=2
        )
    )

    # --- Layout Principal ---
    return ft.Container(
        padding=10,
        content=ft.Column(
            scroll=ft.ScrollMode.ADAPTIVE,
            spacing=20,
            controls=[
                # Título com Saudação
                ft.Container(
                    content=ft.Row([
                        ft.Icon(ft.Icons.DASHBOARD_CUSTOMIZE, size=28, color=col_text_main),
                        ft.Column([
                            ft.Text("Visão Geral da Operação", style=ft.TextThemeStyle.HEADLINE_SMALL, weight="bold", color=col_text_main),
                            ft.Text("Monitoramento em tempo real do estoque de cabos.", size=14, color=col_text_sub)
                        ], spacing=2)
                    ]),
                    padding=ft.padding.only(bottom=10)
                ),
                
                # Grid de Cards (Responsivo)
                ft.ResponsiveRow([
                    ft.Column([card_minimo], col={"xs": 12, "md": 4}),
                    ft.Column([card_movs], col={"xs": 12, "md": 4}),
                    ft.Column([card_descarte], col={"xs": 12, "md": 4}),
                ], spacing=20),
                
                ft.ResponsiveRow([
                    ft.Column([card_metros], col={"xs": 12, "md": 4}),
                    ft.Column([card_cx_est], col={"xs": 12, "md": 4}),
                    ft.Column([card_cx_tec], col={"xs": 12, "md": 4}),
                ], spacing=20),

                # Seção da Tabela
                ft.Container(height=20), # Espaçamento
                ft.Row([
                    ft.Text("Detalhamento por Tipo (SAP)", size=18, weight="bold", color=col_text_main),
                    btn_exportar_relatorio
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                
                ft.Container(
                    content=tabela_estoque_sap,
                    bgcolor=col_bg_card,
                    border_radius=10,
                    padding=5,
                    shadow=ft.BoxShadow(blur_radius=5, color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK))
                )
            ]
        )
    )

def salvar_relatorio_excel(e: FilePickerResultEvent, page: ft.Page):
    if not e.path: return

    try:
        df_cabos, df_tecnicos, df_ajustes = database.get_dataframes_for_export()
        with pd.ExcelWriter(e.path) as writer:
            df_cabos.to_excel(writer, sheet_name="Estoque_Cabos", index=False)
            df_tecnicos.to_excel(writer, sheet_name="Tecnicos", index=False)
            df_ajustes.to_excel(writer, sheet_name="Ajustes_Manuais", index=False)

        app_state = page.app_state
        usuario_logado = app_state.usuario_atual['nome'] if hasattr(app_state, 'usuario_atual') and app_state.usuario_atual else "Sistema"
        
        database.registrar_log_seguranca(
            usuario=usuario_logado,
            acao="EXPORT_KPI",
            detalhes=f"Exportou relatório geral de estoque para: {os.path.basename(e.path)}"
        )

        page.snack_bar = ft.SnackBar(ft.Text(f"Relatório salvo com sucesso!"), bgcolor=ft.Colors.GREEN_500)

    except Exception as ex:
        if isinstance(ex, PermissionError):
            page.snack_bar = ft.SnackBar(ft.Text(f"Erro: Arquivo aberto. Feche o Excel e tente novamente."), bgcolor=ft.Colors.RED_500)
        else:
            page.snack_bar = ft.SnackBar(ft.Text(f"Erro ao salvar: {ex}"), bgcolor=ft.Colors.RED_500)
            logging.error(f"Erro export KPI: {ex}")

    page.snack_bar.open = True
    page.update()