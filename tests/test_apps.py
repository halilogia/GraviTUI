"""GraviTUI Monorepo Apps Suite Unit Tests."""
import json
import os
import random
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import apps.rpg_dice
import apps.office_manager
import apps.monopoly

from gravitui import (
    Buffer,
    MOUSE_OFF,
    MOUSE_ON,
    Scrollbar,
    TextInput,
    TextInputState,
    char_width,
    parse_sgr_mouse,
    str_width,
)
from apps.rpg_dice.mechanics import roll_check, RollMode, DICE_TYPES, CheckResult
from apps.rpg_dice.dice_engine import build_shape
from apps.office_manager.simulation import Simulation, UPGRADES
from apps.office_manager.worker import Worker, State, Role
from apps.monopoly.board_data import TILES, Group, GROUP_RGB, Kind
from apps.monopoly.monopoly_game import Game
from apps.claude_agent_tree.state.store import AppStore
from apps.claude_agent_tree.tui.dashboard import render_dashboard, build_dashboard_layout
from apps.claude_agent_tree.test_agent_tree import (
    TestZeroDependencies,
    TestAppStoreLiveState,
    TestDashboardRendering,
)
from run_hub import ITEMS


class TestRpgDiceApp(unittest.TestCase):
    def test_dice_types(self):
        self.assertIn(20, DICE_TYPES)
        self.assertIn(100, DICE_TYPES)

    def test_roll_check(self):
        res = roll_check(20, 15, RollMode.NORMAL, [], random.Random(42))
        self.assertIsInstance(res, CheckResult)
        self.assertTrue(1 <= res.natural <= 20)

    def test_build_shape(self):
        shape = build_shape(20)
        self.assertEqual(len(shape.faces), 20)
        self.assertGreater(len(shape.verts), 0)


class TestOfficeManagerApp(unittest.TestCase):
    def test_simulation_init(self):
        sim = Simulation(seed=123)
        self.assertEqual(len(sim.workers), 6)
        self.assertGreater(len(sim.projects), 0)

    def test_worker_state(self):
        sim = Simulation(seed=123)
        w = sim.workers[0]
        self.assertIn(w.state.name, ["WORKING", "COFFEE_RUN", "LOUNGE", "SLEEPING", "STRESSED"])

    def test_upgrades_exist(self):
        self.assertGreater(len(UPGRADES), 0)


class TestMonopolyApp(unittest.TestCase):
    def test_tiles_count(self):
        self.assertEqual(len(TILES), 40)
        self.assertEqual(TILES[0].kind, Kind.GO)
        self.assertEqual(TILES[10].kind, Kind.JAIL)

    def test_property_groups(self):
        self.assertIn(Group.ORANGE, GROUP_RGB)
        self.assertIn(Group.DARK_BLUE, GROUP_RGB)

    def test_game_init(self):
        game = Game([("Player 1", False), ("Player 2", False)], seed=42)
        self.assertEqual(len(game.players), 2)
        self.assertEqual(game.players[0].cash, 1500)
        self.assertEqual(game.current, 0)
        self.assertEqual(game.round_no, 1)
        self.assertFalse(game.over)


class TestRunHub(unittest.TestCase):
    def test_items_integrity(self):
        self.assertGreaterEqual(len(ITEMS), 11)
        ids = set()
        nums = set()
        for it in ITEMS:
            self.assertIn(it["category"], ("apps", "examples"))
            self.assertTrue(os.path.exists(it["path"]), f"Dosya bulunamadi: {it['path']}")
            self.assertNotIn(it["id"], ids, f"Mukerrer ID: {it['id']}")
            self.assertNotIn(it["num"], nums, f"Mukerrer num: {it['num']}")
            ids.add(it["id"])
            nums.add(it["num"])

    def test_apps_precede_demos(self):
        categories = [it["category"] for it in ITEMS]
        first_demo = categories.index("examples")
        # Ilk demodan once sadece apps olmali
        for cat in categories[:first_demo]:
            self.assertEqual(cat, "apps")
        # Ilk demodan sonra sadece examples olmali
        for cat in categories[first_demo:]:
            self.assertEqual(cat, "examples")


class TestClaudeAgentTreeApp(unittest.TestCase):
    def test_app_store_live_state_loading(self):
        store = AppStore()
        self.assertTrue(bool(store.agent_state.model_name))
        self.assertTrue(bool(store.agent_state.session_title))
        self.assertEqual(store.agent_state.status, "ONLINE")

        with tempfile.TemporaryDirectory() as tmp:
            state_path = os.path.join(tmp, "antigravity_state.json")
            log_path = os.path.join(tmp, "live_feed.log")
            with open(state_path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "host_name": "SwarmCoord",
                        "host_model": "GPT-6.1",
                        "status": "ACTIVE",
                        "last_updated": "2026-11-21 01:30:00",
                    },
                    f,
                )
            with open(log_path, "w", encoding="utf-8") as f:
                f.write("[01:30:00] [fable] live feed ready\n")

            live_store = AppStore(state_file=state_path, log_file=log_path)
            self.assertEqual(live_store.agent_state.session_title, "SwarmCoord")
            self.assertEqual(live_store.agent_state.model_name, "GPT-6.1")
            self.assertEqual(live_store.agent_state.status, "ACTIVE")
            self.assertEqual(len(live_store.logs), 1)
            self.assertEqual(live_store.logs[0].message, "live feed ready")

    def test_headless_render_dashboard_120x38(self):
        store = AppStore()
        buf = Buffer(120, 38)
        render_dashboard(store, buf)
        text = "\n".join(buf.to_lines())
        self.assertIn("CLAUDE CODE AGENT TREE", text)
        self.assertIn("Advisor", text)
        self.assertIn("session log", text)
        self.assertIn(store.agent_state.model_name, text)
        self.assertTrue(any(c.fg is not None for row in buf.cells for c in row))

        buf2 = build_dashboard_layout(store, 120, 38)
        self.assertEqual((buf2.width, buf2.height), (120, 38))
        self.assertIn("CLAUDE CODE AGENT TREE", "\n".join(buf2.to_lines()))

    def test_top_level_v02_exports(self):
        self.assertEqual(char_width("中"), 2)
        self.assertEqual(str_width("中a"), 3)
        self.assertEqual(parse_sgr_mouse("\x1b[<0;1;1M"), ("mouse:left", 0, 0))
        self.assertIn("\x1b[?1006h", MOUSE_ON)
        self.assertIn("\x1b[?1006l", MOUSE_OFF)
        st = TextInputState("ab")
        self.assertTrue(st.handle_key("c"))
        self.assertEqual(st.text, "cab")
        b = Buffer(10, 2)
        TextInput(st).render(b.area, b)
        Scrollbar(10, 0, 2).render(b.area, b)


if __name__ == "__main__":
    unittest.main()
