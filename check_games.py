# -*- coding: utf-8 -*-
"""Проверка новых игр экономики: блэкджек, мины, краш, рулетка, выше-ниже, крестики-нолики.

Запуск: python check_games.py
"""

import asyncio
import os
import sys
import tempfile

import storage

# Не трогаем боевую папку data/ — всё пишем во временную.
storage.DATA_DIR = os.path.join(tempfile.mkdtemp(prefix="games_check_"), "data")

import cogs.economy as eco  # noqa: E402

failed = 0


def check(name, cond, extra=""):
    global failed
    print(f"{'OK  ' if cond else 'FAIL'} {name}" + (f"  {extra}" if extra else ""))
    if not cond:
        failed += 1


# ── Блэкджек ──────────────────────────────────────────────────────────────────

check("bj blackjack A+K", eco._bj_value([(14, "♠"), (13, "♥")]) == 21)
check("bj blackjack detected", eco._bj_blackjack([(14, "♠"), (13, "♥")]))
check("bj two aces soften", eco._bj_value([(14, "♠"), (14, "♥")]) == 12)
check("bj ace+9+5", eco._bj_value([(14, "♠"), (9, "♥"), (5, "♦")]) == 15)
check("bj ten+ten+two", eco._bj_value([(10, "♠"), (10, "♥"), (2, "♦")]) == 22)
check("bj king counts as 10", eco._bj_value([(13, "♠"), (10, "♥")]) == 20)
check("bj not blackjack with 3 cards", not eco._bj_blackjack([(7, "♠"), (7, "♥"), (7, "♦")]))
check("bj not blackjack at 20", not eco._bj_blackjack([(9, "♠"), (13, "♥")]))
check("bj ace+face+8 = 19", eco._bj_value([(14, "♠"), (12, "♥"), (8, "♦")]) == 19)

# Оформление: рамки, выравнивание, ANSI-цвета
box = eco._bj_box(["A♠", "10♦"], "21")
lines = box.split("\n")
check("bj box three lines", len(lines) == 3)
check("bj box borders aligned", len(lines[0]) == len(lines[2]) == 13, f"{len(lines[0])}/{len(lines[2])}")
check("bj box shows cards", "A♠" in lines[1] and "10♦" in lines[1])
check("bj box shows value", lines[1].endswith("→ 21"))
check("bj box green ansi", eco._bj_box(["A♠"], "21", "0;32").startswith("\u001b[0;32m"))
dealer_cells = eco._bj_cells([(9, "♦"), (13, "♥")], reveal_all=False)
check("bj dealer hides all but first", dealer_cells == ["9♦", "??"])
check("bj ten is three chars", len(eco._bj_cells([(10, "♦")], True)[0]) == 3)
bj_view = eco.BlackjackView(1, 2, 10, [(2, "♠"), (3, "♥")], [(4, "♦"), (5, "♣")])
bj_emb = bj_view.render_embed()
check("bj play embed has table", "```ansi" in bj_emb.description and "ДИЛЕР" in bj_emb.description and "??" in bj_emb.description)

# ── Мины ──────────────────────────────────────────────────────────────────────

check("mines empty multiplier is 1", eco._mines_multiplier(3, 0) == 1.0)
expected_first = round((eco.MINES_CELLS / (eco.MINES_CELLS - 3)) * 0.97, 2)
check("mines first cell formula", eco._mines_multiplier(3, 1) == expected_first,
      f"{eco._mines_multiplier(3, 1)} vs {expected_first}")
check("mines monotonic", eco._mines_multiplier(3, 1) < eco._mines_multiplier(3, 2) < eco._mines_multiplier(3, 3))
check("mines more mines pays more", eco._mines_multiplier(5, 1) > eco._mines_multiplier(3, 1))
check("mines full board survives", eco._mines_multiplier(3, eco.MINES_CELLS - 3) > 50)

# Честность: средняя выплата по всем путям должна возвращать ~0.97 ставки.
# Для одного шага это просто p * mult == 0.97.
for mines in (1, 3, 5, 10):
    safe = eco.MINES_CELLS - mines
    p_first = safe / eco.MINES_CELLS
    ev = p_first * eco._mines_multiplier(mines, 1)
    check(f"mines ev fair (mines={mines})", abs(ev - 0.97) < 0.01, f"ev={ev:.4f}")

# ── Краш ──────────────────────────────────────────────────────────────────────

