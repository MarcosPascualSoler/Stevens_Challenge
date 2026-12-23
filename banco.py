from pathlib import Path
import random

SCALES = ("Nominal", "Ordinal", "Intervalo", "Razón")
GENERAL = {
    "Nominal": "Identifica categorías sin un orden intrínseco.",
    "Ordinal": "Ordena categorías, pero no garantiza distancias iguales entre ellas.",
    "Intervalo": "Las diferencias son interpretables; el origen es convencional y los cocientes entre valores no expresan proporciones de la magnitud.",
    "Razón": "El cero representa ausencia de la magnitud medida; las diferencias y los cocientes son interpretables.",
}
# Selección reservada para practicar: no saldrá en ninguna competición.
PRACTICE = {1, 11, 15, 17, 41, 43, 45, 49, 81, 83, 89, 90, 121, 124, 127, 131}
SPECIAL = {
    11: "El código postal identifica una zona: sus cifras no representan una cantidad.",
    15: "El dorsal identifica al deportista, no mide su rendimiento ni su posición.",
    43: "El puesto permite ordenar corredores, pero no indica la distancia entre sus tiempos.",
    45: "Las opciones de acuerdo tienen orden; sus diferencias no tienen por qué ser iguales.",
    81: "Los grados Celsius tienen intervalos iguales, pero 0 °C no es ausencia de temperatura.",
    82: "En Fahrenheit las diferencias son interpretables, pero el cero es convencional.",
    83: "Las diferencias de años expresan tiempo transcurrido; el origen del calendario es convencional.",
    89: "El nivel del mar es el origen de referencia. Se pueden comparar diferencias de altitud, no cocientes como proporciones independientes del origen.",
    90: "Se registra la hora del reloj, no una duración. Dentro de un mismo día podemos comparar diferencias.",
    116: "Una puntuación z expresa desviaciones típicas respecto de una media; cero indica la media, no ausencia de consumo.",
    120: "Los decibelios expresan un nivel logarítmico respecto a una referencia. Las diferencias son interpretables, no los cocientes entre valores en dB como proporciones de presión.",
    124: "Es un recuento: cero significa ningún hermano; cuatro son el doble de dos.",
    127: "Cero segundos indica duración nula; dos segundos son el doble de uno.",
    131: "La temperatura en kelvin se mide respecto al cero absoluto.",
}
BANK = {}
for line in Path(__file__).with_name("banco.txt").read_text(encoding="utf-8").splitlines():
    num, question = line.split("|", 1)
    i = int(num)
    scale = SCALES[(i-1)//40]
    BANK[i] = {"id": i, "variable": question, "scale": scale,
               "explanation": SPECIAL.get(i, GENERAL[scale])}

def sequence(practice=False, rng=None):
    """Bloques con una pregunta por escala, sin repetición."""
    rng = rng or random.SystemRandom()
    groups = {s: [i for i,q in BANK.items() if q["scale"] == s and (i in PRACTICE)==practice] for s in SCALES}
    for group in groups.values():
        rng.shuffle(group)
    result = []
    while any(groups.values()):
        scales = [s for s,g in groups.items() if g]
        rng.shuffle(scales)
        result.extend(groups[s].pop() for s in scales)
    return result
