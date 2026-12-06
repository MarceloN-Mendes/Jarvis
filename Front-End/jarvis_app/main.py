"""
Jarvis - Gestos  |  Fase 1: esqueleto da interface (só navegação, sem lógica)

Como rodar:
    pip install customtkinter
    python main.py

IDEIA CENTRAL (a mais importante pra entender CustomTkinter):
    - A janela (App) é uma só.
    - Cada "tela" é um CTkFrame (um painel).
    - Todas as telas ficam EMPILHADAS no mesmo lugar, e a gente traz uma pra frente
      com .tkraise(). Trocar de tela = trazer outro painel pra frente.
"""
import subprocess
import sys
import importlib.util

bibliotecas = {
    "cv2": "opencv-python",
    "mediapipe": "mediapipe",
    "PIL": "pillow",
    "requests": "requests",
    "pyttsx3": "pyttsx3",
    "firebase_admin": "firebase-admin",
    "customtkinter": "customtkinter"
}

for modulo, pacote in bibliotecas.items():
    if importlib.util.find_spec(modulo) is None:
        print(f"Instalando {pacote}...")
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", pacote
        ])


import customtkinter as ctk
from PIL import Image


from screens.start_screen import StartScreen
from screens.auth_screen import AuthScreen
from screens.menu_screen import MenuScreen
from screens.camera_screen import CameraScreen
from screens.register_screen import RegisterScreen
from screens.gestures_screen import GesturesScreen


ctk.set_appearance_mode("dark")        # "dark", "light" ou "system"
ctk.set_default_color_theme("blue")    # "blue", "green", "dark-blue" (e "gold" na v6)


class App(ctk.CTk):
    def __init__(self):     
        super().__init__()       
        self.title("Jarvis - Gestos")
        self.geometry("900x600")
        self.resizable(width=False, height=False)
        
        self.minsize(800, 550)
        self.iconbitmap("img/jarvis.ico")
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        # Dados da sessão. Na Fase 2, o login preenche isso (uid, token...).
        self.session = None

        # Contêiner onde todas as telas vão ficar empilhadas
        container = ctk.CTkFrame(self, fg_color="#0d0066")
        container.pack(fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        # Cria todas as telas e coloca TODAS na mesma célula (linha 0, coluna 0)
        self.screens = {}
        for screen_class in (StartScreen, AuthScreen, MenuScreen,
                             CameraScreen, RegisterScreen, GesturesScreen):
            screen = screen_class(container, self)
            screen.configure(fg_color="#0d0066")
            self.screens[screen_class.__name__] = screen
            screen.grid(row=0, column=0, sticky="nsew")
        self.current_screen = None
        self.show("StartScreen")

    def show(self, screen_name, **kwargs):

        # Avisa à tela anterior que ela está sendo fechada
        if self.current_screen is not None:
            if hasattr(self.current_screen, "on_hide"):
                self.current_screen.on_hide()

        screen = self.screens[screen_name]

        if hasattr(screen, "on_show"):
            screen.on_show(**kwargs)

        screen.tkraise()
        self.current_screen = screen

    def on_close(self):                                      # <- método novo, dentro do App
        if self.current_screen is not None and hasattr(self.current_screen, "on_hide"):
            self.current_screen.on_hide()
        self.destroy()
if __name__ == "__main__":
    App().mainloop()   # mainloop = a janela fica "viva" esperando cliques
