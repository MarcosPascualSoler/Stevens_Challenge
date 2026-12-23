# STEVENS · CONTRARRELOJ

Concurso universitario para aprender las cuatro escalas de medida de Stevens. Diseño propio de marcador deportivo, con fondo azul noche, un cronómetro circular y tarjetas de respuesta horizontales.

## Publicación en GitHub y Streamlit Community Cloud

1. Descomprime el ZIP.
2. Crea un repositorio en https://github.com/new, por ejemplo `stevens-challenge`.
3. Sube el contenido del ZIP a la **raíz** del repositorio. Los archivos `app.py`, `banco.py`, `banco.txt`, `store.py` y `requirements.txt` deben estar al mismo nivel. La carpeta opcional `.streamlit` contiene el tema; puedes crear el archivo `.streamlit/config.toml` en GitHub si tu gestor de archivos no muestra las carpetas ocultas.
4. Guarda los cambios con **Commit changes**.
5. En https://share.streamlit.io/ crea una aplicación, elige tu repositorio y su rama (habitualmente `main`), e indica `app.py` como archivo principal. Selecciona Python 3.12 en las opciones avanzadas si es necesario.
6. Pulsa **Deploy**. Comparte la misma URL con todos los alumnos.

No es necesario crear una cuenta de Supabase ni configurar claves. La base de datos SQLite la crea la aplicación automáticamente. Todas las sesiones conectadas a **la misma instancia del servidor** comparten la partida. No abras una copia diferente de la app para cada alumno.

Documentación oficial: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy

## Cómo se juega

- Profesor: entra en **Panel del profesor · Crear partida**. Proyecta el código de seis cifras y comparte la URL.
- Estudiante: pulsa **Entrar en el concurso**, introduce un nombre o alias y el código. Los nombres deben ser distintos dentro de la partida. Espera al comienzo.
- Profesor: cuando estén los participantes, pulsa **Iniciar concurso · 60 segundos**.
- Todos ven una cuenta atrás de tres segundos y juegan durante el mismo intervalo de 60 segundos, determinado por el reloj del servidor.
- La siguiente pregunta aparece automáticamente al responder. Todos reciben la misma secuencia aleatoria, sin repeticiones. La secuencia se construye en bloques equilibrados entre las cuatro escalas hasta que se agota alguna categoría.
- Cada acierto suma 100 puntos y cada error resta 50. Se desempata por el número de aciertos; si también coincide, se comparte la posición.
- El profesor ve el marcador en directo, la clasificación final, el porcentaje de aciertos por escala y las variables con más errores. Puede descargar un CSV de clasificación y otro con todas las respuestas individuales.
- El estudiante puede revisar sus propias respuestas al finalizar.

## Entrenamiento

16 variables reservadas (4 por escala), con corrección inmediata, explicaciones y sin cronómetro. Se puede repetir. Las 125 variables restantes se utilizan en los concursos. El banco total consta de 141 variables aprobadas por el docente; se conservan los números originales y no se incluyen las 19 descartadas.

## Alcance técnico y privacidad

- El reloj y la puntuación se validan en el servidor. No es posible puntuar una respuesta dos veces ni después del límite de 60 segundos. La velocidad efectiva de respuesta depende de la conexión del participante y la carga del servidor. Prueba con tu grupo antes de utilizarlo en una evaluación oficial.
- Se trata de un piloto de aula para una única instancia de Streamlit. SQLite no sincroniza diferentes servidores. Si se precisa persistencia duradera o escalado a varias instancias, se recomienda migrar el almacenamiento a una base gestionada (por ejemplo, Supabase).
- La base se guarda en el directorio temporal del servidor y puede perderse tras reinicios o despliegues. Descarga los CSV al terminar. Las salas antiguas (más de 24 horas desde su creación) se eliminan al crear una nueva sala.
- No se solicita correo ni contraseña al alumnado. Se recomienda usar un alias. Los nombres y puntuaciones son visibles en el marcador; todas las respuestas son accesibles al profesor que creó la partida. El profesor queda identificado por su sesión de navegador, no por una cuenta autenticada.
- No recargues ni cierres la pestaña durante el concurso: la sesión del navegador contiene el identificador de acceso y la recarga podría impedir recuperar la sala. Crea otra partida si pierdes el acceso de profesor.
- La base no debe utilizarse para almacenar notas oficiales o información sensible.
- No se incluyen sonidos; el juego es silencioso para el aula.

## Ejecución local

Con Python 3.11 o 3.12:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Para ejecutar las pruebas automáticas de banco, puntuación, temporización, aislamiento de salas y respuestas concurrentes:

```bash
python -m unittest -v
```

## Estructura

- `app.py`: interfaz y módulos.
- `banco.txt`: variables con su ID original (formato ID|variable).
- `banco.py`: clasificación, explicaciones y secuencias equilibradas.
- `store.py`: sala, participantes, reloj, respuestas y marcador.
- `requirements.txt`: dependencia de Streamlit.
- `.streamlit/config.toml`: tema visual opcional.
- `test_store.py`: pruebas de lógica.
- `test_ui.py`: pruebas de dos sesiones mediante Streamlit AppTest.
