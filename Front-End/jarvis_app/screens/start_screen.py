import customtkinter as ctk
from PIL import Image


class StartScreen(ctk.CTkFrame):
    """Tela 1: Login / Criar cadastro."""

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app


        # Um painel interno centralizado na tela (place com relx/rely = 50%)
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.place(relx=0.5, rely=0.5, anchor="center")

        titulo = ctk.CTkFrame(box, fg_color="transparent")
        titulo.pack(pady=(0, 6))

        ctk.CTkLabel(
            titulo,
            text="Jar",
            font=("Arial", 40, "bold"),
            text_color="#38b6ff"
        ).pack(side="left")

        ctk.CTkLabel(
            titulo,
            text="vis",
            font=("Arial", 40, "bold"),
            text_color="#FFFFFF"
        ).pack(side="left")

        ctk.CTkLabel(box, text="Controle por gestos das mãos").pack(pady=(0, 30))

        ctk.CTkButton(
            box, 
            text="Login", 
            width=260, 
            height=44,
            command=lambda: app.show("AuthScreen", mode="login"),

        ).pack(pady=8)

        ctk.CTkButton(
            box, text="Criar cadastro", width=260, height=44,
            fg_color="transparent", border_width=2,
            command=lambda: app.show("AuthScreen", mode="signup"),
        ).pack(pady=8)
