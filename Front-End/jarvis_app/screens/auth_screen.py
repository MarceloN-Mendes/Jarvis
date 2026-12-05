import queue
import threading

import customtkinter as ctk
from PIL import Image

from services import auth_service
from services.auth_service import AuthError


class AuthScreen(ctk.CTkFrame):
    """Tela 2: formulário de login OU de cadastro (a mesma tela serve pros dois;
    o parâmetro mode muda os textos e os campos que aparecem)."""

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.mode = "login"
        self._loading = False

        

        # Fila onde a thread de rede deposita o resultado (explicação em _run_in_background)
        self._results = queue.Queue()

        box = ctk.CTkFrame(self, fg_color="transparent")
        box.place(relx=0.5, rely=0.5, anchor="center")

        self.title_label = ctk.CTkLabel(box, text="", font=ctk.CTkFont(size=30, weight="bold"))
        self.title_label.pack(pady=(0, 24))

        # Só aparece no CADASTRO (o on_show decide). Ainda não é empacotado aqui.
        
        self.nickname_entry = ctk.CTkEntry(box, placeholder_text="Nome ou apelido", width=300, height=40)

        self.email_entry = ctk.CTkEntry(box, placeholder_text="Email", width=300, height=40)
        self.email_entry.pack(pady=8)

        self.password_entry = ctk.CTkEntry(box, placeholder_text="Senha", show="*", width=300, height=40)
        self.password_entry.pack(pady=8)

        # Só aparece no CADASTRO
        self.confirm_entry = ctk.CTkEntry(box, placeholder_text="Confirmar senha", show="*", width=300, height=40)

        # Label vazio, reservado pra mensagens de erro (senha errada, etc.)
        self.error_label = ctk.CTkLabel(box, text="", text_color="#ff6b6b", wraplength=300)
        self.error_label.pack(pady=(4, 0))

        self.submit_button = ctk.CTkButton(box, text="", width=300, height=44, command=self.on_submit)
        self.submit_button.pack(pady=(12, 8))

        self.back_button = ctk.CTkButton(
            box, text="Voltar", width=300, height=36,
            fg_color="transparent", border_width=1,
            command=lambda: app.show("StartScreen"),
        )
        self.back_button.pack(pady=4)

        # Apertar Enter em qualquer campo = clicar no botão principal
        for entry in (self.nickname_entry, self.email_entry, self.password_entry, self.confirm_entry):
            entry.bind("<Return>", lambda event: self.on_submit())

    # ------------------------------------------------------------------ visual

    def on_show(self, mode="login"):
        """Chamado pelo App.show() toda vez que essa tela aparece."""
        self.mode = mode
        signup = mode == "signup"

        self.title_label.configure(text="Criar cadastro" if signup else "Entrar")

        # pack(before=..., after=...) encaixa o campo na posição certa da pilha
        if signup:
            self.nickname_entry.pack(pady=8, before=self.email_entry)
            self.confirm_entry.pack(pady=8, after=self.password_entry)
        else:
            self.nickname_entry.pack_forget()
            self.confirm_entry.pack_forget()

        self.error_label.configure(text="")
        for entry in (self.nickname_entry, self.email_entry, self.password_entry, self.confirm_entry):
            entry.delete(0, "end")

        self._set_loading(False)
        self.after(50, self._refresh_placeholders)


    def _refresh_placeholders(self):
        for entry in (
            self.nickname_entry,
            self.email_entry,
            self.password_entry,
            self.confirm_entry
        ):
            entry.configure(placeholder_text="")
            entry.configure(
                placeholder_text={
                    self.nickname_entry: "Nome ou apelido",
                    self.email_entry: "Email",
                    self.password_entry: "Senha",
                    self.confirm_entry: "Confirmar senha"
                }[entry]
            )

        self.update_idletasks()


    def _submit_text(self):
        return "Criar conta" if self.mode == "signup" else "Entrar"

    def _set_loading(self, loading):
        """Enquanto espera a rede: bloqueia os botões pra evitar cliques duplicados."""
        self._loading = loading
        state = "disabled" if loading else "normal"
        self.submit_button.configure(state=state, text="Aguarde..." if loading else self._submit_text())
        self.back_button.configure(state=state)

    # -------------------------------------------------------------- validação

    @staticmethod
    def _email_valido(email):
        return "@" in email and "." in email.split("@")[-1]

    def _validar_cadastro(self, nickname, email, password, confirm):
        """Devolve uma mensagem de erro, ou None se estiver tudo certo."""
        if not 2 <= len(nickname) <= 20:
            return "Informe um nome ou apelido (2 a 20 caracteres)."
        if not self._email_valido(email):
            return "Digite um email válido."
        if len(password) < 6:
            return "A senha precisa ter pelo menos 6 caracteres."
        if password != confirm:
            return "As senhas não conferem."
        return None

    # ----------------------------------------------------------------- ação

    def on_submit(self):
        if self._loading:
            return

        email = self.email_entry.get().strip()
        password = self.password_entry.get()

        if self.mode == "signup":
            nickname = self.nickname_entry.get().strip()
            confirm = self.confirm_entry.get()

            erro = self._validar_cadastro(nickname, email, password, confirm)
            if erro:
                self.error_label.configure(text=erro)
                return
            tarefa = lambda: auth_service.sign_up(email, password, nickname)
        else:
            if not email or not password:
                self.error_label.configure(text="Preencha email e senha.")
                return
            tarefa = lambda: auth_service.sign_in(email, password)

        self.error_label.configure(text="")
        self._run_in_background(tarefa)

    def _run_in_background(self, tarefa):
        """
        Roda a chamada de rede numa THREAD separada, pra janela não congelar.

        Regra do Tkinter: só a thread principal mexe na interface. Por isso a
        thread NÃO atualiza nada na tela: ela só coloca o resultado numa fila, e a
        thread principal fica checando essa fila a cada 100 ms (_poll_results).
        """
        self._set_loading(True)

        def worker():
            try:
                self._results.put(("ok", tarefa()))
            except AuthError as e:
                self._results.put(("erro", str(e)))
            except Exception:
                self._results.put(("erro", "Algo deu errado. Tente novamente."))

        threading.Thread(target=worker, daemon=True).start()
        self.after(100, self._poll_results)

    def _poll_results(self):
        try:
            status, payload = self._results.get_nowait()
        except queue.Empty:
            self.after(100, self._poll_results)   # ainda não chegou, checa de novo já já
            return

        self._set_loading(False)

        if status == "ok":
            self.app.session = payload
            self.app.show("MenuScreen")
        else:
            self.error_label.configure(text=payload)
