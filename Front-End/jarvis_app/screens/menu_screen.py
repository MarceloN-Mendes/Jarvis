import customtkinter as ctk



class MenuScreen(ctk.CTkFrame):
    """Tela 3: menu principal (depois do login)."""

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app

        box = ctk.CTkFrame(self, fg_color="transparent")
        box.place(relx=0.5, rely=0.5, anchor="center")

        self.welcome_label = ctk.CTkLabel(box, text="", font=ctk.CTkFont(size=26, weight="bold"))
        self.welcome_label.pack(pady=(0, 28))

        ctk.CTkButton(box, text="Ativar câmera", width=280, height=48,
                      command=lambda: app.show("CameraScreen")).pack(pady=8)
        ctk.CTkButton(box, text="Cadastrar gesto", width=280, height=48,
                      command=lambda: app.show("RegisterScreen")).pack(pady=8)
        ctk.CTkButton(box, text="Ver gestos", width=280, height=48,
                      command=lambda: app.show("GesturesScreen")).pack(pady=8)

        ctk.CTkButton(box, text="Sair", width=280, height=36,
                      fg_color="transparent", border_width=1,
                      command=self.logout).pack(pady=(24, 0))

    def on_show(self):
        apelido = (self.app.session or {}).get("display_name", "")
        self.welcome_label.configure(text=f"Olá, {apelido}")

    def logout(self):
        self.app.session = None
        self.app.show("StartScreen")
