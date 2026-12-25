from uzumbiznes_ai.embedding.encoder import Encoder

texts = [
    "Tovarni qayerdan olaman?",
    "Mahsulotni qaysi joydan olib ketaman?",
    "Rasmni qanday yuklayman?",
]

encoder = Encoder()
vectors = encoder.encode(texts)
print("Shakl:", vectors.shape)
print("Birinchi vektorning boshi:", vectors[0, :3])

scores = vectors @ vectors.T
print(scores.round(4))
