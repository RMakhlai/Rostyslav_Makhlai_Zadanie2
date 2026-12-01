"""Jednotkové a integračné testy pre Zadanie 2 – Python (Rostyslav Makhlai)."""

from __future__ import annotations

import math
import os
import tempfile
import tkinter as tk
import unittest

from app import CncAnalyticsApp
from calculations import (
    MACHINE_PRESETS,
    MATERIAL_PRESETS,
    VAT_MULTIPLIER,
    calc_cutting_force,
    calc_cutting_force_array,
    calc_operating_cost,
    calc_operating_cost_array,
    compute_statistics,
    export_dataset_csv,
    filter_pairs,
    generate_random_values,
    parse_float,
    parse_int,
    reverse_values,
    shuffle_values,
    sort_values,
)


class TestCalculations(unittest.TestCase):
    """Testy matematických funkcií, práce s poľom, filtrov a exportu."""

    def test_parse_float_and_int(self) -> None:
        self.assertAlmostEqual(parse_float("12.75"), 12.75)
        self.assertAlmostEqual(parse_float("  12,75  "), 12.75)
        self.assertAlmostEqual(parse_float("-3,5"), -3.5)

        for bad_float in ("", "   ", "abc", "nan", "inf", "-inf"):
            with self.subTest(bad_float=bad_float):
                with self.assertRaises(ValueError):
                    parse_float(bad_float)

        self.assertEqual(parse_int("60"), 60)
        self.assertEqual(parse_int("  50 "), 50)
        for bad_int in ("", "   ", "12.5", "xyz"):
            with self.subTest(bad_int=bad_int):
                with self.assertRaises(ValueError):
                    parse_int(bad_int)

    def test_generate_random_values_constraints(self) -> None:
        values = generate_random_values(50, 1.0, 12.0, seed=101)
        self.assertEqual(len(values), 50)
        self.assertTrue(all(1.0 <= v <= 12.0 for v in values))

        larger = generate_random_values(80, 0.5, 24.0, seed=202)
        self.assertEqual(len(larger), 80)
        self.assertTrue(all(0.5 <= v <= 24.0 for v in larger))

        with self.assertRaises(ValueError):
            generate_random_values(49, 1.0, 12.0)
        with self.assertRaises(ValueError):
            generate_random_values(50, 12.0, 1.0)
        with self.assertRaises(ValueError):
            generate_random_values(True, 1.0, 12.0)  # type: ignore[arg-type]

    def test_array_operations_immutability(self) -> None:
        original = [10.0, 2.5, 8.0, 4.0, 15.0]
        asc = sort_values(original, descending=False)
        desc = sort_values(original, descending=True)
        rev = reverse_values(original)
        shuf = shuffle_values(original, seed=7)

        self.assertEqual(original, [10.0, 2.5, 8.0, 4.0, 15.0])
        self.assertEqual(asc, [2.5, 4.0, 8.0, 10.0, 15.0])
        self.assertEqual(desc, [15.0, 10.0, 8.0, 4.0, 2.5])
        self.assertEqual(rev, [15.0, 4.0, 8.0, 2.5, 10.0])
        self.assertEqual(sorted(shuf), sorted(original))

    def test_filter_pairs(self) -> None:
        inputs = [float(i) for i in range(1, 16)]
        calcs = [float(i * 10) for i in range(1, 16)]  # mean = 80.0

        self.assertEqual(len(filter_pairs(inputs, calcs, "all")), 15)

        above = filter_pairs(inputs, calcs, "above_mean")
        self.assertTrue(all(item[2] >= 80.0 for item in above))
        self.assertEqual(len(above), 8)

        below = filter_pairs(inputs, calcs, "below_mean")
        self.assertTrue(all(item[2] < 80.0 for item in below))
        self.assertEqual(len(below), 7)

        top_10 = filter_pairs(inputs, calcs, "top_10")
        self.assertEqual(len(top_10), 10)
        self.assertEqual([item[2] for item in top_10], [150.0, 140.0, 130.0, 120.0, 110.0, 100.0, 90.0, 80.0, 70.0, 60.0])

        bottom_10 = filter_pairs(inputs, calcs, "bottom_10")
        self.assertEqual(len(bottom_10), 10)
        self.assertEqual([item[2] for item in bottom_10], [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0])

        with self.assertRaises(ValueError):
            filter_pairs(inputs, calcs, "unknown")

    def test_compute_statistics(self) -> None:
        stats = compute_statistics([10.0, 20.0, 30.0, 40.0])
        self.assertEqual(stats["count"], 4.0)
        self.assertAlmostEqual(stats["min"], 10.0)
        self.assertAlmostEqual(stats["max"], 40.0)
        self.assertAlmostEqual(stats["mean"], 25.0)
        self.assertAlmostEqual(stats["median"], 25.0)
        self.assertAlmostEqual(stats["std"], math.sqrt(125.0))
        self.assertAlmostEqual(stats["total"], 100.0)
        self.assertAlmostEqual(stats["range"], 30.0)

        with self.assertRaises(ValueError):
            compute_statistics([])

    def test_cutting_force_formula(self) -> None:
        # Fc = SirkaZaberu * HrubkaTriesky * ReznyOdpor
        self.assertAlmostEqual(calc_cutting_force(6.0, 0.25, 1800.0), 2700.0, places=6)
        self.assertAlmostEqual(calc_cutting_force(0.0, 0.25, 1800.0), 0.0, places=6)

        arr = calc_cutting_force_array([2.0, 4.0, 6.0], 0.2, 1500.0)
        self.assertEqual(len(arr), 3)
        self.assertAlmostEqual(arr[0], 600.0, places=6)
        self.assertAlmostEqual(arr[1], 1200.0, places=6)
        self.assertAlmostEqual(arr[2], 1800.0, places=6)

        with self.assertRaises(ValueError):
            calc_cutting_force(-1.0, 0.25, 1800.0)
        with self.assertRaises(ValueError):
            calc_cutting_force(6.0, 0.0, 1800.0)
        with self.assertRaises(ValueError):
            calc_cutting_force(6.0, 0.25, -500.0)

    def test_operating_cost_formula(self) -> None:
        # Naklady = VykonStroja * CasPrevadzky * CenaZaKwh * 1.20
        expected = 15.0 * 8.0 * 0.22 * VAT_MULTIPLIER
        self.assertAlmostEqual(calc_operating_cost(15.0, 8.0, 0.22), expected, places=6)
        self.assertAlmostEqual(calc_operating_cost(15.0, 0.0, 0.22), 0.0, places=6)

        arr = calc_operating_cost_array(10.0, [1.0, 2.5], 0.20)
        self.assertAlmostEqual(arr[0], 2.40, places=6)
        self.assertAlmostEqual(arr[1], 6.00, places=6)

        with self.assertRaises(ValueError):
            calc_operating_cost(0.0, 8.0, 0.22)
        with self.assertRaises(ValueError):
            calc_operating_cost(15.0, -2.0, 0.22)
        with self.assertRaises(ValueError):
            calc_operating_cost(15.0, 8.0, 0.0)

    def test_export_dataset_csv(self) -> None:
        inputs = [2.0, 4.0, 6.0]
        calcs = [900.0, 1800.0, 2700.0]
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "export.csv")
            export_dataset_csv(
                filepath=path,
                formula_title="Rezná sila Fc",
                input_header="Šírka záberu [mm]",
                output_header="Rezná sila [N]",
                input_values=inputs,
                calc_values=calcs,
            )
            self.assertTrue(os.path.exists(path))
            with open(path, "r", encoding="utf-8-sig") as f:
                lines = [line.strip() for line in f.readlines() if line.strip()]
            self.assertIn("Index;Šírka záberu [mm];Rezná sila [N]", lines)
            self.assertIn("1;2.0000;900.0000", lines)
            self.assertIn("3;6.0000;2700.0000", lines)


