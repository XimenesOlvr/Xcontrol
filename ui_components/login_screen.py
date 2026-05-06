# /SysCabo/ui_components/login_screen.py
# VERSÃO V22.2 - CORREÇÃO DE FEEDBACK (MUDANÇA PARA POPUP/DIALOG)
# - Substituída SnackBar por AlertDialog para garantir visibilidade.
# - Avisos de "Conta Criada" e "Senha Incorreta" agora aparecem no centro da tela.

import flet as ft
import database
from datetime import datetime

class LoginScreen(ft.Container):
    def __init__(self, page: ft.Page, on_login_success):
        super().__init__()
        self.page = page
        self.on_login_success = on_login_success
        self.expand = True
        self.alignment = ft.alignment.center
        self.padding = 20
        
        # --- ANIMAÇÃO DE ENTRADA ---
        self.opacity = 0
        self.offset = ft.Offset(0, 0.05)
        self.animate_opacity = 800  
        self.animate_offset = ft.Animation(800, ft.AnimationCurve.DECELERATE)

        # --- ESTILOS ---
        self.input_style = {
            "border": ft.InputBorder.OUTLINE,
            "border_radius": 8,
            "content_padding": 18,
            "text_size": 15,
            "bgcolor": ft.Colors.GREY_50,
            "border_color": ft.Colors.GREY_300,
            "focused_border_color": ft.Colors.BLUE_900, 
            "focused_border_width": 1.5,
            "label_style": ft.TextStyle(color=ft.Colors.GREY_600, size=14)
        }

        # --- LADO ESQUERDO (Gradiente) ---
        self.brand_column = ft.Container(
            expand=True,
            gradient=ft.LinearGradient(
                begin=ft.alignment.top_left,
                end=ft.alignment.bottom_right,
                colors=["#b91c1c", "#1e3a8a"], 
            ),
            border_radius=ft.border_radius.only(top_left=16, bottom_left=16),
            padding=40,
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=25, 
                controls=[
                    ft.Container(
                        padding=25,
                        bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.WHITE), 
                        border_radius=20,
                        border=ft.border.all(1, ft.Colors.with_opacity(0.3, ft.Colors.WHITE)), 
                        content=ft.Icon(ft.Icons.ANALYTICS, size=60, color=ft.Colors.WHITE),
                    ),
                    ft.Column(
                        spacing=5,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text("xControl", size=36, weight=ft.FontWeight.W_900, color=ft.Colors.WHITE),
                            ft.Text(
                                "Controle de Ativos", 
                                size=12,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.WHITE70,
                                text_align=ft.TextAlign.CENTER
                            ),
                        ]
                    ),
                    ft.Container(height=30), 
                    ft.Container(
                        padding=10,
                        border=ft.border.all(1, ft.Colors.WHITE24),
                        border_radius=50, 
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.CENTER,
                            width=220,
                            controls=[
                                ft.Icon(ft.Icons.LOCK, color=ft.Colors.GREEN_400, size=14),
                                ft.Text("Ambiente Seguro", color=ft.Colors.WHITE, size=11, weight=ft.FontWeight.W_500)
                            ]
                        )
                    )
                ]
            )
        )

        # --- LADO DIREITO (Formulário) ---
        self.txt_user = ft.TextField(label="Usuário", prefix_icon=ft.Icons.PERSON_OUTLINE, **self.input_style)
        self.txt_pass = ft.TextField(label="Senha", password=True, can_reveal_password=True, prefix_icon=ft.Icons.LOCK_OUTLINE, on_submit=self._login_click, **self.input_style)
        
        self.btn_entrar = ft.ElevatedButton(
            "ACESSAR CONTA", 
            height=50,
            width=300,
            on_click=self._login_click, 
            style=ft.ButtonStyle(
                bgcolor=ft.Colors.BLUE_900, 
                color=ft.Colors.WHITE,
                shape=ft.RoundedRectangleBorder(radius=8),
                elevation=0, 
                overlay_color=ft.Colors.BLUE_800
            )
        )
        self.btn_criar_conta_link = ft.TextButton("Criar nova conta", on_click=self._toggle_mode, style=ft.ButtonStyle(color=ft.Colors.GREY_600))

        # Cadastro (Datas em BR)
        self.txt_reg_nome = ft.TextField(label="Nome", prefix_icon=ft.Icons.BADGE_OUTLINED, expand=True, **self.input_style)
        self.txt_reg_user = ft.TextField(label="Usuário", prefix_icon=ft.Icons.PERSON_ADD_ALT, expand=True, **self.input_style)
        self.txt_reg_pass = ft.TextField(label="Senha", password=True, prefix_icon=ft.Icons.VPN_KEY_OUTLINED, expand=True, **self.input_style)
        self.txt_reg_email = ft.TextField(label="Email", prefix_icon=ft.Icons.EMAIL_OUTLINED, expand=True, **self.input_style)
        self.txt_reg_nasc = ft.TextField(label="Nasc. (DD/MM/AAAA)", prefix_icon=ft.Icons.CALENDAR_MONTH, expand=True, **self.input_style)
        self.txt_reg_adm = ft.TextField(label="Adm. (DD/MM/AAAA)", prefix_icon=ft.Icons.WORK_OUTLINE, expand=True, **self.input_style)
        
        self.btn_cadastrar = ft.ElevatedButton("CONFIRMAR CADASTRO", height=50, width=300, on_click=self._register_click, style=ft.ButtonStyle(bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE, shape=ft.RoundedRectangleBorder(radius=8), elevation=0))
        self.btn_voltar_link = ft.TextButton("Voltar ao Login", on_click=self._toggle_mode)

        self.form_title = ft.Text("Bem-vindo", size=28, weight=ft.FontWeight.W_800, color=ft.Colors.BLUE_900)
        self.form_subtitle = ft.Text("Entre com suas credenciais de acesso.", size=14, color=ft.Colors.GREY_500)

        self.form_controls_column = ft.Column(
            spacing=20, 
            controls=[
                self.txt_user,
                self.txt_pass,
                ft.Container(height=5),
                self.btn_entrar,
                self.btn_criar_conta_link
            ]
        )

        self.footer_text = ft.Text(
            "© 2025 xControl System. Todos os direitos reservados.", 
            size=11, 
            color=ft.Colors.GREY_400, 
            text_align=ft.TextAlign.CENTER
        )

        self.form_container = ft.Container(
            expand=True,
            padding=50, 
            bgcolor=ft.Colors.WHITE,
            border_radius=ft.border_radius.only(top_right=16, bottom_right=16),
            content=ft.Column(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN, 
                controls=[
                    ft.Container(content=ft.Column([self.form_title, self.form_subtitle, ft.Divider(height=40, color="transparent")])),
                    self.form_controls_column, 
                    ft.Container(content=self.footer_text, alignment=ft.alignment.center, padding=ft.padding.only(top=20))
                ]
            )
        )

        self.card_content = ft.Row(
            spacing=0,
            controls=[
                ft.Container(content=self.brand_column, width=400), 
                ft.Container(content=self.form_container, expand=True)
            ]
        )

        self.content = ft.Card(
            elevation=30, 
            surface_tint_color=ft.Colors.WHITE,
            shadow_color=ft.Colors.with_opacity(0.4, ft.Colors.BLACK), 
            shape=ft.RoundedRectangleBorder(radius=16),
            content=ft.Container(width=1050, height=600, padding=0, content=self.card_content)
        )

    def did_mount(self):
        self.opacity = 1
        self.offset = ft.Offset(0, 0)
        self.update()

    def _toggle_mode(self, e):
        if self.btn_entrar in self.form_controls_column.controls:
            self.form_title.value = "Nova Conta"
            self.form_subtitle.value = "Preencha os dados abaixo."
            self.form_controls_column.controls = [
                ft.Row([self.txt_reg_nome, self.txt_reg_user], spacing=15),
                ft.Row([self.txt_reg_pass, self.txt_reg_email], spacing=15),
                ft.Row([self.txt_reg_nasc, self.txt_reg_adm], spacing=15),
                ft.Container(height=5),
                ft.Row([self.btn_cadastrar], alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([self.btn_voltar_link], alignment=ft.MainAxisAlignment.CENTER)
            ]
        else:
            self.form_title.value = "Bem-vindo"
            self.form_subtitle.value = "Entre com suas credenciais de acesso."
            self.form_controls_column.controls = [self.txt_user, self.txt_pass, ft.Container(height=5), self.btn_entrar, self.btn_criar_conta_link]
        self.update()

    def _show_feedback(self, message, is_error=True):
        """Exibe um DIALOG (Popup) para feedback visual garantido."""
        color = ft.Colors.RED_700 if is_error else ft.Colors.GREEN_700
        icon = ft.Icons.ERROR_OUTLINE if is_error else ft.Icons.CHECK_CIRCLE
        title_text = "Erro de Acesso" if is_error else "Sucesso"

        dlg = ft.AlertDialog(
            title=ft.Row([ft.Icon(icon, color=color), ft.Text(title_text, color=color)]),
            content=ft.Text(message, size=16),
            actions=[
                ft.TextButton("OK", on_click=lambda e: self._close_dialog(dlg))
            ],
            actions_alignment=ft.MainAxisAlignment.END,
            modal=True
        )
        
        self.page.overlay.append(dlg)
        dlg.open = True
        self.page.update()

    def _close_dialog(self, dlg):
        dlg.open = False
        self.page.update()

    def _login_click(self, e):
        user = self.txt_user.value; pwd = self.txt_pass.value
        if not user or not pwd: 
            self._show_feedback("Preencha usuário e senha!", is_error=True)
            return
        
        dados_usuario = database.autenticar_usuario(user, pwd)
        
        if dados_usuario:
            # --- LOG DE SUCESSO ---
            database.registrar_log_seguranca(user, "LOGIN_SUCESSO", "Acesso ao sistema autorizado.")
            
            tem_mensagem = self.verificar_datas_especiais(dados_usuario)
            if not tem_mensagem: self.on_login_success(dados_usuario)
        else:
            # --- LOG DE FALHA ---
            database.registrar_log_seguranca(user, "LOGIN_FALHA", "Tentativa de login com senha incorreta ou usuário inexistente.")
            self._show_feedback("Usuário ou senha incorretos.", is_error=True)

    def _register_click(self, e):
        nome = self.txt_reg_nome.value; user = self.txt_reg_user.value; pwd = self.txt_reg_pass.value
        email = self.txt_reg_email.value; nasc = self.txt_reg_nasc.value; adm = self.txt_reg_adm.value
        if not all([nome, user, pwd, email, nasc, adm]): 
            self._show_feedback("Todos os campos são obrigatórios!", is_error=True)
            return
        
        try:
            nasc_db = datetime.strptime(nasc.replace("-", "/"), "%d/%m/%Y").strftime("%Y-%m-%d")
            adm_db = datetime.strptime(adm.replace("-", "/"), "%d/%m/%Y").strftime("%Y-%m-%d")
        except ValueError: 
            self._show_feedback("Datas devem ser: Dia/Mês/Ano (ex: 02/12/1990)", is_error=True)
            return
        
        sucesso, msg = database.cadastrar_usuario_sistema(nome, user, pwd, email, nasc_db, adm_db)
        if sucesso:
            database.registrar_log_seguranca("Sistema", "NOVO_CADASTRO", f"Usuário {user} criado via tela de login.")
            self._show_feedback("Conta criada com sucesso! Faça login.", is_error=False)
            self._toggle_mode(None)
        else: 
            self._show_feedback(f"Erro: {msg}", is_error=True)

    def verificar_datas_especiais(self, dados):
        hoje = datetime.now(); msg_especial = []
        try:
            if dados['nascimento']:
                nasc = datetime.strptime(dados['nascimento'], "%Y-%m-%d")
                if hoje.month == nasc.month and hoje.day == nasc.day:
                    primeiro_nome = dados['nome'].split()[0].upper()
                    msg_especial.append(f"🎂 FELIZ ANIVERSÁRIO, {primeiro_nome}! 🎉")
                    msg_especial.append("Desejamos muita saúde e sucesso para você.")
            if dados['admissao']:
                adm = datetime.strptime(dados['admissao'], "%Y-%m-%d")
                if hoje.month == adm.month and hoje.day == adm.day and hoje.year > adm.year:
                    anos = hoje.year - adm.year; s_anos = "ANO" if anos == 1 else "ANOS"
                    msg_especial.append(f"🚀 PARABÉNS PELOS SEUS {anos} {s_anos} DE EMPRESA! 🚀")
                    msg_especial.append("Obrigado por fazer parte da nossa história.")
            
            if msg_especial:
                dlg = None 
                
                def fechar_e_logar(e): 
                    dlg.open = False
                    self.page.update()
                    self.on_login_success(dados)

                dlg = ft.AlertDialog(
                    modal=True, 
                    title=ft.Text("MENSAGEM ESPECIAL", color=ft.Colors.BLUE_900, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER), 
                    content=ft.Column([ft.Text(m, size=16, text_align=ft.TextAlign.CENTER) for m in msg_especial], tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER), 
                    actions=[ft.Container(content=ft.ElevatedButton("Obrigado! Acessar Sistema", on_click=fechar_e_logar, style=ft.ButtonStyle(bgcolor=ft.Colors.GREEN_600, color=ft.Colors.WHITE)), alignment=ft.alignment.center)], 
                    actions_alignment=ft.MainAxisAlignment.CENTER
                )
                self.page.overlay.append(dlg)
                dlg.open = True
                self.page.update()
                return True
        except: pass
        return False