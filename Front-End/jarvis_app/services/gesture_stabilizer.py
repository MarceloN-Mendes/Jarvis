"""
Confirma um gesto só depois que ele "se segurou" por alguns frames seguidos.

POR QUE ISSO EXISTE:
    O reconhecimento roda a cada frame (~25 vezes por segundo). Sem filtro, o app
    falaria o nome do gesto 25x por segundo, ou ficaria alternando entre dois gestos
    parecidos. Aqui a regra é:

      1. Um gesto só é CONFIRMADO depois de aparecer N frames seguidos.
      2. Depois de confirmado, não é anunciado de novo enquanto continuar ativo.
      3. Ele só pode ser anunciado outra vez depois que a mão sair / o gesto sumir
         por alguns frames (pra um piscar de 1-2 frames não contar como "saiu").
"""


class GestureStabilizer:
    def __init__(self, frames_to_confirm=8, frames_to_release=15):
        self.frames_to_confirm = frames_to_confirm
        self.frames_to_release = frames_to_release
        self.reset()

    def reset(self):
        self._candidate = None   # gesto que está "ganhando" confirmação
        self._count = 0          # quantos frames seguidos o candidato apareceu
        self._missing = 0        # quantos frames seguidos sem nenhum gesto
        self.confirmed = None    # último gesto confirmado e ainda ativo

    def update(self, gesture):
        """
        Chame UMA vez por frame com o nome detectado (ou None).
        Devolve o nome apenas no frame em que ele é confirmado; nos outros, None.
        """
        if gesture is None:
            self._candidate = None
            self._count = 0
            self._missing += 1
            if self._missing >= self.frames_to_release:
                self.confirmed = None          # gesto desfeito: libera pra anunciar de novo
            return None

        self._missing = 0

        if gesture == self._candidate:
            self._count += 1
        else:
            self._candidate = gesture
            self._count = 1

        if self._count >= self.frames_to_confirm and gesture != self.confirmed:
            self.confirmed = gesture
            return gesture

        return None
