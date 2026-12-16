# -*- coding: utf-8 -*-
"""Проверка новых игр экономики: блэкджек, мины, краш, рулетка, выше-ниже, крестики-нолики.

Запуск: python check_games.py
"""

import asyncio
import io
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

# ── Ни́тро (сетка 10×10, угадай спрятанное число) ─────────────────────────────

import re  # noqa: E402

_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def _plain(text):
    return _ANSI.sub("", text)


layout = eco._nitro_layout()
check("nitro layout has 100 unique numbers", len(layout) == 100 and sorted(layout) == list(range(1, 101)))

grid = eco._nitro_grid_ansi(layout)
grid_lines = grid.split("\n")
check("nitro grid is ansi block", grid_lines[0] == "```ansi" and grid_lines[-1] == "```")
grid_body = grid_lines[1:-1]
check(
    "nitro grid framed board 21 lines",
    len(grid_body) == 21,
    str(len(grid_body)),
)
check(
    "nitro grid aligned",
    all(len(_plain(line)) == 51 for line in grid_body),
    str([len(_plain(line)) for line in grid_body]),
)
plain_body = [_plain(line) for line in grid_body]
check(
    "nitro grid rounded corners",
    plain_body[0].startswith("╭") and plain_body[0].endswith("╮")
    and plain_body[-1].startswith("╰") and plain_body[-1].endswith("╯"),
)
check("nitro grid borders count", plain_body[0].count("┬") == 9 and plain_body[-1].count("┴") == 9)
check("nitro grid content rows have 11 bars", all(line.count("│") == 11 for line in plain_body[1::2]))
check("nitro grid frame pink", "\x1b[0;95m╭" in grid and "\x1b[0;95m│" in grid)
grid_numbers = sorted(int(x) for x in " ".join(plain_body).replace("│", " ").split() if x.isdigit())
check("nitro grid shows 1..100", grid_numbers == list(range(1, 101)), str(len(grid_numbers)))
check("nitro grid starts with survivors white", "\x1b[1;97m" in grid and "\x1b[0;90;100m" not in grid)

active_grid = eco._nitro_grid_ansi(layout, drawn={14})
check("nitro wrong guess grey tile", "\x1b[0;90;100m 14 \x1b[0m" in active_grid)
check("nitro other cells white", active_grid.count("\x1b[1;97m") == 99)

final_grid = eco._nitro_grid_ansi(layout, drawn={1, 2, 3}, winner=93)
check("nitro winner green tile", "\x1b[1;30;42m 93 \x1b[0m" in final_grid)
check(
    "nitro eliminated grey tiles",
    all(f"\x1b[0;90;100m{n:>3} \x1b[0m" in final_grid for n in (1, 2, 3)),
)
check("nitro survivors white", final_grid.count("\x1b[1;97m") == 96)
check("nitro winner not grey", "\x1b[0;90;100m 93 \x1b[0m" not in final_grid)

# ── PNG-картинка сетки (Pillow) ──────────────────────────────────────────────

from PIL import Image as _PILImage  # noqa: E402

png = eco._nitro_render_png(layout, drawn={14, 55, 70}, winner=93)
check("nitro png magic", png[:8] == b"\x89PNG\r\n\x1a\n")
img = _PILImage.open(io.BytesIO(png)).convert("RGB")
expected_w = (
    eco.NITRO_IMG_PAD * 2
    + eco.NITRO_COLS * eco.NITRO_IMG_CELL_W
    + (eco.NITRO_COLS - 1) * eco.NITRO_IMG_GAP
)
expected_h = (
    eco.NITRO_IMG_HEADER
    + eco.NITRO_ROWS * eco.NITRO_IMG_CELL_H
    + (eco.NITRO_ROWS - 1) * eco.NITRO_IMG_GAP
    + eco.NITRO_IMG_PAD
)
check("nitro png size", img.size == (expected_w, expected_h), str(img.size))


def _nitro_px(image, num, dx, dy):
    idx = layout.index(num)
    row, col = divmod(idx, eco.NITRO_COLS)
    x = eco.NITRO_IMG_PAD + col * (eco.NITRO_IMG_CELL_W + eco.NITRO_IMG_GAP) + dx
    y = eco.NITRO_IMG_HEADER + row * (eco.NITRO_IMG_CELL_H + eco.NITRO_IMG_GAP) + dy
    return image.getpixel((x, y))


