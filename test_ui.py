"""Prueba de dos sesiones Streamlit con el reloj adelantado en SQLite."""
import os, tempfile, time, sqlite3, unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest

def button(at, part):
    return next(b for b in at.button if part in b.label)

class UITest(unittest.TestCase):
    def test_sala_y_entrenamiento(self):
        with tempfile.TemporaryDirectory() as d:
            db=str(Path(d)/"test.sqlite")
            os.environ["STEVENS_DB"]=db
            from streamlit import cache_resource
            cache_resource.clear()
            app=str(Path(__file__).with_name("app.py"))
            def check(at):
                self.assertFalse(at.exception, [x.message for x in at.exception])
            h=AppTest.from_file(app,default_timeout=15).run();check(h)
            button(h,'Panel del profesor').click().run();check(h)
            code=h.session_state.room
            s=AppTest.from_file(app,default_timeout=15).run();check(s)
            button(s,'Entrar en el concurso').click().run();check(s)
            s.text_input[0].set_value('Alumno prueba')
            s.text_input[1].set_value(code)
            button(s,'Entrar en el concurso').click().run();check(s)
            self.assertEqual(s.session_state.view,'student')
            h.run();check(h)
            button(h,'Iniciar concurso').click().run();check(h)
            with sqlite3.connect(db) as conn:conn.execute('UPDATE rooms SET start=? WHERE code=?',(time.time()-1,code))
            s.run();check(s)
            button(s,'Nominal').click().run();check(s)
            self.assertTrue(any('VARIABLE 2' in v.value for v in s.markdown))
            h.run();check(h)
            with sqlite3.connect(db) as conn:conn.execute('UPDATE rooms SET start=? WHERE code=?',(time.time()-61,code))
            s.run();check(s);h.run();check(h)
            self.assertTrue(any('Clasificación final' in x.value for x in h.subheader))
            p=AppTest.from_file(app,default_timeout=15).run();check(p)
            button(p,'Entrenamiento').click().run();check(p)
            button(p,'Nominal').click().run();check(p)
            self.assertTrue(any('Siguiente' in b.label for b in p.button))
            button(p,'Siguiente').click().run();check(p)
            self.assertEqual(p.session_state.practice_idx,1)

if __name__=="__main__": unittest.main()
