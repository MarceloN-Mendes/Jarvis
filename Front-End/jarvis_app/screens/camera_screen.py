import time
import tkinter as tk
import cv2
import customtkinter as ctk

from PIL import Image, ImageTk
from backend.hand_tracker import HandTracker, open_camera, recognize_gesture, load_gestures
from services.gesture_stabilizer import GestureStabilizer
from services.voice_service import VoiceService


class CameraScreen(ctk.CTkFrame):

    def __init__(self, parent, app):
        super().__init__(parent)

        self.app = app

        self.cap = None
        self.tracker = None
        self.camera_running = False
        self.after_id = None
        self.start_time = None
        self.photo_image = None

        # --- reconhecimento + voz ---
        self.gestures_db = {"single": [], "composite": []}
        self.stabilizer = GestureStabilizer(frames_to_confirm=8, frames_to_release=15)
        self.voice = None   # criada só na primeira vez que a tela abre

        # Configuração do layout
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Título
        ctk.CTkLabel(
            self,
            text="Reconhecimento de gestos",
            font=ctk.CTkFont(size=26, weight="bold")
        ).grid(row=0, column=0, pady=20)

        # Área central do vídeo
        video_frame = ctk.CTkFrame(
            self,
            fg_color="#0d0066",
            width=640,
            height=400
        )
        video_frame.grid(row=1, column=0, padx=20, pady=10)

        # O label do vídeo é colocado com PACK, então é o pack_propagate que
        # segura o tamanho da moldura (grid_propagate não afeta filhos em pack).
        video_frame.pack_propagate(False)

        self.video_label = tk.Label(
            video_frame,
            text="Câmera desligada",
            bg="#0d0066",
            fg="white",
            font=("Arial", 14),
            bd=0
        )
        self.video_label.pack(expand=True, fill="both")

        # Nome do gesto reconhecido (aparece embaixo do vídeo)
        self.gesture_label = ctk.CTkLabel(
            self,
            text="Nenhum gesto",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.gesture_label.grid(row=2, column=0, pady=(10, 0))

        # Rodapé
        footer = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        footer.grid(row=3, column=0, pady=20)

        # Status
        self.status_label = ctk.CTkLabel(
            footer,
            text="Câmera desligada"
        )
        self.status_label.pack(side="left", padx=15)

        # Botão voltar
        ctk.CTkButton(
            footer,
            text="Voltar ao menu",
            width=200,
            height=40,
            command=self.voltar
        ).pack(side="left", padx=15)

    # --------------------------------------------------
    # INICIALIZAÇÃO
    # --------------------------------------------------

    def on_show(self):
        # TEMPORÁRIO: lê os gestos do gestures.json local.
        # Quando o banco estiver pronto, é aqui que passam a vir da nuvem.
        self.gestures_db = load_gestures()
        self.stabilizer.reset()

        if self.voice is None:
            self.voice = VoiceService()

        self.iniciar_camera()

    def iniciar_camera(self):

        if self.camera_running or self.cap is not None:
            return

        self.cap = open_camera(0)

        if not self.cap.isOpened():
            self.cap.release()
            self.cap = None

            self.status_label.configure(
                text="Não foi possível acessar a câmera."
            )
            return

        try:
            self.tracker = HandTracker(max_hands=2)

        except Exception as erro:
            self.cap.release()
            self.cap = None

            self.status_label.configure(
                text=f"Erro ao iniciar MediaPipe: {erro}"
            )
            print("Erro MediaPipe:", erro)
            return

        self.camera_running = True
        self.start_time = time.time()

        total = len(self.gestures_db["single"]) + len(self.gestures_db["composite"])
        if total == 0:
            self.status_label.configure(text="Câmera ativada (nenhum gesto cadastrado)")
        else:
            self.status_label.configure(text=f"Câmera ativada ({total} gestos carregados)")

        self.atualizar_camera()

    # --------------------------------------------------
    # ATUALIZAÇÃO DO VÍDEO
    # --------------------------------------------------

    def atualizar_camera(self):

        if not self.camera_running or self.cap is None:
            return

        sucesso, frame = self.cap.read()

        if not sucesso:
            self.status_label.configure(
                text="Falha ao capturar imagem."
            )
            self.parar_camera()
            return

        try:
            # Espelha a câmera
            frame = cv2.flip(frame, 1)

            # Tempo para o MediaPipe
            timestamp_ms = int(
                (time.time() - self.start_time) * 1000
            )

            # Detecta as mãos e desenha os landmarks
            frame, hands_data = self.tracker.process_frame(
                frame,
                timestamp_ms
            )

            # --- RECONHECIMENTO ---
            # 1) compara a(s) mão(s) deste frame com os gestos cadastrados
            gesto_detectado = recognize_gesture(hands_data, self.gestures_db)

            # 2) o confirmador só devolve o nome quando o gesto "se segurou"
            gesto_confirmado = self.stabilizer.update(gesto_detectado)

            # 3) quando confirma, FALA o nome (a voz roda em outra thread)
            if gesto_confirmado:
                print(f"Gesto reconhecido: {gesto_confirmado}")
                self.voice.speak(gesto_confirmado)

            # 4) mostra na tela o gesto que está ativo
            self.gesture_label.configure(
                text=self.stabilizer.confirmed or "Nenhum gesto"
            )

            # Converte BGR para RGB
            frame_rgb = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB
            )

            # Converte para PIL
            imagem = Image.fromarray(frame_rgb)

            # Ajusta o tamanho
            imagem.thumbnail((640, 400))

            # Converte para imagem do Tkinter
            photo = ImageTk.PhotoImage(
                imagem,
                master=self.video_label
            )

            # Atualiza a imagem exibida
            self.video_label.configure(
                image=photo,
                text=""
            )

            # Mantém referência para impedir que seja apagada
            self.photo_image = photo
            self.video_label.image = photo

            # Agenda próximo frame
            self.after_id = self.after(
                15,
                self.atualizar_camera
            )

        except Exception as erro:
            print("Erro ao atualizar câmera:", erro)
            self.parar_camera()

    # --------------------------------------------------
    # ENCERRAMENTO
    # --------------------------------------------------

    def parar_camera(self):

        # Impede encerramento duplicado
        if not self.camera_running and self.cap is None:
            return

        self.camera_running = False

        # Cancela atualização de frames
        if self.after_id is not None:
            try:
                self.after_cancel(self.after_id)
            except Exception:
                pass

            self.after_id = None

        # Libera câmera
        if self.cap is not None:
            self.cap.release()
            self.cap = None

        # Fecha MediaPipe
        if self.tracker is not None:
            try:
                self.tracker.close()
            except Exception as erro:
                print("Erro ao fechar tracker:", erro)

            self.tracker = None

        # Remove a imagem mantendo a referência até a remoção
        try:
            self.video_label.configure(
                image="",
                text="Câmera desligada"
            )
        except Exception:
            pass

        self.video_label.image = None
        self.photo_image = None

        self.stabilizer.reset()
        self.gesture_label.configure(text="Nenhum gesto")

        self.status_label.configure(
            text="Câmera desligada"
        )

    # --------------------------------------------------
    # NAVEGAÇÃO
    # --------------------------------------------------

    def voltar(self):
        self.app.show("MenuScreen")

    def on_hide(self):
        self.parar_camera()
