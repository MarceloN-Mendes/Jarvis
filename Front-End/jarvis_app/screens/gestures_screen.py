import customtkinter as ctk
from PIL import Image


class GesturesScreen(ctk.CTkFrame):
    """Tela 6: Ver gestos (lista com esqueleto da mão + Deletar / Atualizar)."""

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app

        ctk.CTkLabel(self, text="Ver gestos", font=ctk.CTkFont(size=26, weight="bold")).pack(pady=(40, 10))
        ctk.CTkLabel(self, text="(em construção: aqui vai a lista de gestos cadastrados)").pack(pady=10)


        ctk.CTkButton(self, text="Deletar", width=200, height=40,
                            command=lambda: self.deletar().pack(pady=26))
        ctk.CTkButton(self, text="Atualizar", width=200, height=40,
                            command=lambda: self.atualizar().pack(pady=23))
        ctk.CTkButton(self, text="Voltar ao menu", width=200, height=40,
                      command=lambda: app.show("MenuScreen")).pack(pady=20)
        