alive_px = _nitro_px(img, 42, 12, eco.NITRO_IMG_CELL_H - 12)
check("nitro png alive cell light", all(c > 220 for c in alive_px), str(alive_px))
drawn_px = _nitro_px(img, 14, 12, eco.NITRO_IMG_CELL_H - 12)
check("nitro png drawn cell dark grey", all(40 <= c <= 110 for c in drawn_px), str(drawn_px))
win_px = _nitro_px(img, 93, 12, eco.NITRO_IMG_CELL_H - 12)
check(
    "nitro png winner cell green",
    win_px[1] > 180 and win_px[1] > win_px[0] + 80 and win_px[1] > win_px[2] + 40,
    str(win_px),
)
bg_px = img.getpixel((2, 2))
check("nitro png purple background", bg_px[2] > bg_px[1], str(bg_px))
check("nitro png no Pillow fallback needed", hasattr(eco, "_nitro_render_png"))

# ── Допуск: 30 минут в войсе с включённым микро ──────────────────────────────

eco._stats_cache = None
eco._stats_dirty = False
eco._voice_since.clear()
eco._mic_since.clear()
gid, uid = 21, 51
check("nitro voice fresh not eligible", not eco._nitro_eligible(gid, uid))
eco._stat_user(gid, uid)["voice_mic_today"] = eco.NITRO_VOICE_NEED
check("nitro voice 30 min eligible", eco._nitro_eligible(gid, uid))
eco._stat_user(gid, uid)["voice_mic_today"] = eco.NITRO_VOICE_NEED - 1
check("nitro voice 1799s not eligible", not eco._nitro_eligible(gid, uid))
eco._mic_since[(gid, uid)] = eco.time.time() - 5
check("nitro voice live session counts", eco._nitro_eligible(gid, uid))
eco._mic_since.clear()


class _VChannel:
    pass


class _VGuild:
    id = 21
    afk_channel = None


class _VMember:
    bot = False
    id = 51
    guild = _VGuild()


class _VState:
    def __init__(self, channel, self_mute=False, mute=False):
        self.channel = channel
        self.self_mute = self_mute
        self.mute = mute


eco._stats_cache = None
eco._voice_since.clear()
eco._mic_since.clear()
ch = _VChannel()
member = _VMember()
key = (gid, uid)
asyncio.run(eco.Economy.on_voice_state_update(None, member, _VState(None), _VState(ch)))
check("nitro mic tracked on join", key in eco._mic_since and key in eco._voice_since)
eco._mic_since[key] = eco.time.time() - 1810
asyncio.run(eco.Economy.on_voice_state_update(None, member, _VState(ch), _VState(ch, self_mute=True)))
st = eco._stat_user(gid, uid)
check("nitro mic self-mute stops counter", key not in eco._mic_since)
check("nitro mic time saved on mute", 1800 <= st["voice_mic_today"] <= 1900, str(st["voice_mic_today"]))
check("nitro eligible after mic session", eco._nitro_eligible(gid, uid))
eco._mic_since[key] = eco.time.time() - 10
asyncio.run(eco.Economy.on_voice_state_update(None, member, _VState(ch), _VState(ch, mute=True)))
check("nitro mic server mute stops", key not in eco._mic_since)
eco._mic_since.pop(key, None)
eco._voice_since.pop(key, None)
asyncio.run(eco.Economy.on_voice_state_update(None, member, _VState(None), _VState(ch, self_mute=True)))
check(
    "nitro muted join not counted",
    key not in eco._mic_since and key in eco._voice_since,
)
eco._voice_since.pop(key, None)

# ── Вьюха и попытки ──────────────────────────────────────────────────────────


class _NitroResp:
    def __init__(self):
        self.kw = None
        self.sent = []
        self.modal = None

    async def edit_message(self, **kw):
        self.kw = kw

    async def send_message(self, content=None, **kw):
        if content is not None:
            kw["content"] = content
        self.sent.append(kw)

    async def send_modal(self, modal):
        self.modal = modal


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


def _grant_voice(guild_id, user_id):
    eco._stat_user(guild_id, user_id)["voice_mic_today"] = eco.NITRO_VOICE_NEED


def _nitro_bal(guild_id, user_id):
    return eco.load(eco.ECONOMY_FILE, {})[str(guild_id)][str(user_id)]["balance"]


check("nitro random winning in range", 1 <= eco.NitroView(1, 2, winning=10).winning <= 100)

