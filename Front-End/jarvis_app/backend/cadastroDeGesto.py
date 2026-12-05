from google.cloud import firestore

db = firestore.Client()

idUser = self.app.session["uid"]
mail = self.app.session["email"]

user_ref = db.collection("users").document(idUser)

user_ref.set({
    "name": mail
}, merge=True)

numGesto = len(list(user_ref.collection("gestos").stream())) + 1

user_ref.collection("gestos").document(str(numGesto)).set({
    "nameGesto": nameGesto,
    "landMark": landMarkGestoCadastrado,
})