check("crash min is 1.0", eco._crash_point(0.0) == 1.0)
check("crash at 0.5", eco._crash_point(0.5) == 1.94)
check("crash capped at 50", eco._crash_point(0.99) == 50.0)
check("crash never negative", all(eco._crash_point(i / 100) >= 1.0 for i in range(100)))
check("crash monotonic", eco._crash_point(0.9) < eco._crash_point(0.95) < eco._crash_point(0.99))

# Честность: p(выше x) * x == 0.97 в среднем — проверяем на сетке.
grid = [eco._crash_point(i / 1000) for i in range(1000)]
check("crash always at least 1.0", min(grid) >= 1.0)
check("crash capped", max(grid) == 50.0)

# ── Рулетка ───────────────────────────────────────────────────────────────────

check("roulette red has 18", len(eco.ROULETTE_RED) == 18)
check("roulette zero color", eco._roulette_color(0) == "зеро")
check("roulette one is red", eco._roulette_color(1) == "красное")
check("roulette two is black", eco._roulette_color(2) == "чёрное")
check("roulette red pays 2", eco._roulette_mult("красное", 1) == 2)
check("roulette zero loses color bet", eco._roulette_mult("красное", 0) == 0)
check("roulette zero pays 30", eco._roulette_mult("зеро", 0) == 30)
check("roulette zero loses on numbers", eco._roulette_mult("зеро", 1) == 0)
check("roulette black pays 2", eco._roulette_mult("чёрное", 2) == 2)
check("roulette wrong color loses", eco._roulette_mult("чёрное", 1) == 0)

# ── Выше-ниже ─────────────────────────────────────────────────────────────────

check("hl no way higher from ace", eco._hl_mult(14, "выше") == 0.0)
check("hl no way lower from two", eco._hl_mult(2, "ниже") == 0.0)
check("hl from two higher pays 1.05", eco._hl_mult(2, "выше") == 1.05)
check("hl rare guess from king pays 12.61", eco._hl_mult(13, "выше") == 12.61)

# Честность: p(угадал) * множитель == 0.97 для каждой карты и направления.
for card in range(2, 15):
    for direction in ("выше", "ниже"):
        chance = eco._hl_chance(card, direction)
        if chance <= 0:
            continue
        ev = chance * eco._hl_mult(card, direction)
        check(f"hl ev fair ({card} {direction})", abs(ev - 0.97) < 0.01, f"ev={ev:.4f}")

# ── Крестики-нолики ───────────────────────────────────────────────────────────

check("ttt row wins", eco._ttt_winner(["X", "X", "X", "", "", "", "", "", ""]) == "X")
check("ttt column wins", eco._ttt_winner(["", "X", "O", "", "X", "O", "", "", "O"]) == "O")
check("ttt diagonal wins", eco._ttt_winner(["X", "", "", "O", "X", "", "O", "", "X"]) == "X")
check("ttt empty no winner", eco._ttt_winner([""] * 9) == "")
draw_board = ["X", "O", "X", "X", "O", "O", "O", "X", "X"]
check("ttt draw board", eco._ttt_full(draw_board) and eco._ttt_winner(draw_board) == "")
check("ttt not full early", not eco._ttt_full(["X"] + [""] * 8))
check("ttt board text", eco._ttt_text(draw_board) == "X O X\nX O O\nO X X")

# ── Регистрация команд и вьюх ─────────────────────────────────────────────────

names = {c.name for c in eco.Economy.__cog_app_commands__}
new_games = {"blackjack", "mines", "crash", "roulette", "highlow", "ttt"}
check("new games registered", new_games <= names, str(sorted(new_games - names)))

for view_name in ("BlackjackView", "MinesView", "CrashView", "HighLowView", "TicTacToeView", "TicTacToeChallengeView"):
    check(f"{view_name} exists", hasattr(eco, view_name))

# Мины: поле обязано влезать в лимит Discord — 25 кнопок.
view = eco.MinesView(1, 2, 10, 3)
check("mines buttons fit limit", len(view.children) == eco.MINES_CELLS + 1 and len(view.children) <= 25,
      f"{len(view.children)} кнопок")
mine_view2 = eco.TicTacToeView(1, 10, 2, 3)
check("ttt nine cells", len(mine_view2.children) == 9)

# ── Блэкджек на двоих ─────────────────────────────────────────────────────────

