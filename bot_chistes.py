import random
import tkinter as tk

# Chistes al estilo picarón y criollo de Melcochita
CHISTES = [
    "Yo no soy mentiroso, lo que pasa es que la verdad tiene varias versiones, causa.",
    "El amor es como el cebiche: si no lleva su ajicito, no sabe a nada, causa.",
    "A mí me gustan las mujeres como el arroz con pollo: con harta presa y bien servidas, causa.",
    "La suegra es como el ají: en su punto pica rico, pero si te pasas, te arruina la comida.",
    "Yo de joven era tan pobre que mi sombra trabajaba medio tiempo, causa.",
    "El que no arriesga un piropo, no gana una sonrisa, causa.",
    "En mi barrio decían que yo bailaba tan mal, que hasta la salsa se cortaba, causa.",
    "La plata no compra la felicidad, pero alquila un ratito bien bacán, causa.",
    "Yo nunca digo mentiras, lo mío es puro relajo criollo, causa.",
    "El secreto de mi juventud es simple: nunca crecí del todo, causa.",
    "El matrimonio es como una película de suspenso: nunca sabes qué te espera después del 'sí, acepto', causa.",
    "Yo no como calvo, como con harto pelo... digo, con harta gracia, causa.",
    "La vejez es como un carro viejo: hace ruido pero todavía arranca, causa.",
    "El que se casa por interés, termina pagando intereses toda la vida, causa.",
    "Yo tengo tanta experiencia en el amor que ya me gradué con honores, causa.",
    "La dieta es fácil: lo difícil es no comer lo que te gusta, causa.",
    "El fútbol y el amor se parecen: los dos duelen cuando te meten un gol por atrás, causa.",
    "Yo no tomo, pero cuando tomo, tomo con estilo criollo, causa.",
    "La pobreza toca la puerta, pero yo salgo por la ventana, causa.",
    "El chiste más caro de mi vida fue el que le hice a mi suegra... todavía lo estoy pagando, causa.",
]

class BotChistes(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Bot de Chistes de Melcochita")
        self.geometry("500x300")
        self.resizable(False, False)
        self.configure(bg="#fdf6e3")

        self.chiste_actual = None

        tk.Label(
            self, text="🤖 Chistes de Melcochita 🇵🇪", font=("Segoe UI", 18, "bold"),
            bg="#fdf6e3", fg="#333333"
        ).pack(pady=(20, 10))

        self.label_chiste = tk.Label(
            self, text="", font=("Segoe UI", 13), wraplength=440,
            justify="center", bg="#fdf6e3", fg="#444444"
        )
        self.label_chiste.pack(pady=(10, 0), padx=20, expand=True)

        tk.Label(
            self, text="— Melcochita", font=("Segoe UI", 10, "italic"),
            bg="#fdf6e3", fg="#c1440e"
        ).pack(pady=(0, 10))

        tk.Button(
            self, text="Otro chiste 😂", font=("Segoe UI", 12), bg="#ffd166",
            activebackground="#ffc233", relief="flat", padx=15, pady=8,
            command=self.mostrar_chiste
        ).pack(pady=20)

        self.mostrar_chiste()

    def mostrar_chiste(self):
        opciones = [c for c in CHISTES if c != self.chiste_actual]
        self.chiste_actual = random.choice(opciones)
        self.label_chiste.config(text=self.chiste_actual)


if __name__ == "__main__":
    app = BotChistes()
    app.mainloop()
