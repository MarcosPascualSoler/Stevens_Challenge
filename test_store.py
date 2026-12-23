import unittest, tempfile, time
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from banco import BANK, PRACTICE, SCALES, sequence
from store import Store, GameError

REMOVED={66,77,76,79,95,96,100,103,106,107,108,109,111,112,113,114,115,119,153}

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.store=Store(Path(self.tmp.name)/"test.sqlite")
        self.code,self.host=self.store.create()
    def tearDown(self):
        self.tmp.cleanup()
    def test_bank(self):
        self.assertEqual(set(BANK),set(range(1,161))-REMOVED)
        self.assertEqual(Counter(q["scale"] for q in BANK.values()),dict(zip(SCALES,[40,36,26,39])))
        seq=sequence()
        self.assertEqual(set(seq),set(BANK)-PRACTICE)
        self.assertEqual(len(seq),len(set(seq)))
        self.assertEqual(set(sequence(True)),PRACTICE)
        for i in range(0,88,4):
            self.assertEqual({BANK[q]["scale"] for q in seq[i:i+4]},set(SCALES))
    def test_session_and_scoring(self):
        a=self.store.join(self.code,"María")
        b=self.store.join(self.code,"Pablo")
        with self.assertRaises(GameError): self.store.join(self.code," MARÍA ")
        with self.assertRaises(GameError): self.store.start(self.code,a)
        self.assertFalse(self.store.answer(self.code,a,0,"Nominal"))
        self.store.start(self.code,self.host)
        self.assertEqual(self.store.snapshot(self.code,a)["phase"],"countdown")
        self.assertFalse(self.store.answer(self.code,a,0,"Nominal"))
        with self.assertRaises(GameError): self.store.join(self.code,"Otro")
        with self.store.db(True) as c:
            c.execute("UPDATE rooms SET start=? WHERE code=?",(time.time()-1,self.code))
        qa=self.store.snapshot(self.code,a)["question"]
        qb=self.store.snapshot(self.code,b)["question"]
        self.assertEqual(qa,qb)
        right=BANK[qa]["scale"]
        wrong=next(s for s in SCALES if s!=right)
        # Multiple arrivals of the same click: exactly one counted.
        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes=list(pool.map(lambda _:self.store.answer(self.code,a,0,right),range(16)))
        self.assertEqual(sum(outcomes),1)
        self.assertTrue(self.store.answer(self.code,b,0,wrong))
        self.assertFalse(self.store.answer(self.code,a,0,right))
        board=self.store.snapshot(self.code,self.host,True)
        self.assertEqual([p["score"] for p in board["players"]],[100,-50])
        self.assertEqual(board["answers"],[])
        with self.store.db(True) as c:
            c.execute("UPDATE rooms SET start=? WHERE code=?",(time.time()-61,self.code))
        self.assertFalse(self.store.answer(self.code,a,1,right))
        board=self.store.snapshot(self.code,self.host,True)
        self.assertEqual(board["phase"],"finished")
        self.assertEqual(len(board["answers"]),2)
        self.assertEqual(len(self.store.snapshot(self.code,a)["answers"]),1)
        with self.assertRaises(GameError): self.store.snapshot(self.code,a,True)
    def test_multiple_rooms_and_leave(self):
        a=self.store.join(self.code,"Alex")
        code2,host2=self.store.create()
        b=self.store.join(code2,"Alex")
        self.assertFalse(self.store.answer(self.code,b,0,"Nominal"))
        self.store.leave(self.code,a)
        self.assertEqual(len(self.store.snapshot(self.code,self.host,True)["players"]),0)
        self.assertEqual(len(self.store.snapshot(code2,host2,True)["players"]),1)

if __name__=="__main__":
    unittest.main()