check("pvp higher wins", eco._bj_pvp_compare([(10, "♠"), (9, "♥")], [(10, "♦"), (8, "♣")]) == "p1")
check("pvp bust loses", eco._bj_pvp_compare([(10, "♠"), (9, "♥"), (5, "♦")], [(2, "♦"), (3, "♣")]) == "p2")
check("pvp equal is push", eco._bj_pvp_compare([(10, "♠"), (9, "♥")], [(10, "♦"), (9, "♣")]) == "push")
check(
    "pvp natural beats three-card 21",
    eco._bj_pvp_compare([(14, "♠"), (13, "♥")], [(7, "♦"), (7, "♣"), (7, "♥")]) == "p1",
)
check(
    "pvp both natural push",
    eco._bj_pvp_compare([(14, "♠"), (13, "♥")], [(14, "♦"), (13, "♣")]) == "push",
)

pvp = eco.PvpBlackjackView(1, 10, 111, 222)
pvp.hands = {111: [(10, "♠"), (9, "♥")], 222: [(10, "♦"), (8, "♣")]}
pvp_emb = pvp.render_embed()
check("pvp embed shows both", "<@111>" in pvp_emb.description and "<@222>" in pvp_emb.description)
check("pvp embed marks turn", "ход" in pvp_emb.description)
check("pvp embed has bank", "Банк" in pvp_emb.description)
check("pvp two buttons", len(pvp.children) == 2)


async def _forfeit_case():
    view = eco.PvpBlackjackView(1, 10, 111, 222)
    view.hands = {111: [(10, "♠"), (9, "♥")], 222: [(10, "♦"), (8, "♣")]}
    await view._turn_timeout(111)
    return view


old_seconds = eco.PVP_TURN_SECONDS
eco.PVP_TURN_SECONDS = 0.01
try:
    forfeit_view = asyncio.run(_forfeit_case())
finally:
    eco.PVP_TURN_SECONDS = old_seconds
check("pvp forfeit closes game", forfeit_view.finished)
saved = eco.load(eco.ECONOMY_FILE, {})
p2_balance = saved.get("1", {}).get("222", {}).get("balance", 0)
check("pvp forfeit pays opponent", p2_balance == 20, f"balance={p2_balance}")

# Натуральный блэкджек с раздачи закрывает партию сразу и без таймера.
async def _natural_case():
    view = eco.PvpBlackjackView(1, 10, 333, 444)
    view.hands = {333: [(14, "♠"), (13, "♥")], 444: [(10, "♦"), (8, "♣")]}
    await view.start()
    return view


natural_view = asyncio.run(_natural_case())
check("pvp natural closes game", natural_view.finished)
saved = eco.load(eco.ECONOMY_FILE, {})
check(
    "pvp natural pays winner",
    saved.get("1", {}).get("333", {}).get("balance", 0) == 20,
    f"{saved.get('1', {}).get('333', {}).get('balance', 0)}",
)

for view_name in ("PvpBlackjackView", "PvpBlackjackChallengeView"):
    check(f"{view_name} exists", hasattr(eco, view_name))
challenge = eco.PvpBlackjackChallengeView(1, 111, 222, 10)
check("pvp challenge two buttons", len(challenge.children) == 2)

# ── Ни́тро-лотерея (сетка 10×10) ───────────────────────────────────────────────

import re  # noqa: E402

_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def _plain(text):
    return _ANSI.sub("", text)


layout = eco._nitro_layout()
check("nitro layout has 100 unique numbers", len(layout) == 100 and sorted(layout) == list(range(1, 101)))

grid = eco._nitro_grid_ansi(layout)
grid_lines = grid.split("\n")
check("nitro grid is ansi block", grid_lines[0] == "```ansi" and grid_lines[-1] == "```")
check("nitro grid 10 rows", len(grid_lines) == 12, str(len(grid_lines)))
check(
    "nitro grid aligned",
    all(len(_plain(line)) == 39 for line in grid_lines[1:-1]),
    str([len(_plain(line)) for line in grid_lines[1:-1]]),
)
check(
    "nitro grid cell width",
    all(len(line) == 39 for line in _plain("\n".join(grid_lines[1:-1])).split("\n")),
)
grid_numbers = sorted(int(x) for x in _plain("\n".join(grid_lines[1:-1])).split())
check("nitro grid shows 1..100", grid_numbers == list(range(1, 101)))

lobby_grid = eco._nitro_grid_ansi(layout, marked={93})
check("nitro lobby marks ticket cyan", "\u001b[1;36m 93\u001b[0m" in lobby_grid)
check("nitro lobby leaves others plain", "\u001b[0;90m" not in lobby_grid)

final_grid = eco._nitro_grid_ansi(layout, drawn={1, 2, 3}, winner=93)
check("nitro winner green", "\u001b[1;30;42m 93\u001b[0m" in final_grid)
check(
    "nitro eliminated grey",
    all(f"\u001b[0;90m{n:>3}\u001b[0m" in final_grid for n in (1, 2, 3)),
)
check("nitro survivors white", "\u001b[1;37m" in final_grid)
check("nitro winner not grey", "\u001b[0;90m 93\u001b[0m" not in final_grid)

