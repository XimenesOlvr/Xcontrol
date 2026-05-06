# /SysCabo/themes.py
# VERSÃO FINAL ENTERPRISE (V21.1)
# - Definição de cores institucionais (Vermelho/Azul).
# - Ajustes para contraste em modo escuro.

import flet as ft

class ModernDarkTheme:
    """
    Tema Escuro Moderno: 
    Visual 'Tech' sofisticado com tons de Slate/Navy.
    """
    PAGE_GRADIENT = ft.LinearGradient(
        begin=ft.alignment.top_left,
        end=ft.alignment.bottom_right,
        colors=[
            "#1e3a8a",  # Azul Real Escuro
            "#1e293b",  # Cinza Azulado
            "#0f172a"   # Azul Quase Preto
        ],
    )

    CARD_GRADIENT = ft.LinearGradient(
        begin=ft.alignment.top_center,
        end=ft.alignment.bottom_center,
        colors=["#334155", "#1e293b"]
    )

    PRIMARY_COLOR = ft.Colors.BLUE_500
    SECONDARY_COLOR = ft.Colors.GREY_600
    ACCENT_COLOR = ft.Colors.CYAN_400
    
    TEXT_COLOR = ft.Colors.WHITE
    TEXT_MUTED = ft.Colors.GREY_400

    APPBAR_BG = "#1e293b"                   
    
    BORDER_COLOR = ft.Colors.WHITE10        
    SHADOW = ft.BoxShadow(                  
        spread_radius=1,
        blur_radius=15,
        color=ft.Colors.with_opacity(0.3, ft.Colors.BLACK),
        offset=ft.Offset(0, 4),
    )


class ModernLightTheme:
    """
    Tema Claro Enterprise: 
    Fundo: Gradiente Cinza Gelo -> Azul Aço Suave.
    """
    PAGE_GRADIENT = ft.LinearGradient(
        begin=ft.alignment.top_left,     
        end=ft.alignment.bottom_right,   
        colors=[
            "#f8fafc",  # 1. Slate 50 (Cinza Gelo)
            "#e2e8f0",  # 2. Slate 200
            "#bfdbfe"   # 3. Blue 200 (Azul suave)
        ],
        stops=[0.0, 0.6, 1.0] 
    )

    CARD_GRADIENT = ft.LinearGradient(
        begin=ft.alignment.top_left,
        end=ft.alignment.bottom_right,
        colors=["#ffffff", "#ffffff"] 
    )

    # Cores de Ação (Marca)
    PRIMARY_COLOR = ft.Colors.RED_700       
    SECONDARY_COLOR = ft.Colors.BLUE_900    
    ACCENT_COLOR = ft.Colors.RED_600        
    
    TEXT_COLOR = ft.Colors.GREY_900         
    TEXT_MUTED = ft.Colors.GREY_700         

    APPBAR_BG = ft.Colors.RED_700           
    
    BORDER_COLOR = ft.Colors.GREY_300
    SHADOW = ft.BoxShadow(
        spread_radius=1,
        blur_radius=10,
        color=ft.Colors.with_opacity(0.1, ft.Colors.BLACK),
        offset=ft.Offset(0, 4),
    )