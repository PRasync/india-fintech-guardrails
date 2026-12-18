import insightface
def enrol(borrower, image, db):
    face_embedding = model.get(image)[0].embedding
    db.insert({"borrower_id": borrower.id, "face_embedding": face_embedding.tolist()})