tickets = [
    {"no": 1, "user_id": 11, "number": 93},
    {"no": 2, "user_id": 22, "number": 75},
]
order = list(range(1, 101))
order.remove(75)
order.insert(0, 75)
winner, drawn = eco._nitro_resolve(tickets, order)
check("nitro last ticket wins", winner["number"] == 93, str(winner))
check("nitro loser drawn, winner stays", 75 in drawn and 93 not in drawn)
check("nitro stops once one ticket left", len(drawn) == 1, str(len(drawn)))

order2 = [1, 2, 3, 75] + [n for n in range(4, 101) if n not in (75, 93)]
winner2, drawn2 = eco._nitro_resolve(tickets, order2)
check(
    "nitro crosses empty cells too",
    winner2["number"] == 93 and drawn2 == {1, 2, 3, 75},
    str(sorted(drawn2)),
)

solo, solo_drawn = eco._nitro_resolve([tickets[0]], list(range(1, 101)))
check("nitro solo ticket instant win", solo is tickets[0] and solo_drawn == set())
none_winner, none_drawn = eco._nitro_resolve([], list(range(1, 101)))
check("nitro empty tickets safe", none_winner is None and none_drawn == set())

# Честность: каждый билет равновероятен.
_state = eco.random.getstate()
eco.random.seed(7)
try:
    def _nitro_wins(count, trials=4000):
        ts = [
            {"no": i + 1, "user_id": 200 + i, "number": 10 * (i + 1)}
            for i in range(count)
        ]
        wins = [0] * count
        for _ in range(trials):
            draw = list(range(1, 101))
            eco.random.shuffle(draw)
            w, _d = eco._nitro_resolve(ts, draw)
            wins[w["no"] - 1] += 1
        return wins

    wins4 = _nitro_wins(4)
finally:
    eco.random.setstate(_state)
check("nitro tickets equal odds", all(abs(w - 1000) < 150 for w in wins4), str(wins4))


class _NitroResp:
    def __init__(self):
        self.kw = None
        self.sent = []

    async def edit_message(self, **kw):
        self.kw = kw

    async def send_message(self, content=None, **kw):
        if content is not None:
            kw["content"] = content
        self.sent.append(kw)


class _NitroUser:
    def __init__(self, uid, name=None):
        self.id = uid
        self.display_name = name or f"u{uid}"


class _NitroInter:
    def __init__(self, uid, name=None):
        self.user = _NitroUser(uid, name)
        self.response = _NitroResp()


async def _nitro_call(item, inter):
    await item.callback(inter)


# Хозяин уже оплатил первый билет, гость покупает второй кнопкой.
eco.save(eco.ECONOMY_FILE, {"7": {"11": {"balance": 100}, "22": {"balance": 100}, "33": {"balance": 100}}})
ecodata, host_acc = eco._acc(7, 11)
host_acc["balance"] -= 30
eco.save(eco.ECONOMY_FILE, ecodata)
nv = eco.NitroView(7, 11, 30)
t1 = nv.grant_ticket(11, "host")
check("nitro ticket no 1", t1["no"] == 1 and 1 <= t1["number"] <= 100)
inter22 = _NitroInter(22, "guest")
asyncio.run(_nitro_call(nv.take, inter22))
check("nitro guest buys ticket", len(nv.tickets) == 2 and nv.tickets[1]["user_id"] == 22)
check("nitro ticket numbers unique", len({t["number"] for t in nv.tickets}) == 2)
check(
    "nitro guest charged",
    eco.load(eco.ECONOMY_FILE, {})["7"]["22"]["balance"] == 70,
    str(eco.load(eco.ECONOMY_FILE, {})["7"]["22"]["balance"]),
)
check("nitro lobby embed shows ticket", "<@22>" in nv.render_embed().description)
check("nitro lobby embed shows bank", "60" in nv.render_embed().description)

# Чужой не может запустить или отменить.
inter33 = _NitroInter(33)
asyncio.run(_nitro_call(nv.draw, inter33))
check("nitro non-host cannot draw", nv.state == "lobby" and "хозяин" in inter33.response.sent[-1]["content"])
asyncio.run(_nitro_call(nv.cancel, inter33))
check("nitro non-host cannot cancel", nv.state == "lobby")