class TestCncAnalyticsGUI(unittest.TestCase):
    """Integračné testy tmavého grafického rozhrania Tkinter + Matplotlib."""

    def setUp(self) -> None:
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = CncAnalyticsApp(self.root)

    def tearDown(self) -> None:
        if self.root.winfo_exists():
            self.root.destroy()

    def test_initial_cutting_force_and_array_ops(self) -> None:
        self.assertEqual(self.app.active_mode, "cutting_force")
        self.assertGreaterEqual(len(self.app.input_values), 50)
        self.assertEqual(len(self.app.calculated_values), len(self.app.input_values))
        self.assertEqual(len(self.app.data_tree.get_children()), len(self.app.input_values))
        self.assertGreaterEqual(len(self.app.figure.axes), 2)
        self.assertIn("N", self.app.quick_result_var.get())
        self.assertIn("N", self.app.full_result_var.get())

        # Zoradenie ↑ a ↓, otočenie, premiešanie
        self.app.sort_array(descending=False)
        self.assertEqual(self.app.input_values, sorted(self.app.input_values))
        self.assertEqual(self.app.calculated_values, sorted(self.app.calculated_values))

        self.app.sort_array(descending=True)
        self.assertEqual(
            self.app.input_values, sorted(self.app.input_values, reverse=True)
        )

        before_reverse = list(self.app.input_values)
        self.app.reverse_array()
        self.assertEqual(self.app.input_values, list(reversed(before_reverse)))

        before_shuffle = list(self.app.input_values)
        self.app.shuffle_array()
        self.assertEqual(sorted(self.app.input_values), sorted(before_shuffle))

    def test_operating_cost_mode_presets_and_filters(self) -> None:
        # Predvoľba materiálu v režime rezná sila
        mat_name = "Nerezová oceľ (2400 N/mm²)"
        self.app.apply_preset(mat_name)
        self.assertEqual(
            parse_float(self.app.fixed_b_var.get()), MATERIAL_PRESETS[mat_name]
        )

        # Prepnutie na náklady stroja + predvoľba stroja
        self.app.switch_mode("operating_cost")
        self.assertEqual(self.app.active_mode, "operating_cost")
        self.assertGreaterEqual(len(self.app.input_values), 50)
        self.assertIn("€", self.app.quick_result_var.get())

        machine_name = "5-osová CNC frézka (22.0 kW)"
        self.app.apply_preset(machine_name)
        self.assertEqual(
            parse_float(self.app.fixed_a_var.get()), MACHINE_PRESETS[machine_name]
        )
        expected_first = calc_operating_cost(
            22.0, self.app.input_values[0], parse_float(self.app.fixed_b_var.get())
        )
        self.assertAlmostEqual(self.app.calculated_values[0], expected_first, places=6)

        # Filtre tabuľky
        for filter_key in ("above_mean", "below_mean", "top_10", "bottom_10", "all"):
            self.app.set_table_filter(filter_key)
            row_count = len(self.app.data_tree.get_children())
            if filter_key in ("top_10", "bottom_10"):
                self.assertEqual(row_count, 10)
            elif filter_key == "all":
                self.assertEqual(row_count, len(self.app.input_values))
            else:
                self.assertGreater(row_count, 0)

    def test_chart_styles_axes_and_mean_lines(self) -> None:
        for style_key in ("line_area", "bar_line", "scatter_trend"):
            self.app.set_chart_style(style_key)
            self.assertEqual(self.app.chart_style_var.get(), style_key)
            self.assertGreaterEqual(len(self.app.figure.axes), 2)

        self.app.dual_axis_var.set(False)
        self.app.update_chart()
        self.assertEqual(len(self.app.figure.axes), 1)

        self.app.show_mean_var.set(False)
        self.app.update_chart()
        self.assertEqual(len(self.app.figure.axes), 1)

        self.app.dual_axis_var.set(True)
        self.app.show_mean_var.set(True)
        self.app.update_chart()
        self.assertEqual(len(self.app.figure.axes), 2)

    def test_quick_and_full_calculators_with_history(self) -> None:
        initial_history = len(self.app.history_entries)

        # Režim cutting_force s desatinnou čiarkou
        self.app.fixed_a_var.set("0,4")
        self.app.fixed_b_var.set("2000")
        self.app.quick_input_var.set("5,5")
        self.app.calculate_quick()
        # 5.5 * 0.4 * 2000 = 4400 N
        self.assertIn("4400.00 N", self.app.quick_result_var.get())
        self.assertEqual(len(self.app.history_entries), initial_history + 1)

        # Prepnutie na operating_cost a plná 3-premenná kalkulačka
        self.app.switch_mode("operating_cost")
        self.app.full_var_1.set("20")
        self.app.full_var_2.set("5,5")
        self.app.full_var_3.set("0,25")
        self.app.calculate_full()
        # 20 * 5.5 * 0.25 * 1.20 = 33.00 €
        self.assertIn("33.00 €", self.app.full_result_var.get())
        self.assertEqual(len(self.app.history_entries), initial_history + 2)
        self.assertEqual(
            len(self.app.history_tree.get_children()), len(self.app.history_entries)
        )

        # CSV export priamo cez aplikáciu
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, "gui_export.csv")
            self.app.export_csv_to_path(csv_path)
            self.assertTrue(os.path.exists(csv_path))

    def test_2d_scroll_viewport(self) -> None:
        self.root.geometry("620x460")
        self.root.update()
        scrollregion = [
            float(val)
            for val in self.app.viewport_canvas.cget("scrollregion").split()
        ]
        self.assertEqual(len(scrollregion), 4)
        self.assertGreater(scrollregion[2], 620.0)
        self.assertGreater(scrollregion[3], 460.0)

        self.app.viewport_canvas.xview_moveto(0.5)
        self.app.viewport_canvas.yview_moveto(0.5)
        self.root.update()
        self.assertGreater(self.app.viewport_canvas.xview()[0], 0.0)
        self.assertGreater(self.app.viewport_canvas.yview()[0], 0.0)


if __name__ == "__main__":
    unittest.main()
