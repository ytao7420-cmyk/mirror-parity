from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "contracts" / "mirror_parity.py"

sys.modules.pop("genlayer", None)
sys.modules["genlayer"] = importlib.import_module("fake_genlayer")
from fake_genlayer import gl, reset_stub  # noqa: E402

spec = importlib.util.spec_from_file_location("mirror_parity", CONTRACT_PATH)
module = importlib.util.module_from_spec(spec)
sys.modules["mirror_parity"] = module
assert spec.loader is not None
spec.loader.exec_module(module)
MirrorParity = module.MirrorParity
CONSENSUS_PRINCIPLE = module.CONSENSUS_PRINCIPLE

LEFT = "https://spdx.org/licenses/MIT.html"
RIGHT = "https://opensource.org/license/mit"
OTHER = "https://spdx.org/licenses/GPL-3.0-only.html"
FACT = "Both pages present the MIT license as a short permissive notice-style grant."


def decision_json(verdict: str, **fields: str) -> str:
    return json.dumps({
        "verdict": verdict,
        "left_quote": fields.get("left_quote", "Permission is hereby granted"),
        "right_quote": fields.get("right_quote", "Permission is hereby granted"),
        "rationale": fields.get("rationale", "The fetched texts support this verdict."),
    })


class MirrorParityTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_stub()
        gl.nondet.web.pages = {
            LEFT: "MIT License. Permission is hereby granted, free of charge, to any person obtaining a copy.",
            RIGHT: "MIT License. Permission is hereby granted, free of charge, to any person obtaining a copy.",
            OTHER: "GNU GENERAL PUBLIC LICENSE Version 3. Copyleft obligations apply.",
        }
        self.contract = MirrorParity()
        self.contract.__init__()

    def test_open_and_adjudicate(self) -> None:
        self.contract.open_case(FACT, LEFT, RIGHT)
        gl.nondet.next_prompt_result = decision_json("EQUIVALENT")
        self.contract.adjudicate("mp-1")
        self.assertEqual(self.contract.get_case("mp-1")["verdict"], "EQUIVALENT")
        self.assertEqual(self.contract.get_case("mp-1")["consensus_principle"], CONSENSUS_PRINCIPLE)

    def test_verdict_from_consensus(self) -> None:
        self.contract.open_case(FACT, LEFT, RIGHT)
        gl.nondet.next_prompt_result = decision_json("DIVERGENT", rationale="Validators agreed the pages diverge.")
        self.contract.adjudicate("mp-1")
        self.assertEqual(self.contract.get_case("mp-1")["verdict"], "DIVERGENT")

    def test_rejects_same_url(self) -> None:
        with self.assertRaises(Exception):
            self.contract.open_case(FACT, LEFT, LEFT)


if __name__ == "__main__":
    unittest.main()