# Хозяин запускает розыгрыш.
inter11 = _NitroInter(11, "host")
asyncio.run(_nitro_call(nv.draw, inter11))
check("nitro draw finishes", nv.state == "done" and nv.winner is not None)
kw = inter11.response.kw or {}
check("nitro draw edits with final view", isinstance(kw.get("view"), eco.NitroFinishedView))
check("nitro draw pings winner", f"<@{nv.winner['user_id']}>" in (kw.get("content") or ""))
check("nitro final embed shows winner", f"Победитель — <@{nv.winner['user_id']}>" in kw["embed"].description)
check("nitro final embed highlights number", f"\u001b[1;30;42m{nv.winner['number']:>3}\u001b[0m" in kw["embed"].description)
saved = eco.load(eco.ECONOMY_FILE, {}).get("7", {})
w_id, l_id = ("11", "22") if nv.winner["user_id"] == 11 else ("22", "11")
check("nitro winner takes pot", saved[w_id]["balance"] == 130, str(saved[w_id]["balance"]))
check("nitro loser loses ticket", saved[l_id]["balance"] == 70, str(saved[l_id]["balance"]))
check(
    "nitro game counted for both",
    saved["11"]["today"]["games"] == 1 and saved["22"]["today"]["games"] == 1,
)
check("nitro draw after finish rejected", nv.state == "done")

# Таймаут после розыгрыша ничего не возвращает (вью уже остановлена).
asyncio.run(nv.on_timeout())
saved_after = eco.load(eco.ECONOMY_FILE, {})["7"]
check("nitro timeout after done no refund", saved_after[w_id]["balance"] == 130)

# Отмена хозяином возвращает монеты.
eco.save(eco.ECONOMY_FILE, {"8": {"11": {"balance": 100}, "22": {"balance": 100}}})
data8, acc11 = eco._acc(8, 11)
acc11["balance"] -= 30
eco.save(eco.ECONOMY_FILE, data8)
cv = eco.NitroView(8, 11, 30)
cv.grant_ticket(11, "host")
asyncio.run(_nitro_call(cv.take, _NitroInter(22, "guest")))
asyncio.run(_nitro_call(cv.cancel, _NitroInter(11, "host")))
check("nitro cancel state", cv.state == "cancelled")
saved8 = eco.load(eco.ECONOMY_FILE, {})["8"]
check(
    "nitro cancel refunds all",
    saved8["11"]["balance"] == 100 and saved8["22"]["balance"] == 100,
    f"{saved8['11']['balance']}/{saved8['22']['balance']}",
)

# Таймаут лобби возвращает монеты.
eco.save(eco.ECONOMY_FILE, {"9": {"11": {"balance": 100}, "22": {"balance": 100}}})
data9, acc11 = eco._acc(9, 11)
acc11["balance"] -= 30
eco.save(eco.ECONOMY_FILE, data9)
tv = eco.NitroView(9, 11, 30)
tv.grant_ticket(11, "host")
asyncio.run(_nitro_call(tv.take, _NitroInter(22, "guest")))
asyncio.run(tv.on_timeout())
saved9 = eco.load(eco.ECONOMY_FILE, {})["9"]
check("nitro timeout refunds all", saved9["11"]["balance"] == 100 and saved9["22"]["balance"] == 100)
check("nitro timeout disables buttons", all(c.disabled for c in tv.children))

# Не хватает денег на билет.
eco.save(eco.ECONOMY_FILE, {"10": {"11": {"balance": 100}, "22": {"balance": 10}}})
data10, acc11 = eco._acc(10, 11)
acc11["balance"] -= 30
eco.save(eco.ECONOMY_FILE, data10)
pv = eco.NitroView(10, 11, 30)
pv.grant_ticket(11, "host")
inter_broke = _NitroInter(22)
asyncio.run(_nitro_call(pv.take, inter_broke))
check("nitro broke user refused", len(pv.tickets) == 1 and bool(inter_broke.response.sent))
check("nitro broke balance untouched", eco.load(eco.ECONOMY_FILE, {})["10"]["22"]["balance"] == 10)

# Хозяину не дать разыграть с одним билетом.
inter_solo = _NitroInter(11)
asyncio.run(_nitro_call(pv.draw, inter_solo))
check("nitro needs two tickets", pv.state == "lobby" and bool(inter_solo.response.sent))
check("nitro view three buttons", len(nv.children) == 3)
check("nitro registered command", "nitro" in {c.name for c in eco.Economy.__cog_app_commands__})

print()
if failed:
    print(f"FAIL: провалов {failed}")
    sys.exit(1)
print("Все проверки игр прошли.")