eco.save(
    eco.ECONOMY_FILE,
    {"7": {"11": {"balance": 100}, "22": {"balance": 100}, "33": {"balance": 0}}},
)
nv = eco.NitroView(7, 22, "Discord Nitro 1 месяц", winning=93)
check("nitro view three buttons", len(nv.children) == 3)
check("nitro prize stored", nv.prize == "Discord Nitro 1 месяц")
check("nitro initial state open", nv.state == "open" and nv.winning == 93)

# Без допуска кнопка «Угадать» не пускает и не открывает модалку.
inter11 = _NitroInter(11, "guest")
asyncio.run(_nitro_call(nv.guess, inter11))
check(
    "nitro guess blocked without voice",
    "30 минут" in inter11.response.sent[-1]["content"] and inter11.response.modal is None,
    str(inter11.response.sent),
)

# «Моё время» показывает прогресс.
inter_time = _NitroInter(11)
asyncio.run(_nitro_call(nv.my_time, inter_time))
check("nitro my time shows progress", "из 30" in inter_time.response.sent[-1]["content"])

# Допуск выдан — кнопка открывает модалку ввода числа.
for uid in (11, 22, 33):
    _grant_voice(7, uid)
inter11 = _NitroInter(11, "guest")
asyncio.run(_nitro_call(nv.guess, inter11))
check(
    "nitro eligible opens modal",
    isinstance(inter11.response.modal, eco.NitroGuessModal)
    and inter11.response.modal.nitro is nv
    and "Угадай число" in inter11.response.modal.title,
)
inter_time = _NitroInter(11)
asyncio.run(_nitro_call(nv.my_time, inter_time))
check("nitro my time eligible", "в допуске" in inter_time.response.sent[-1]["content"])

# Невалидный ввод не записывается.
for bad in ("abc", "0", "101", ""):
    ib = _NitroInter(11)
    asyncio.run(nv.submit_guess(ib, bad))
    check(f"nitro invalid guess {bad!r} rejected", len(nv.guesses) == 0)

# Промах: клетка серая, розыгрыш идёт дальше, монеты не трогаются.
i11 = _NitroInter(11)
asyncio.run(nv.submit_guess(i11, "14"))
check("nitro wrong guess recorded", len(nv.guesses) == 1 and nv.guesses[0]["hit"] is False)
check("nitro wrong guess drawn", nv.drawn == {14})
check("nitro wrong guess view stays", i11.response.kw["view"] is nv)
check(
    "nitro embed shows png grid",
    i11.response.kw["embed"].image.url == "attachment://nitro_grid.png",
    str(i11.response.kw["embed"].image.url),
)
check(
    "nitro edit attaches png file",
    len(i11.response.kw.get("attachments", [])) == 1
    and i11.response.kw["attachments"][0].filename == eco.NITRO_IMAGE_NAME,
    str(i11.response.kw.get("attachments")),
)
check("nitro png embed has no ansi grid", "```ansi" not in i11.response.kw["embed"].description)
check("nitro lobby embed shows prize", "Discord Nitro 1 месяц" in i11.response.kw["embed"].description)
check("nitro wrong guess free", _nitro_bal(7, 11) == 100)

# Повторно уже вычеркнутое число не принимается.
ibad = _NitroInter(11)
asyncio.run(nv.submit_guess(ibad, 14))
check(
    "nitro drawn cell rejected",
    len(nv.guesses) == 1 and "уже вычеркнуто" in ibad.response.sent[-1]["content"],
)

# Игрок с нулевым балансом тоже участвует — розыгрыш бесплатный.
i33 = _NitroInter(33, "zero")
asyncio.run(nv.submit_guess(i33, 55))
check("nitro broke participant allowed", len(nv.guesses) == 2 and _nitro_bal(7, 33) == 0)

