import json, subprocess, sys, tempfile, unittest
from pathlib import Path
from core import evaluate, digest

HERE=Path(__file__).resolve().parent
CASES=json.loads((HERE/"cases.json").read_text(encoding="utf-8"))
class ContractTests(unittest.TestCase):
    def check_case(self, index):
        value, expected=CASES[index]
        if expected is None:
            with self.assertRaises((ValueError,TypeError,KeyError)):
                evaluate(value)
        else:
            result=evaluate(value)
            self.assertIsInstance(result,dict)
            for key, item in expected.items():
                self.assertEqual(result[key],item,key)
    def test_cli_example(self):
        p=subprocess.run([sys.executable,str(HERE/"tool.py"),str(HERE/"example.json")],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(p.stdout),evaluate(CASES[0][0]))
    def test_invalid_json_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.json"; p.write_text('{"a":1,"a":2}')
            out=subprocess.run([sys.executable,str(HERE/"tool.py"),str(p)],capture_output=True,text=True)
            self.assertEqual(out.returncode,2); self.assertFalse(out.stdout)
    def test_unknown_field(self):
        data=dict(CASES[0][0]); data["unknown_field_zz"]=True
        with self.assertRaises(ValueError): evaluate(data)
def make_case(index):
    def run(self): self.check_case(index)
    return run
for index in range(len(CASES)):
    setattr(ContractTests,f"test_case_{index+1:02d}",make_case(index))

class StatefulTests(unittest.TestCase):
    def test_partial_receipt_and_cooldown(self):
        d=dict(CASES[0][0]); first=evaluate(d)
        d["previous"]={"digest":first["digest"],"attempt":100,"accepted":["desktop"]}
        d["now"]=110
        self.assertEqual(evaluate(d)["send"],[])
        d["now"]=130
        self.assertEqual(evaluate(d)["send"],["push"])
        d["previous"]["accepted"].append("push")
        self.assertEqual(evaluate(d)["send"],[])
    def test_alert_digest_order(self):
        d=dict(CASES[0][0]); d["alerts"]=["b","a"]; x=evaluate(d)
        d["alerts"].reverse()
        self.assertEqual(x["digest"],evaluate(d)["digest"])
