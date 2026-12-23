"""Stevens Challenge · Entrenamiento y concurso multijugador."""
import csv
import html
import hashlib
import hmac
import time
import io
import math
import os
from pathlib import Path
import tempfile
import streamlit as st
from banco import BANK, SCALES, GENERAL, sequence
from store import Store, GameError, DURATION

st.set_page_config(page_title="Stevens Challenge", page_icon="⏱️", layout="centered", initial_sidebar_state="collapsed")
st.markdown("""
<style>
.stApp{background:#101d31;color:#f1f5ff}
[data-testid="stHeader"]{background:transparent}
.block-container{max-width:760px;padding-top:1.9rem;padding-bottom:2rem}
h1,h2,h3,p,label,[data-testid="stMetricLabel"],[data-testid="stMetricValue"]{color:#f1f5ff!important}
[data-testid="stCaptionContainer"] p{color:#b4c4db!important}
[data-testid="stTextInput"] input{background:#21344e;color:#f1f5ff;border:1px solid #455b79}
.stButton>button,.stFormSubmitButton>button,.stDownloadButton>button{width:100%;border:1px solid #4f657f;background:#243953;color:#f5f8ff;border-radius:12px;min-height:48px;font-weight:650;transition:background .15s}
.stButton>button:hover,.stFormSubmitButton>button:hover,.stDownloadButton>button:hover{background:#30516d;color:white;border-color:#70dfc4}
button[kind="primary"]{background:#64e3c2!important;color:#10273d!important;border-color:#64e3c2!important}
button:focus-visible{outline:3px solid #ffd181!important}
.brand{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #30445e;padding:4px 0 16px;margin-bottom:12px}
.brand-name{font-size:28px;font-weight:850;letter-spacing:-.7px;color:#f7fbff;line-height:1.05}
.brand-sub{font-size:11px;color:#70e1c4;font-weight:750;letter-spacing:2px;margin-top:6px}
.mark{color:#70e1c4;font-size:26px;font-weight:800}
.hero{font-size:clamp(23px,5vw,36px);line-height:1.25;color:#f5f8ff;font-weight:740;margin:0;text-wrap:balance}
.question{background:#243953;border:1px solid #3c526e;border-radius:18px;padding:22px 18px;text-align:center;margin:8px 0 12px}
.kicker{font-size:12px;color:#adc2df;letter-spacing:1px;margin-bottom:8px}
.clock{display:flex;flex-direction:column;align-items:center;margin:0 0 1px}
.ring{width:105px;height:105px;border-radius:50%;display:grid;place-items:center}
.ring-inner{width:89px;height:89px;border-radius:50%;background:#101d31;display:flex;flex-direction:column;align-items:center;justify-content:center}
.ring-number{font-variant-numeric:tabular-nums;font-weight:850;font-size:36px;color:white;line-height:1}
.ring-label{font-size:10px;color:#b5c8e1;letter-spacing:.8px;margin-top:5px}
.scoreline{display:flex;justify-content:space-between;align-items:center;color:#c5d5e9;font-size:14px;margin:6px 0}
.scoreline strong{color:#70e1c4;font-size:21px;font-variant-numeric:tabular-nums}
.code{font-size:clamp(38px,9vw,66px);font-weight:850;letter-spacing:.13em;color:#6ee7d2;text-align:center;padding:14px 0;font-variant-numeric:tabular-nums}
.board{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
.board th{color:#b5c8e1;text-align:right;font-size:12px;padding:10px 6px}
.board th:nth-child(2){text-align:left}
.board td{border-top:1px solid #31445e;padding:12px 6px;text-align:right;color:#eef6ff}
.board td:nth-child(2){text-align:left;overflow-wrap:anywhere;max-width:220px}
.board .points{color:#6ee7d2;font-weight:780}
.detail{color:#b5c8e1;padding:6px 0;font-size:13px}
[data-testid="stAlert"] p{color:#f1f5ff!important}
@media(max-width:500px){.block-container{padding-top:1.1rem;padding-left:1rem;padding-right:1rem}.question{padding:16px 12px}.ring{width:90px;height:90px}.ring-inner{width:76px;height:76px}.ring-number{font-size:30px}.stButton>button{min-height:44px}.brand-name{font-size:23px}.board td,.board th{font-size:12px}}
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def get_store():
    # Una base de datos local compartida por todas las sesiones del mismo servidor.
    path=os.environ.get("STEVENS_DB", str(Path(tempfile.gettempdir())/"stevens-challenge-v1.sqlite3"))
    return Store(path)

db=get_store()
ss=st.session_state
ss.setdefault("view","home")

def go(view):
    ss.view=view
    st.rerun()

def home():
    for key in ["room","token","role","practice_order","practice_idx","practice_correct","practice_last","practice_choice"]:
        ss.pop(key,None)
    ss.pop("teacher_auth",None)
    ss.pop("teacher_password_input",None)
    ss.pop("teacher_error",None)
    go("home")

def brand():
    st.markdown('<div class="brand"><div><div class="brand-name">STEVENS</div><div class="brand-sub">CONTRARRELOJ</div></div><div class="mark">⏱</div></div>',unsafe_allow_html=True)

def question_card(q, label):
    st.markdown(f'<div class="question"><div class="kicker">{html.escape(label)}</div><div class="hero">{html.escape(q["variable"])}</div></div>', unsafe_allow_html=True)

def timer(seconds,total=DURATION):
    seconds=max(0,min(total,seconds))
    pct=100*seconds/total
    color="#ffca75" if seconds<=10 else "#64e3c2"
    st.markdown(f'<div class="clock"><div class="ring" role="timer" aria-label="{seconds} segundos" style="background:conic-gradient({color} {pct}%, #30445e 0)"><div class="ring-inner"><div class="ring-number">{seconds:02}</div><div class="ring-label">SEGUNDOS</div></div></div></div>',unsafe_allow_html=True)

def new_practice():
    ss.practice_order=sequence(True)
    ss.practice_idx=0
    ss.practice_correct=0
    ss.practice_last=None
    ss.view="practice"

def practice_answer(scale):
    if ss.practice_last is not None: return
    q=BANK[ss.practice_order[ss.practice_idx]]
    ss.practice_last=(scale==q["scale"])
    ss.practice_choice=scale
    ss.practice_correct+=int(ss.practice_last)

def practice():
    order=ss.practice_order; idx=ss.practice_idx
    if idx>=len(order):
        st.subheader("Entrenamiento completado")
        st.metric("Aciertos",f"{ss.practice_correct} / {len(order)}")
        st.button("Volver a practicar",type="primary",on_click=new_practice)
        if st.button("Inicio"): home()
        return
    st.caption(f"Entrenamiento · {idx+1} de {len(order)} · Sin cronómetro")
    st.progress(idx/len(order))
    q=BANK[order[idx]]
    question_card(q,"CLASIFICA LA VARIABLE")
    for s in SCALES:
        st.button(s,key=f"practice_{idx}_{s}",disabled=ss.practice_last is not None,
                  on_click=practice_answer,args=(s,),use_container_width=True)
    if ss.practice_last is not None:
        if ss.practice_last: st.success("¡Correcto! "+q["explanation"])
        else: st.error(f"Tu respuesta: {ss.practice_choice}. Correcta: {q['scale']}. {q['explanation']}")
        if st.button("Siguiente →",type="primary"):
            ss.practice_idx+=1;ss.practice_last=None;st.rerun()
    with st.expander("Recordar las cuatro escalas"):
        for s in SCALES: st.markdown(f"**{s}:** {GENERAL[s]}")
    if st.button("Volver al inicio"): home()

def join_room():
    try:
        code=ss.join_code.strip()
        token=db.join(code,ss.join_name)
        ss.room=code;ss.token=token;ss.role="student";ss.view="student"
        ss.pop("join_error",None)
    except GameError as e: ss.join_error=str(e)

def enter():
    st.subheader("Entra en una partida")
    with st.form("join"):
        st.text_input("Nombre o alias",max_chars=28,key="join_name")
        st.text_input("Código de seis cifras",max_chars=6,key="join_code")
        st.form_submit_button("Entrar en el concurso",type="primary",on_click=join_room)
    if ss.get("join_error"): st.error(ss.pop("join_error"))
    st.caption("El nombre se muestra en el marcador. Puedes utilizar un alias.")
    if st.button("Volver"): home()

def respond(idx,scale):
    db.answer(ss.room,ss.token,idx,scale)

def rank_table(players):
    if not players:
        st.info("Aún no hay participantes.")
        return
    rows=[]; previous=None; place=0
    for i,p in enumerate(players,1):
        key=(p["score"],p["correct"])
        if key!=previous: place=i;previous=key
        rows.append(f'<tr><td>{place}</td><td>{html.escape(p["name"])}</td><td>{p["correct"]}</td><td>{p["wrong"]}</td><td class="points">{p["score"]}</td></tr>')
    st.markdown('<table class="board"><thead><tr><th>Pos.</th><th>Participante</th><th>✓</th><th>✗</th><th>Puntos</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table>',unsafe_allow_html=True)

def safe_csv_cell(value):
    # Evita que nombres aportados por usuarios se interpreten como fórmulas.
    value=str(value)
    return "'"+value if value.lstrip().startswith(("=","+","-","@","\t","\r")) else value

def csv_report(players, answers):
    f=io.StringIO()
    w=csv.writer(f,delimiter=";")
    w.writerow(["Participante","Puntos","Aciertos","Errores","Respondidas"])
    for p in players:
        w.writerow([safe_csv_cell(p["name"]),p["score"],p["correct"],p["wrong"],p["total"]])
    return f.getvalue().encode("utf-8-sig")

def detail_report(answers):
    f=io.StringIO();w=csv.writer(f,delimiter=";")
    w.writerow(["Participante","Orden","ID","Variable","Escala correcta","Respuesta","Acierto"])
    for a in answers:
        q=BANK[a["question"]]
        w.writerow([safe_csv_cell(a["name"]),a["idx"]+1,q["id"],q["variable"],q["scale"],a["choice"],a["correct"]])
    return f.getvalue().encode("utf-8-sig")

def diagnosis(answers):
    st.subheader("Resultados por escala")
    for scale in SCALES:
        subset=[a for a in answers if BANK[a["question"]]["scale"]==scale]
        good=sum(a["correct"] for a in subset)
        st.write(f"**{scale}** · {good}/{len(subset)} aciertos"+(f" ({good/len(subset):.1%})" if subset else " · sin respuestas"))
        if subset: st.progress(good/len(subset))
    errors={}
    for a in answers:
        if not a["correct"]: errors[a["question"]]=errors.get(a["question"],0)+1
    if errors:
        with st.expander("Variables con más errores"):
            for qid,n in sorted(errors.items(),key=lambda x:-x[1])[:10]:
                q=BANK[qid];st.write(f"**{n} error(es)** — {q['variable']} ({q['scale']})")

@st.fragment(run_every=1.0)
def student_live():
    try: data=db.snapshot(ss.room,ss.token)
    except GameError as e:
        st.error(str(e))
        if st.button("Inicio"): home()
        return
    phase=data["phase"]
    st.caption(f"{data['name']} · Partida {ss.room}")
    if phase=="waiting":
        st.subheader("¡Estás dentro!")
        st.info("Espera a que el profesor inicie la competición.")
        if st.button("Salir de la sala"):
            db.leave(ss.room,ss.token);home()
        return
    if phase=="countdown":
        timer(math.ceil(data["start"]-data["now"]),3)
        st.subheader("¡Prepárate!")
        return
    correct,wrong=data["correct"],data["wrong"];score=100*correct-50*wrong
    if phase=="finished":
        st.subheader("Tiempo terminado")
        st.metric("Puntuación final",score)
        a,b=st.columns(2);a.metric("Aciertos",correct);b.metric("Errores",wrong)
        if data["answers"]:
            with st.expander("Revisar mis respuestas"):
                for ans in data["answers"]:
                    q=BANK[ans["question"]]
                    st.write(("✅" if ans["correct"] else "❌")+" "+q["variable"])
                    st.caption(f"Tu respuesta: {ans['choice']} · Correcta: {q['scale']} · {q['explanation']}")
        st.caption("El profesor mostrará la clasificación colectiva.")
        if st.button("Volver al inicio"): home()
        return
    timer(math.ceil(data["start"]+DURATION-data["now"]))
    st.markdown(f'<div class="scoreline"><span>✓ {correct} aciertos · ✗ {wrong} errores · Racha {data["streak"]}</span><strong>{score} pt</strong></div>',unsafe_allow_html=True)
    if data["question"] is None:
        st.success("Has completado todas las variables. Espera al final del concurso.")
        return
    idx=data["idx"];q=BANK[data["question"]]
    question_card(q,f"VARIABLE {idx+1}")
    # Identificador específico de pregunta: una doble pulsación nunca puntúa dos veces.
    for scale in SCALES:
        st.button(scale,key=f"c_{idx}_{scale}",on_click=respond,args=(idx,scale),use_container_width=True)
    if data["last"] is not None:
        st.caption("✓ Última respuesta: acierto" if data["last"] else "✗ Última respuesta: error")

def teacher_password():
    """Nunca enviar la contraseña al cliente ni incluirla en GitHub."""
    try:
        password=st.secrets["PROFESSOR_PASSWORD"]
    except (KeyError, FileNotFoundError):
        return None
    return password if isinstance(password,str) and len(password)>=12 else None

def teacher_authenticated():
    password=teacher_password()
    marker=ss.get("teacher_auth")
    if password is None or not isinstance(marker,str):
        return False
    return hmac.compare_digest(marker,hashlib.sha256(password.encode("utf-8")).hexdigest())

def authenticate_teacher():
    # Callback: la entrada se elimina de la sesión después de validarla.
    entered=ss.pop("teacher_password_input","")
    ss.pop("teacher_auth",None)
    ss.pop("teacher_error",None)
    password=teacher_password()
    if password is None:
        ss.teacher_error="El acceso del profesor todavía no está configurado."
        return
    if time.time()<ss.get("teacher_retry_after",0):
        ss.teacher_error="Demasiados intentos. Espera 30 segundos y vuelve a probar."
        return
    if not hmac.compare_digest(entered.encode("utf-8"),password.encode("utf-8")):
        attempts=ss.get("teacher_attempts",0)+1
        if attempts>=5:
            ss.teacher_retry_after=time.time()+30
            attempts=0
        ss.teacher_attempts=attempts
        ss.teacher_error="Contraseña incorrecta."
        return
    ss.teacher_attempts=0
    ss.pop("teacher_retry_after",None)
    ss.teacher_auth=hashlib.sha256(password.encode("utf-8")).hexdigest()
    ss.view="teacher_ready"

def teacher_login():
    st.subheader("🔒 Acceso del profesor")
    if teacher_password() is None:
        st.info("Acceso del profesor pendiente de configuración. El entrenamiento y la entrada del alumnado siguen disponibles.")
    else:
        with st.form("teacher_login"):
            st.text_input("Contraseña del profesor",type="password",key="teacher_password_input")
            st.form_submit_button("Acceder",type="primary",on_click=authenticate_teacher)
        if ss.get("teacher_error"):
            st.error(ss.pop("teacher_error"))
    if st.button("Volver al inicio"): home()

def teacher_ready():
    if not teacher_authenticated():
        go("teacher_login")
    st.subheader("Panel del profesor")
    st.caption("Acceso privado · Sesión iniciada")
    st.button("Crear partida",type="primary",on_click=create_host)
    if st.button("Cerrar sesión"): home()

def create_host():
    if not teacher_authenticated():
        ss.view="teacher_login"
        return
    try:
        code,host=db.create()
        ss.room=code; ss.token=host; ss.role="host";ss.view="host"
    except GameError as e: st.error(str(e))

def start_room():
    if not teacher_authenticated():
        ss.host_error="Debes identificarte como profesor."
        return
    try: db.start(ss.room,ss.token)
    except GameError as e: ss.host_error=str(e)

@st.fragment(run_every=1.5)
def host_live():
    if not teacher_authenticated():
        for key in ("teacher_auth","room","token","role"):
            ss.pop(key,None)
        go("teacher_login")
    try: data=db.snapshot(ss.room,ss.token,host=True)
    except GameError as e:
        st.error(str(e))
        if st.button("Inicio"): home()
        return
    phase=data["phase"];players=data["players"]
    st.caption("Panel del profesor")
    if phase=="waiting":
        st.markdown(f'<div style="text-align:center;color:#b5c8e1">CÓDIGO DE LA PARTIDA</div><div class="code">{ss.room}</div>',unsafe_allow_html=True)
        st.info(f"{len(players)} participante(s) conectados. Proyecta el código: deben entrar en esta misma aplicación.")
        if not players: st.caption("Esperando participantes…")
        else:
            for p in players: st.write("●  "+p["name"])
        st.button("Iniciar concurso · 60 segundos",type="primary",disabled=not players,on_click=start_room)
        if ss.get("host_error"): st.error(ss.pop("host_error"))
        if st.button("Volver al inicio"): home()
        return
    if phase=="countdown":
        timer(math.ceil(data["start"]-data["now"]),3)
        st.subheader("¡Comienza la carrera!")
        return
    if phase=="active":
        timer(math.ceil(data["start"]+DURATION-data["now"]))
        st.subheader("Marcador en directo")
        rank_table(players)
        return
    st.subheader("🏆 Clasificación final")
    rank_table(players)
    st.caption("Desempate: más aciertos. Si los puntos y aciertos coinciden, se comparte la posición.")
    diagnosis(data["answers"])
    st.download_button("Descargar clasificación (CSV)",csv_report(players,data["answers"]),file_name=f"clasificacion-{ss.room}.csv",mime="text/csv")
    st.download_button("Descargar todas las respuestas (CSV)",detail_report(data["answers"]),file_name=f"respuestas-{ss.room}.csv",mime="text/csv")
    if st.button("Crear otra partida",type="primary"): create_host();st.rerun()
    if st.button("Volver al inicio"): home()

brand()
if ss.view=="home":
    st.markdown('<div class="question"><div class="hero">¿Cuántas variables puedes clasificar en 60 segundos?</div></div>',unsafe_allow_html=True)
    st.button("⚡ Entrar en el concurso",type="primary",on_click=lambda: ss.update(view="enter"))
    st.button("🎯 Entrenamiento",on_click=new_practice)
    st.caption("Practica las cuatro escalas sin límite de tiempo.")
    st.divider()
    st.button("🔒 Acceso del profesor",on_click=lambda: ss.update(view="teacher_login"))
    st.caption("Usa un nombre o alias. Los resultados se comparten con el profesor y el marcador del grupo.")
elif ss.view=="teacher_login": teacher_login()
elif ss.view=="teacher_ready": teacher_ready()
elif ss.view=="enter": enter()
elif ss.view=="practice": practice()
elif ss.view=="student": student_live()
elif ss.view=="host": host_live()
