"""Build and test each RTL module on its own (Icarus + cocotb)."""
import sys
from pathlib import Path

from cocotb_tools.check_results import get_results
from cocotb_tools.runner import get_runner

HERE = Path(__file__).resolve().parent
SRC = HERE.parent.parent / "src"
BUILD = HERE.parent / "sim_build"

failed = 0
for unit in ("counter", "shift_reg", "gpio", "timer", "loader"):
    sim = get_runner("icarus")
    sim.build(sources=[SRC / f"{unit}.v"], hdl_toplevel=unit,
              build_dir=BUILD / f"unit_{unit}", timescale=("1ns", "1ps"), always=True)
    results = sim.test(hdl_toplevel=unit, test_module="unit_tests", testcase=unit,
                       test_dir=HERE, build_dir=BUILD / f"unit_{unit}",
                       results_xml=str(BUILD / f"unit_{unit}.xml"))
    n, bad = get_results(results)
    print(f"{unit}: {'PASS' if n and not bad else 'FAIL'}")
    failed += bool(bad or not n)
sys.exit(bool(failed))
