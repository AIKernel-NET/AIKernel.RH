"""Exercise the actual Lean guard with valid and deliberately unsound sources."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
GUARD = ROOT / "scripts" / "check_lean_proofs.lean"
sys.path.insert(0, str(ROOT / "scripts"))
from check_lean_proofs import lean_environment


class ProofGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lean, cls.environment = lean_environment()

    def check_source(self, source, diagnostic=None):
        with tempfile.TemporaryDirectory(prefix="rh-proof-guard-") as directory:
            path = Path(directory) / "GuardFixture.lean"
            path.write_text(source, encoding="utf-8")
            result = subprocess.run(
                [self.lean, "--run", str(GUARD), "GuardFixture", str(path)],
                cwd=ROOT / "lean", capture_output=True, text=True, encoding="utf-8",
                env=self.environment, errors="replace", timeout=120,
            )
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0 if diagnostic is None else 1, output)
        self.assertIn(diagnostic or "Proof guard passed:", output)

    def test_proved_theorem(self):
        self.check_source("theorem sound : True := by trivial\n")

    def test_comments_and_strings_are_not_declarations(self):
        self.check_source('''-- axiom bad : False
/- sorry /- admit -/ axiom -/
def text : String := "sorry admit axiom"
def raw : String := r#"axiom x : False; sorry"#
theorem sound : True := by trivial
''')

    def test_foundational_axioms_remain_usable(self):
        self.check_source("theorem excludedMiddle (p : Prop) : p ∨ ¬p := Classical.em p\n")

    def test_external_function_declaration_is_not_an_axiom(self):
        self.check_source('@[extern "rh_guard_fixture"] opaque externalFunction : UInt64 → UInt64\n')

    def test_unused_axiom(self):
        self.check_source("axiom unused : False\ntheorem sound : True := by trivial\n", "forbidden local axiom: unused")

    def test_private_namespaced_axiom(self):
        self.check_source("namespace Hidden\nprivate axiom unchecked : False\nend Hidden\n", "forbidden local axiom:")

    def test_macro_generated_axiom(self):
        self.check_source('import Lean\nmacro "addUnchecked" : command => `(axiom unchecked : False)\naddUnchecked\n', "forbidden local axiom:")

    def test_term_sorry(self):
        self.check_source("theorem unchecked : False := sorry\n", "declaration uses `sorry`")

    def test_tactic_sorry(self):
        self.check_source("theorem unchecked : False := by sorry\n", "declaration uses `sorry`")

    def test_tactic_admit(self):
        self.check_source("theorem unchecked : False := by admit\n", "declaration uses `sorry`")

    def test_anonymous_example(self):
        self.check_source("example : False := by sorry\n", "declaration uses `sorry`")

    def test_direct_sorry_axiom(self):
        self.check_source("theorem unchecked : False := sorryAx False false\n", "declaration uses `sorry`")

    def test_macro_generated_sorry(self):
        self.check_source('import Lean\nmacro "uncheckedProof" : term => `(sorry)\ntheorem unchecked : False := uncheckedProof\n', "declaration uses `sorry`")

    def test_warning_option_does_not_disable_guard(self):
        self.check_source("set_option warningAsError false\ntheorem unchecked : False := by sorry\n", "declaration uses `sorry`")

    def test_warning_suppression_does_not_hide_admitted_theorem(self):
        self.check_source("#guard_msgs (drop warning) in\ntheorem unchecked : False := by sorry\n", "forbidden admitted declaration: unchecked")

    def test_elaboration_errors_fail(self):
        self.check_source("theorem unchecked : False := True.intro\n", "error:")


if __name__ == "__main__":
    unittest.main()