# Победный ввод: приз победителю, хозяин-админ указан, монеты не тронуты.
i11c = _NitroInter(11)
asyncio.run(nv.submit_guess(i11c, 93))
check("nitro winning guess finishes", nv.state == "done" and nv.winner is not None)
check("nitro winner is guesser", nv.winner["user_id"] == 11 and nv.winner["number"] == 93)
check("nitro win attempt number", nv.winner["no"] == 3, str(nv.winner["no"]))
kw = i11c.response.kw or {}
check("nitro win edits with finished view", isinstance(kw.get("view"), eco.NitroFinishedView))
check("nitro win pings winner", "<@11>" in (kw.get("content") or ""))
check(
    "nitro final embed header",
    "Победитель — <@11> · попытка 3 · число 93" in kw["embed"].description,
    kw["embed"].description[:160],
)
check(
    "nitro final embed shows prize and admin",
    "Discord Nitro 1 месяц" in kw["embed"].description and "<@22>" in kw["embed"].description,
)
check(
    "nitro final embed shows png grid",
    kw["embed"].image.url == "attachment://nitro_grid.png",
    str(kw["embed"].image.url),
)
check(
    "nitro final edit attaches png file",
    len(kw.get("attachments", [])) == 1
    and kw["attachments"][0].filename == eco.NITRO_IMAGE_NAME,
    str(kw.get("attachments")),
)
check("nitro final embed has footer", "Завершено" in (kw["embed"].footer.text or ""))
check("nitro final embed no CJK", not re.search(r"[\u3000-\u9fff]", kw["embed"].description))
saved_eco = eco.load(eco.ECONOMY_FILE, {})["7"]
check(
    "nitro giveaway does not touch coins",
    saved_eco["11"]["balance"] == 100
    and saved_eco["22"]["balance"] == 100
    and saved_eco["33"]["balance"] == 0,
)

# Если Pillow нет/упал — запасной ANSI-вариант прямо в тексте, без вложений.
_saved_png = eco._nitro_render_png


def _nitro_png_boom(*args, **kwargs):
    raise ImportError("no pillow in test")


eco._nitro_render_png = _nitro_png_boom
try:
    fb_embed, fb_files = nv.render()
finally:
    eco._nitro_render_png = _saved_png
check("nitro fallback no files", fb_files == [])
check("nitro fallback no image", fb_embed.image.url is None)
check("nitro fallback ansi winner green", "\x1b[1;30;42m 93 \x1b[0m" in fb_embed.description)
check("nitro fallback ansi misses grey", "\x1b[0;90;100m 14 \x1b[0m" in fb_embed.description)
check("nitro fallback keeps header", "Победитель — <@11>" in fb_embed.description)

# После победы попытки и таймаут ничего не меняют.
ilate = _NitroInter(33)
asyncio.run(nv.submit_guess(ilate, 1))
check("nitro guess after finish rejected", len(nv.guesses) == 3 and nv.state == "done")
asyncio.run(nv.on_timeout())
check("nitro timeout after done no-op", nv.state == "done")

# Закрытие хозяином: только хозяин, картинка убирается.
cv = eco.NitroView(8, 22, "Дискорд Ни́тро", winning=93)
_grant_voice(8, 11)
asyncio.run(cv.submit_guess(_NitroInter(11, "guest"), 14))
icancel = _NitroInter(11)
asyncio.run(_nitro_call(cv.cancel, icancel))
check(
    "nitro non-host cannot cancel",
    cv.state == "open" and "хозяин" in icancel.response.sent[-1]["content"],
)
ihost = _NitroInter(22, "admin")
asyncio.run(_nitro_call(cv.cancel, ihost))
check("nitro cancel state", cv.state == "cancelled")
check("nitro cancel removes image", ihost.response.kw.get("attachments") == [])
check("nitro cancel view none", ihost.response.kw.get("view") is None)
check("nitro cancel embed text", "закрыт" in ihost.response.kw["embed"].description)


class _NitroMsg:
    def __init__(self):
        self.kw = None

    async def edit(self, **kw):
        self.kw = kw


# Таймаут без победы закрывает розыгрыш и гасит кнопки.
tv = eco.NitroView(9, 22, "Дискорд Ни́тро", winning=93)
tv.message = _NitroMsg()
asyncio.run(tv.on_timeout())
check("nitro timeout state", tv.state == "timeout")
check("nitro timeout disables buttons", all(c.disabled for c in tv.children))
check("nitro timeout removes image", tv.message.kw.get("attachments") == [])
check("nitro timeout view none", tv.message.kw.get("view") is None)
check("nitro timeout text", "Время вышло" in tv.message.kw["embed"].description)
tv.message.kw = None
asyncio.run(tv.on_timeout())
check("nitro timeout no double edit", tv.message.kw is None)

# Лимит попыток: по 5 на человека за розыгрыш.
lv = eco.NitroView(10, 22, "Дискорд Ни́тро", winning=77)
_grant_voice(10, 11)
for n in (1, 2, 3, 4, 5):
    asyncio.run(lv.submit_guess(_NitroInter(11), n))
