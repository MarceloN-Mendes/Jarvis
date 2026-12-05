import customtkinter as ctk
from PIL import Image


class RegisterScreen(ctk.CTkFrame):
    """Tela 5: Cadastrar gesto (contagem de 7s + captura)."""

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app

        ctk.CTkLabel(self, text="Cadastrar gesto", font=ctk.CTkFont(size=26, weight="bold")).pack(pady=(40, 10))
        ctk.CTkLabel(self, text="(em construção: aqui vai a câmera + contagem de 7s + salvar na nuvem)").pack(pady=10)

        ctk.CTkButton(self, text="Voltar ao menu", width=200, height=40,
                      command=lambda: app.show("MenuScreen")).pack(pady=20)
