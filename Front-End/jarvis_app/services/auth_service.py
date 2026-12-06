"""
Login e cadastro de usuários via API REST do Firebase Authentication.
(Port do AuthService.java, com apelido, mensagens em português e renovação de token.)

A sessão é um dicionário simples:
    {
      "uid": "...",            # identificador único do usuário
      "email": "...",
      "display_name": "...",   # nome/apelido
      "id_token": "...",       # "crachá" que vai nas chamadas ao Firestore (expira em ~1h)
      "refresh_token": "...",  # serve pra pedir um id_token novo sem pedir senha de novo
      "expires_at": 1234.5,    # momento (time.time()) em que o id_token expira
    }
"""

import time

import requests

from config import WEB_API_KEY

_ACCOUNTS_URL = "https://identitytoolkit.googleapis.com/v1/accounts"
_REFRESH_URL = "https://securetoken.googleapis.com/v1/token"
_TIMEOUT = 15  # segundos


class AuthError(Exception):
    """Erro de autenticação, já com texto pronto pra mostrar ao usuário."""


# Códigos de erro do Firebase -> mensagem em português
_MENSAGENS = {
    "EMAIL_EXISTS": "Esse email já está cadastrado.",
    "INVALID_EMAIL": "Email inválido.",
    "WEAK_PASSWORD": "A senha precisa ter pelo menos 6 caracteres.",
    "INVALID_LOGIN_CREDENTIALS": "Email ou senha incorretos.",
    "INVALID_PASSWORD": "Email ou senha incorretos.",
    "EMAIL_NOT_FOUND": "Email ou senha incorretos.",
    "USER_DISABLED": "Esta conta foi desativada.",
    "TOO_MANY_ATTEMPTS_TRY_LATER": "Muitas tentativas. Aguarde um pouco e tente de novo.",
    "PASSWORD_LOGIN_DISABLED": "Login por email/senha não está habilitado no projeto Firebase.",
    "OPERATION_NOT_ALLOWED": "Login por email/senha não está habilitado no projeto Firebase.",
    "TOKEN_EXPIRED": "Sua sessão expirou. Faça login novamente.",
    "INVALID_REFRESH_TOKEN": "Sua sessão expirou. Faça login novamente.",
}


def _post(url, **kwargs):
    """POST com tratamento de erro padronizado. Devolve o JSON da resposta."""
    try:
        resp = requests.post(url, timeout=_TIMEOUT, **kwargs)
    except requests.exceptions.RequestException:
        raise AuthError("Não foi possível conectar. Verifique sua internet.")

    try:
        data = resp.json()
    except ValueError:
        raise AuthError("Resposta inesperada do servidor. Tente novamente.")

    if resp.status_code != 200:
        # O Firebase manda algo como "WEAK_PASSWORD : Password should be..."
        # então ficamos só com o código antes do " : ".
        code = str(data.get("error", {}).get("message", "UNKNOWN")).split(" : ")[0]
        raise AuthError(_MENSAGENS.get(code, f"Erro de autenticação ({code})."))

    return data


def _build_session(data, email, display_name):
    return {
        "uid": data["localId"],
        "email": email,
        "display_name": display_name,
        "id_token": data["idToken"],
        "refresh_token": data["refreshToken"],
        "expires_at": time.time() + int(data["expiresIn"]),
    }


def sign_up(email, password, display_name):
    """Cria a conta, grava o apelido no Firebase Auth e devolve a sessão (já logado)."""
    data = _post(
        f"{_ACCOUNTS_URL}:signUp",
        params={"key": WEB_API_KEY},
        json={"email": email, "password": password, "returnSecureToken": True},
    )

    # Guarda o apelido no próprio Firebase Auth (campo displayName).
    # Se essa 2ª chamada falhar, a conta já existe e o cadastro não deve falhar por isso.
    try:
        _post(
            f"{_ACCOUNTS_URL}:update",
            params={"key": WEB_API_KEY},
            json={"idToken": data["idToken"], "displayName": display_name,
                  "returnSecureToken": False},
        )
    except AuthError:
        pass

    return _build_session(data, email, display_name)


def sign_in(email, password):
    """Faz login e devolve a sessão."""
    data = _post(
        f"{_ACCOUNTS_URL}:signInWithPassword",
        params={"key": WEB_API_KEY},
        json={"email": email, "password": password, "returnSecureToken": True},
    )
    display_name = data.get("displayName") or email.split("@")[0]
    return _build_session(data, email, display_name)

def is_expired(session, margin=60):
    """True se o id_token já expirou (ou expira nos próximos 'margin' segundos)."""
    return time.time() >= session["expires_at"] - margin


def refresh_session(session):
    """Pede um id_token novo usando o refresh_token. Será usado nas fases seguintes
    (câmera, gestos), antes de falar com o Firestore."""
    data = _post(
        _REFRESH_URL,
        params={"key": WEB_API_KEY},
        data={"grant_type": "refresh_token", "refresh_token": session["refresh_token"]},
    )
    new_session = dict(session)
    new_session["id_token"] = data["id_token"]
    new_session["refresh_token"] = data["refresh_token"]
    new_session["expires_at"] = time.time() + int(data["expires_in"])
    return new_session