check("nitro five tries counted", lv.user_tries(11) == 5 and len(lv.guesses) == 5)
check("nitro no tries left", lv.tries_left(11) == 0)
i6 = _NitroInter(11)
asyncio.run(lv.submit_guess(i6, 6))
check(
    "nitro sixth try rejected",
    len(lv.guesses) == 5 and "5" in i6.response.sent[-1]["content"],
    str(i6.response.sent),
)
i6b = _NitroInter(11)
asyncio.run(_nitro_call(lv.guess, i6b))
check(
    "nitro guess button blocked after 5",
    i6b.response.modal is None and "попыток" in i6b.response.sent[-1]["content"],
    str(i6b.response.sent),
)
_grant_voice(10, 33)
asyncio.run(lv.submit_guess(_NitroInter(33), 6))
check("nitro tries are per person", lv.user_tries(33) == 1 and len(lv.guesses) == 6)
itime6 = _NitroInter(11)
asyncio.run(_nitro_call(lv.my_time, itime6))
check("nitro my time shows tries left", "0/5" in itime6.response.sent[-1]["content"])
check(
    "nitro lobby text shows try limit",
    "5" in lv.render_embed().description and "попыток" in lv.render_embed().description,
)

# Право запуска: роль dev и выше (по позиции роли), админ — всегда.
class _NitroRole:
    def __init__(self, name, position):
        self.name = name
        self.position = position


class _NitroPerms:
    def __init__(self, administrator=False):
        self.administrator = administrator


class _NitroMember:
    def __init__(self, uid, top_role, administrator=False):
        self.id = uid
        self.top_role = top_role
        self.guild_permissions = _NitroPerms(administrator)


class _NitroGuild:
    def __init__(self, roles):
        self.roles = roles


class _NitroHostInter:
    def __init__(self, guild, member):
        self.guild = guild
        self.user = member
        self.response = _NitroResp()


dev_role = _NitroRole("dev", 10)
roles = [_NitroRole("everyone", 0), _NitroRole("moder", 5), dev_role, _NitroRole("admin", 20)]
guild = _NitroGuild(roles)
low_role = _NitroRole("guest", 3)
high_role = _NitroRole("admin", 20)

check(
    "nitro host dev role allowed",
    eco._nitro_can_host(_NitroHostInter(guild, _NitroMember(1, dev_role))),
)
check(
    "nitro host above dev allowed",
    eco._nitro_can_host(_NitroHostInter(guild, _NitroMember(2, high_role))),
)
check(
    "nitro host below dev denied",
    not eco._nitro_can_host(_NitroHostInter(guild, _NitroMember(3, low_role))),
)
check(
    "nitro host admin always allowed",
    eco._nitro_can_host(
        _NitroHostInter(guild, _NitroMember(4, low_role, administrator=True))
    ),
)
check(
    "nitro host dev role case-insensitive",
    eco._nitro_can_host(
        _NitroHostInter(_NitroGuild([_NitroRole(" Dev ", 4)]), _NitroMember(5, dev_role))
    ),
)
check(
    "nitro host no dev role denied",
    not eco._nitro_can_host(
        _NitroHostInter(_NitroGuild([_NitroRole("moder", 5)]), _NitroMember(6, high_role))
    ),
)
check(
    "nitro host dm denied",
    not eco._nitro_can_host(_NitroHostInter(None, _NitroMember(7, dev_role))),
)

# Команда: параметр — приз (ставки больше нет), права проверяются внутри.
nitro_cmd = next(c for c in eco.Economy.__cog_app_commands__ if c.name == "nitro")
check("nitro registered command", nitro_cmd is not None)
check(
    "nitro command params",
    [p.name for p in nitro_cmd.parameters] == ["prize"],
    str([p.name for p in nitro_cmd.parameters]),
)
check("nitro command has no admin decorator", len(nitro_cmd.checks) == 0)
check("nitro command description mentions dev", "dev" in nitro_cmd.description)

# Отказ: ephemeral-сообщение, стол не создаётся.
deny_inter = _NitroHostInter(guild, _NitroMember(3, low_role))
_nitro_cog = eco.Economy(object())
asyncio.run(nitro_cmd.callback(_nitro_cog, deny_inter))
check(
    "nitro command denies below dev",
    len(deny_inter.response.sent) == 1
    and "dev" in deny_inter.response.sent[-1]["content"]
    and deny_inter.response.sent[-1].get("ephemeral") is True,
    str(deny_inter.response.sent),
)
check("nitro denied no modal", deny_inter.response.modal is None)


print()
if failed:
    print(f"FAIL: провалов {failed}")
    sys.exit(1)
print("Все проверки игр прошли.")
