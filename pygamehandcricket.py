"""Hand Cricket with match settings, persistent learning and a reproducible benchmark.

Install with python -m pip install numpy pygame
Play with python handcricket.py
Simulate with python handcricket.py --benchmark --seed 42 --output results.json
"""

import argparse
from collections import Counter
from dataclasses import dataclass
import json
import os
from pathlib import Path
import random
import sys
import tempfile
import warnings
from zipfile import BadZipFile

import numpy as np
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame



LEVELS = ("Easy", "Medium", "Hard")
ACTIONS = tuple(range(7))
START = 7
# Previous human number (or START), situation, computer action.
Q_SHAPE = (8, 3, 7)
ALPHA = 0.1
GAMMA = 0.9
INITIAL_EPSILON = 0.20
MIN_EPSILON = 0.05
DECAY = 0.999
WICKET_VALUE = 10
MATCH_BONUS = 10


def situation(balls_left, wickets_left, runs_needed):
    """Use a small number of contexts so the learner can revisit a state."""
    if balls_left == 1 or (runs_needed is not None and runs_needed <= 6):
        return 2  # Last ball, or the chase can finish in one hit.
    if balls_left <= 6 or wickets_left == 1:
        return 1  # Last over or last wicket.
    return 0


def ball_reward(computer_bats, runs, wicket, outcome=None):
    """Positive means good for the computer. Outcome is from its perspective."""
    batter_reward = -WICKET_VALUE if wicket else runs
    value = batter_reward if computer_bats else -batter_reward
    if outcome is not None:
        value += MATCH_BONUS * outcome
    return value


class QLearner:
    """One independent Q-table per computer role, retained across matches."""

    def __init__(self):
        self.batting = np.zeros(Q_SHAPE, dtype=np.float64)
        self.bowling = np.zeros(Q_SHAPE, dtype=np.float64)
        self.updates = 0
        self.dirty = False

    @property
    def epsilon(self):
        return max(MIN_EPSILON, INITIAL_EPSILON * DECAY ** self.updates)

    def table(self, computer_bats):
        return self.batting if computer_bats else self.bowling

    def choose(self, computer_bats, state, rng):
        if rng.random() < self.epsilon:
            return rng.choice(ACTIONS)
        row = self.table(computer_bats)[state]
        best = row.max()
        return rng.choice([i for i in ACTIONS if row[i] == best])

    def update(self, computer_bats, state, action, reward, next_state):
        # Each innings is an episode. Its last action has no future value.
        table = self.table(computer_bats)
        target = reward
        if next_state is not None:
            target += GAMMA * table[next_state].max()
        key = state + (action,)
        table[key] += ALPHA * (target - table[key])
        self.updates += 1
        self.dirty = True

    def save(self, path):
        """Write a complete archive before atomically replacing the old one."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
                temp = Path(f.name)
                np.savez(f, version=1, batting=self.batting, bowling=self.bowling,
                         updates=self.updates)
            os.replace(temp, path)
            self.dirty = False
        finally:
            if temp is not None and temp.exists():
                temp.unlink()

    @classmethod
    def load(cls, path):
        model = cls()
        try:
            with np.load(path, allow_pickle=False) as data:
                if data["version"].item() != 1:
                    raise ValueError("unsupported table version")
                steps = data["updates"].item()
                if type(steps) is not int or steps < 0:
                    raise ValueError("invalid training count")
                for name in ("batting", "bowling"):
                    values = data[name]
                    if (values.shape != Q_SHAPE or values.dtype.kind != "f"
                            or not np.isfinite(values).all()):
                        raise ValueError(f"invalid {name} table")
                    getattr(model, name)[:] = values
                model.updates = steps
        except FileNotFoundError:
            pass
        except (OSError, EOFError, ValueError, KeyError, TypeError, BadZipFile) as exc:
            warnings.warn(f"Could not load {path} ({exc}). Starting with fresh tables.")
            return cls()
        return model


class Opponent:
    """Per-match histories only. The Hard learner can outlive this object."""

    def __init__(self, level, learner, rng):
        if level not in LEVELS:
            raise ValueError("Unknown difficulty")
        self.level = level
        self.learner = learner
        self.rng = rng
        self.player_batting_frequency = [0] * 7
        self.player_bowling_frequency = [0] * 7

    def history(self, computer_bats):
        if computer_bats:
            return self.player_bowling_frequency
        return self.player_batting_frequency

    def medium_algorithm(self, computer_bats):
        counts = self.history(computer_bats)
        if not any(counts):
            return self.rng.choice(ACTIONS)
        if computer_bats:
            # Avoid the human's common bowling numbers. Keep all choices possible.
            # Zero borrows the bowler's value, so give it a moderate run weight.
            weights = [runs / (1 + count) for runs, count in
                       zip((3.5, 1, 2, 3, 4, 5, 6), counts)]
            return self.rng.choices(ACTIONS, weights=weights, k=1)[0]
        highest = max(counts)
        most_common = self.rng.choice([n for n in ACTIONS if counts[n] == highest])
        if self.rng.random() < 0.5:
            return most_common
        others = [n for n in ACTIONS if n != most_common]
        return self.rng.choices(others, weights=[counts[n] + 1 for n in others], k=1)[0]

    def choose(self, computer_bats, state):
        if self.level == "Easy":
            return self.rng.choice(ACTIONS)
        if self.level == "Medium":
            return self.medium_algorithm(computer_bats)
        return self.learner.choose(computer_bats, state, self.rng)

    def observe(self, computer_bats, state, action, human, runs, wicket, next_state, outcome):
        self.history(computer_bats)[human] += 1
        if self.level == "Hard":
            reward = ball_reward(computer_bats, runs, wicket, outcome)
            self.learner.update(computer_bats, state, action, reward, next_state)


BALLS_PER_OVER = 6
OVER_OPTIONS = (2, 5, 10)
WICKET_OPTIONS = (1, 2, 3)


@dataclass(frozen=True)
class Ball:
    player: int
    computer: int
    runs: int
    wicket: bool


@dataclass
class Innings:
    player_bats: bool
    max_balls: int
    max_wickets: int
    target: int = 0
    total_score: int = 0
    balls_played: int = 0
    wickets_lost: int = 0
    last_ball: Ball = None

    @property
    def balls_left(self):
        return self.max_balls - self.balls_played

    @property
    def wickets_left(self):
        return self.max_wickets - self.wickets_lost

    @property
    def overs_text(self):
        overs, extra_balls = divmod(self.balls_played, BALLS_PER_OVER)
        return f"{overs}.{extra_balls}"

    @property
    def done(self):
        return (self.balls_left <= 0 or self.wickets_left <= 0 or
                (self.target > 0 and self.total_score >= self.target))

    def state(self):
        previous = START if self.last_ball is None else self.last_ball.player
        need = self.target - self.total_score if self.target else None
        return previous, situation(self.balls_left, self.wickets_left, need)

    def score(self, player, computer):
        if self.done:
            raise RuntimeError("This innings has finished")
        if player not in ACTIONS or computer not in ACTIONS:
            raise ValueError("Numbers must be between 0 and 6")
        bat, bowl = (player, computer) if self.player_bats else (computer, player)
        wicket = bat == bowl
        # Both zero is a wicket. Otherwise batting zero takes the bowler's value.
        runs = 0 if wicket else (bowl if bat == 0 else bat)
        self.total_score += runs
        self.wickets_lost += int(wicket)
        self.balls_played += 1
        self.last_ball = Ball(player, computer, runs, wicket)
        return self.last_ball


class Match:
    """Start after the toss. Choose the computer number before accepting input."""

    def __init__(self, level, overs, wickets, player_first, learner=None, rng=None):
        if overs not in OVER_OPTIONS or wickets not in WICKET_OPTIONS:
            raise ValueError("Invalid match settings")
        self.overs = overs
        self.wickets = wickets
        self.level = level
        self.opponent = Opponent(level, learner if learner is not None else QLearner(),
                                 rng if rng is not None else random.Random())
        self.player = Innings(True, overs * BALLS_PER_OVER, wickets)
        self.computer = Innings(False, overs * BALLS_PER_OVER, wickets)
        self.current = self.player if player_first else self.computer
        self.outcome = None  # +1 computer win, -1 player win, 0 draw.
        self._prepare()

    def _prepare(self):
        self._state = self.current.state()
        self._computer_number = self.opponent.choose(not self.current.player_bats, self._state)

    def play_ball(self, player_number):
        if self.outcome is not None:
            raise RuntimeError("This match has finished")
        innings = self.current
        ball = innings.score(player_number, self._computer_number)
        end = innings.done
        if end and innings.target:
            difference = self.computer.total_score - self.player.total_score
            self.outcome = (difference > 0) - (difference < 0)
        # One update per ball. For a match-ending ball, include the outcome in it.
        next_state = None if end else innings.state()
        self.opponent.observe(not innings.player_bats, self._state, ball.computer,
                              ball.player, ball.runs, ball.wicket, next_state, self.outcome)
        if end and self.outcome is None:
            self.current = self.computer if innings.player_bats else self.player
            self.current.target = innings.total_score + 1
        if self.outcome is None:
            self._prepare()
        else:
            self._computer_number = None
        return ball


PROFILES = ("Uniform", "High numbers", "Noisy cycle")
SEED = 42


def fixtures():
    """Each profile plays all nine settings, then repeats one. Alternate openers."""
    for i in range(10):
        for offset, profile in enumerate(PROFILES):
            yield (1 + i * 3 + offset, profile, OVER_OPTIONS[(i + offset) % 3],
                   WICKET_OPTIONS[(i // 3 + offset) % 3], (i + offset) % 2 == 0)


def player_sequence(profile, seed, length, batting):
    """Draw the whole human sequence in advance, with no access to the AI."""
    rng = random.Random(seed)
    if profile == "Uniform":
        return [rng.choice(ACTIONS) for _ in range(length)]
    if profile == "High numbers":
        weights = (2, 1, 1, 1, 3, 3, 5) if batting else (2, 1, 1, 1, 2, 2, 4)
        return rng.choices(ACTIONS, weights=weights, k=length)
    # Advance through 0..6 from a random offset. Replace 25% with a random draw.
    start = rng.choice(ACTIONS)
    return [(start + i) % 7 if rng.random() < 0.75 else rng.choice(ACTIONS)
            for i in range(length)]


def describe(side):
    return {"runs": side.total_score, "wickets": side.wickets_lost,
            "balls": side.balls_played, "overs": side.overs_text}


def simulate(level, fixture, learner, seed):
    index, profile, overs, wickets, first = fixture
    base = seed * 10000 + index * 10
    sequences = {bats: player_sequence(profile, base + int(bats), overs * 6, bats)
                 for bats in (False, True)}
    game = Match(level, overs, wickets, first, learner, random.Random(base + 2))
    deliveries = []
    while game.outcome is None:
        side = game.current
        number = sequences[side.player_bats][side.balls_played]
        ball = game.play_ball(number)
        deliveries.append([ball.player, ball.computer, ball.runs, int(ball.wicket)])
    return {"match": index, "difficulty": level, "profile": profile,
            "overs": overs, "wickets": wickets, "first": "Player" if first else "Computer",
            "player": describe(game.player), "computer": describe(game.computer),
            "winner": {-1: "Player", 0: "Draw", 1: "Computer"}[game.outcome],
            "deliveries": deliveries}


def summary(rows):
    counts = Counter(m["winner"] for m in rows)
    return {side: {"count": counts[side], "percent": round(100 * counts[side] / len(rows), 2)}
            for side in ("Player", "Computer", "Draw")}


def benchmark(seed=SEED):
    report = {"seed": seed, "delivery_columns": ["player", "computer", "runs", "wicket"],
              "levels": {}}
    for level in LEVELS:
        learner = QLearner()
        games = [simulate(level, f, learner, seed) for f in fixtures()]
        report["levels"][level] = {
            "overall": summary(games),
            "by_profile": {p: summary([m for m in games if m["profile"] == p])
                           for p in PROFILES},
            "q_updates": learner.updates,
            "final_epsilon": round(learner.epsilon, 6) if level == "Hard" else None,
            "matches": games,
        }
    return report


def run_benchmark():
    parser = argparse.ArgumentParser(description="Run 30 matches per difficulty")
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--output", type=Path, help="Optional JSON results file")
    args = parser.parse_args()
    results = benchmark(args.seed)
    print(f"30 matches per difficulty, seed {args.seed}, draws included")
    print(f"{'Level':<10}{'Player wins':>16}{'Computer wins':>18}{'Draws':>16}")
    for level, block in results["levels"].items():
        cells = [f"{v['count']} ({v['percent']:.2f}%)" for v in block["overall"].values()]
        print(f"{level:<10}{cells[0]:>16}{cells[1]:>18}{cells[2]:>16}")
    if args.output:
        args.output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


def init_display():
    global screen, width, height, font, small_font, exit_font, button_font, background_image
    pygame.init()
    info = pygame.display.Info()
    screen = pygame.display.set_mode((info.current_w, info.current_h))
    width, height = screen.get_size()
    pygame.display.set_caption("Hand Cricket")
    root = Path(__file__).resolve().parent
    folders = (root / "resources", root / "Handcricket" / "resources",
               Path.cwd() / "Handcricket" / "resources")

    def resource(name):
        return next((str(d / name) for d in folders if (d / name).is_file()), None)

    def load_font(scale):
        size = max(12, int(height * scale))
        try:
            return pygame.font.Font(resource("caramel.otf"), size)
        except (OSError, pygame.error):
            return pygame.font.Font(None, size)

    font = load_font(0.09)
    small_font = load_font(0.07)
    button_font = load_font(0.06)
    exit_font = load_font(0.085)
    background_image = None
    picture = resource("download.jpg")
    if picture:
        try:
            image = pygame.image.load(picture).convert()
            background_image = pygame.transform.smoothscale(image, (width, height))
        except (OSError, pygame.error):
            pass


# Define colors globally
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
DARK_RED = (200, 0, 0)
GREEN = (0, 255, 0)
DARK_GREEN = (0, 200, 0)
YELLOW = (255, 255, 0)
DARK_YELLOW = (200, 200, 0)
PURPLE = (255, 0, 255)
DARK_PURPLE = (200, 0, 200)
BLUE = (0, 0, 255)
DARK_BLUE = (0, 0, 200)
GRAY = (115, 147, 179)


def draw_label(text, face, center, color=BLACK, max_width=None, max_height=None):
    """Keep long labels inside their allotted space even with the custom font."""
    image = face.render(str(text), True, color)
    size_x, size_y = image.get_size()
    if not size_x or not size_y:
        return
    scale = min(1, (max_width or width * 0.94) / size_x,
                (max_height or height) / size_y)
    if scale < 1:
        image = pygame.transform.smoothscale(
            image, (max(1, int(size_x * scale)), max(1, int(size_y * scale))))
    screen.blit(image, image.get_rect(center=center))


class Button:
    def __init__(self, rect, color, hover_color, text, text_color, callback, border_radius=20, game=None):
        self.rect = rect
        self.color = color
        self.hover_color = hover_color
        self.text = text
        self.text_color = text_color
        self.callback = callback
        self.border_radius = border_radius
        self.game = game  # Store the game instance if needed

    def is_hovered(self):
        mouse_pos = pygame.mouse.get_pos()
        return self.rect.collidepoint(mouse_pos)

    def draw_button(self, screen):
        if self.is_hovered():
            pygame.draw.rect(screen, self.hover_color, self.rect, border_radius=self.border_radius)
        else:
            pygame.draw.rect(screen, self.color, self.rect, border_radius=self.border_radius)
        draw_label(self.text, button_font, self.rect.center, self.text_color,
                   self.rect.width * 0.90, self.rect.height * 0.85)

    def handle_click(self, event):
        if (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                and self.rect.collidepoint(event.pos)):
            self.callback()


class MenuScreen:
    def __init__(self, game):
        self.game = game
        menu_button_width = int(width * 0.33)
        menu_button_height = int(height * 0.10)
        menu_button_x = width // 2 - menu_button_width // 2

        self.buttons = [
            Button(pygame.Rect(menu_button_x, int(height * 0.55), menu_button_width, menu_button_height), GREEN, DARK_GREEN, "Play", BLACK, self.start_game, game=self.game),
            Button(pygame.Rect(menu_button_x, int(height * 0.70), menu_button_width, menu_button_height), RED, DARK_RED, "Exit", WHITE, self.exit_game, game=self.game)
        ]

    def start_game(self):
        self.game.current_screen = self.game.game_screen

    def exit_game(self):
        self.game.previous_screen = self.game.current_screen
        self.game.current_screen = self.game.exit_confirmation_screen

    def handle_events(self, event):
        for button in self.buttons:
            button.handle_click(event)

    def render(self):
        screen.fill((22, 42, 68))
        if background_image:
            screen.blit(background_image, (0, 0))  # Draw the background image
        draw_label("Let's play Hand Cricket!", font, (width // 2, int(height * 0.13)), WHITE)
        for button in self.buttons:
            button.draw_button(screen)

class EndScreen:
    def __init__(self, game):
        self.game = game
        self.result_text = self.determine_winner()
        button_width = int(width * 0.33)
        button_height = int(height * 0.10)
        button_x = width // 2 - button_width // 2
        button_y1 = int(height * 0.45)  # 45% from the top
        button_y2 = int(height * 0.60)  # 60% from the top
        button_y3 = int(height * 0.75)  # 75% from the top

        self.buttons = [
            Button(pygame.Rect(button_x, button_y1, button_width, button_height), PURPLE, DARK_PURPLE, "Play again", BLACK, self.game.reset, game=self.game),
            Button(pygame.Rect(button_x, button_y2, button_width, button_height), BLUE, DARK_BLUE, "Difficulty selection", WHITE, self.game.difficulty_reset, game=self.game),
            Button(pygame.Rect(button_x, button_y3, button_width, button_height), YELLOW, DARK_YELLOW, "Exit", BLACK, self.go_to_exit_confirmation_screen, game=self.game)
        ]

    def go_to_exit_confirmation_screen(self):
        self.game.previous_screen = self.game.current_screen
        self.game.current_screen = self.game.exit_confirmation_screen

    def determine_winner(self):
        return {-1: "Player Wins!", 0: "It's a Draw!", 1: "Computer Wins!"}[self.game.match.outcome]

    def handle_events(self, event):
        for button in self.buttons:
            button.handle_click(event)

    def render(self):
        screen.fill(WHITE)
        draw_label(self.result_text, font, (width // 2, int(height * 0.10)))
        for y, name, innings in (
            (0.20, "Player", self.game.match.player),
            (0.28, "Computer", self.game.match.computer),
        ):
            summary = (f"{name}   {innings.total_score}/{innings.wickets_lost}"
                       f"   ({innings.overs_text} overs)")
            draw_label(summary, button_font, (width // 2, int(height * y)),
                       max_height=height * 0.065)
        stats = (f"Session     Wins: {self.game.player_wins}    "
                 f"Losses: {self.game.computer_wins}    Draws: {self.game.draws}")
        draw_label(stats, button_font, (width // 2, int(height * 0.365)),
                   (35, 75, 125), max_height=height * 0.055)
        for button in self.buttons:
            button.draw_button(screen)


class ExitConfirmationScreen:
    def __init__(self, game):
        self.game = game
        button_width = int(width * 0.15)
        button_height = int(height * 0.08)
        button_y = int(height * 0.45)  # 45% from the top
        button_spacing = int(width * 0.05)  # 5% of width as spacing

        button_x1 = width // 2 - button_width - button_spacing // 2
        button_x2 = width // 2 + button_spacing // 2

        self.buttons = [
            Button(pygame.Rect(button_x1, button_y, button_width, button_height), RED, DARK_RED, "Yes", WHITE, self.confirm_exit, game=self.game),
            Button(pygame.Rect(button_x2, button_y, button_width, button_height), GREEN, DARK_GREEN, "No", BLACK, self.cancel_exit, game=self.game)
        ]

    def confirm_exit(self):
        self.game.running = False

    def cancel_exit(self):
        self.game.current_screen = self.game.previous_screen

    def handle_events(self, event):
        for button in self.buttons:
            button.handle_click(event)

    def render(self):
        screen.fill(WHITE)
        draw_label("Are you sure you want to exit?", exit_font, (width // 2, int(height * 0.18)))
        for button in self.buttons:
            button.draw_button(screen)

class GameScreen:
    def __init__(self, game):
        self.game = game
        button_width = int(width * 0.33)
        button_height = int(height * 0.10)
        button_x = width // 2 - button_width // 2
        button_y1 = int(height * 0.30)  # 30% from the top
        button_y2 = int(height * 0.45)  # 45% from the top
        button_y3 = int(height * 0.60)  # 60% from the top

        self.buttons = [
            Button(pygame.Rect(button_x, button_y1, button_width, button_height), PURPLE, DARK_PURPLE, "Easy", BLACK, self.easy_callback, game=self.game),
            Button(pygame.Rect(button_x, button_y2, button_width, button_height), BLUE, DARK_BLUE, "Medium", WHITE, self.medium_callback, game=self.game),
            Button(pygame.Rect(button_x, button_y3, button_width, button_height), YELLOW, DARK_YELLOW, "Hard", BLACK, self.hard_callback, game=self.game)
        ]

    def easy_callback(self):
        self.game.difficulty = "Easy"
        self.game.current_screen = self.game.settings_screen

    def medium_callback(self):
        self.game.difficulty = "Medium"
        self.game.current_screen = self.game.settings_screen

    def hard_callback(self):
        self.game.difficulty = "Hard"
        self.game.current_screen = self.game.settings_screen

    def handle_events(self, event):
        for button in self.buttons:
            button.handle_click(event)

    def render(self):
        screen.fill(WHITE)
        text = font.render("Choose Difficulty", True, BLACK)
        textpos = text.get_rect(centerx=(width // 2))
        textpos.top = int(height * 0.08)  # 8% from the top
        screen.blit(text, textpos)

        for button in self.buttons:
            button.draw_button(screen)


class Dropdown:
    """A numeric selector. Its open list consumes the click that closes it."""

    def __init__(self, rect, options, selected):
        self.rect = rect
        self.options = options
        self.selected = selected
        self.expanded = False

    def option_rect(self, index):
        return self.rect.move(0, (index + 1) * self.rect.height)

    def select_at(self, pos):
        for i, value in enumerate(self.options):
            if self.option_rect(i).collidepoint(pos):
                self.selected = value
                break
        self.expanded = False

    def draw(self):
        rect = self.rect
        pygame.draw.rect(screen, (233, 240, 250), rect, border_radius=10)
        pygame.draw.rect(screen, (51, 80, 130), rect, width=2, border_radius=10)
        draw_label(self.selected, button_font, rect.center,
                   max_height=rect.height * 0.8)
        x, y = rect.right - rect.width // 8, rect.centery
        d = max(3, min(rect.width // 18, rect.height // 7))
        dy = -d if self.expanded else d
        pygame.draw.polygon(screen, BLACK, [(x - d, y - dy // 2),
                                            (x + d, y - dy // 2), (x, y + dy)])
        if self.expanded:
            for index, value in enumerate(self.options):
                row = self.option_rect(index)
                color = (205, 224, 255) if row.collidepoint(pygame.mouse.get_pos()) else WHITE
                pygame.draw.rect(screen, color, row)
                pygame.draw.rect(screen, GRAY, row, width=1)
                draw_label(value, button_font, row.center, max_height=row.height * 0.8)


class SettingsScreen:
    def __init__(self, game):
        self.game = game
        self.overs_dropdown = Dropdown(
            pygame.Rect(width * 0.20, height * 0.31, width * 0.26, height * 0.085),
            OVER_OPTIONS, game.max_overs)
        self.wickets_dropdown = Dropdown(
            pygame.Rect(width * 0.54, height * 0.31, width * 0.26, height * 0.085),
            WICKET_OPTIONS, game.max_wickets)
        self.dropdowns = (self.overs_dropdown, self.wickets_dropdown)
        self.buttons = [
            Button(pygame.Rect(width * 0.20, height * 0.76, width * 0.26, height * 0.1),
                   (225, 231, 240), (200, 210, 225), "Back", BLACK, self.go_back),
            Button(pygame.Rect(width * 0.54, height * 0.76, width * 0.26, height * 0.1),
                   GREEN, DARK_GREEN, "Play", BLACK, self.to_play),
        ]

    def go_back(self):
        self.game.current_screen = self.game.game_screen

    def to_play(self):
        self.game.max_overs = self.overs_dropdown.selected
        self.game.max_wickets = self.wickets_dropdown.selected
        self.game.current_screen = self.game.toss_screen

    def handle_events(self, event):
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        for dropdown in self.dropdowns:
            if dropdown.rect.collidepoint(event.pos):
                was_open = dropdown.expanded
                for other in self.dropdowns:
                    other.expanded = False
                dropdown.expanded = not was_open
                return
        for dropdown in self.dropdowns:
            if dropdown.expanded:
                dropdown.select_at(event.pos)
                return
        for button in self.buttons:
            button.handle_click(event)

    def render(self):
        screen.fill(WHITE)
        draw_label("Match settings", font, (width // 2, int(height * 0.12)))
        for name, dropdown in zip(("Overs", "Wickets"), self.dropdowns):
            draw_label(name, small_font, (dropdown.rect.centerx, int(height * 0.25)),
                       max_width=dropdown.rect.width, max_height=height * 0.075)
            dropdown.draw()
        if not any(dropdown.expanded for dropdown in self.dropdowns):
            balls = BALLS_PER_OVER * self.overs_dropdown.selected
            wickets = self.wickets_dropdown.selected
            label = "wicket" if wickets == 1 else "wickets"
            draw_label(f"{balls} balls and {wickets} {label} per innings",
                       button_font, (width // 2, int(height * 0.55)))
        for button in self.buttons:
            button.draw_button(screen)


class TossScreen:
    def __init__(self, game):
        self.game = game
        button_width = int(width * 0.33)
        button_height = int(height * 0.10)
        button_x = width // 2 - button_width // 2
        button_y1 = int(height * 0.55)  # 55% from the top
        button_y2 = int(height * 0.70)  # 70% from the top

        self.buttons = [
            Button(pygame.Rect(button_x, button_y1, button_width, button_height), GREEN, DARK_GREEN, "Even", BLACK, self.even_toss, game=self.game),
            Button(pygame.Rect(button_x, button_y2, button_width, button_height), GREEN, DARK_GREEN, "Odd", BLACK, self.odd_toss, game=self.game)
        ]

    def even_toss(self):
        self.game.user_choice = "Even"
        self.game.current_screen = self.game.toss_decision_screen

    def odd_toss(self):
        self.game.user_choice = "Odd"
        self.game.current_screen = self.game.toss_decision_screen

    def handle_events(self, event):
        for button in self.buttons:
            button.handle_click(event)

    def render(self):
        screen.fill(WHITE)
        text = font.render("Toss", True, BLACK)
        textpos = text.get_rect(centerx=(width // 2))
        textpos.top = int(height * 0.08)  # 8% from the top
        screen.blit(text, textpos)
        for button in self.buttons:
            button.draw_button(screen)

class BaseScreen:
    def __init__(self, game, mode=None):
        self.game = game
        self.mode = mode
        # Seven numeric moves, shared by the toss and both innings.
        button_width = int(width * 0.07)
        button_height = int(height * 0.10)
        button_spacing = int(width * 0.025)
        total_buttons_width = button_width * 7 + button_spacing * 6
        offset = int (width * 0.006)  # Offset for centering
        start_x = (width - total_buttons_width) // 2 + offset

        self.number_buttons = [
            Button(
                pygame.Rect(
                    (start_x + i * (button_width + button_spacing), int(height * 0.80), button_width, button_height)
                ),
                YELLOW if i == 0 else GREEN,       # 0 is visually distinct (gives opponent's number)
                DARK_YELLOW if i == 0 else DARK_GREEN,
                str(i),
                BLACK,
                lambda i=i: self.number_callback(i),
                game=self.game
            )
            for i in range(7)
        ]
        self.result_text = ""

    def handle_events(self, event):
        for button in self.number_buttons:
            button.handle_click(event)

    def number_callback(self, number):
        if self.game.input_lock or self.game.current_screen is not self:
            return
        self.calculate_result(number)
        # Keep showing the completed turn, even if it changed the active screen.
        self.game.show_turn(self)

    def render(self):
        self.render_player_computer_choices()
        for button in self.number_buttons:
            button.draw_button(screen)

    def render_player_computer_choices(self):
        for x, label, value in zip((0.25, 0.75), ("Player", "Computer"), self.last_choices):
            draw_label(label, small_font, (int(width * x), int(height * 0.26)),
                       max_width=width * 0.4, max_height=height * 0.07)
            draw_label(value, small_font, (int(width * x), int(height * 0.34)),
                       max_height=height * 0.07)
        color = DARK_RED if self.result_text == "Wicket!" else (0, 112, 56)
        draw_label(self.result_text, button_font, (width // 2, int(height * 0.425)),
                   color, max_height=height * 0.066)


class TossDecisionScreen(BaseScreen):
    def __init__(self, game):
        super().__init__(game, mode="toss")
        # Separate RNG and no call to Opponent.observe for a toss.
        self.toss_number = game.toss_rng.choice(ACTIONS)
        self.last_choices = ("-", "-")

    def calculate_result(self, number):
        self.last_choices = (number, self.toss_number)
        even = (number + self.toss_number) % 2 == 0
        if even == (self.game.user_choice == "Even"):
            self.result_text = "Player wins the toss."
            self.game.current_screen = self.game.bat_bowl_choice_screen
        else:
            player_first = self.game.toss_rng.choice((True, False))
            self.result_text = ("Computer chose to bowl first" if player_first
                                else "Computer chose to bat first")
            self.game.start_match(player_first)

    def render(self):
        screen.fill(WHITE)
        draw_label("Choose a number", font, (width // 2, int(height * 0.12)))
        super().render()


class BatBowlChoiceScreen:
    def __init__(self, game):
        self.game = game
        button_width = int(width * 0.33)
        button_height = int(height * 0.10)
        button_x = width // 2 - button_width // 2
        button_y1 = int(height * 0.35)  # 35% from the top
        button_y2 = int(height * 0.50)  # 50% from the top

        self.buttons = [
            Button(pygame.Rect(button_x, button_y1, button_width, button_height), GREEN, DARK_GREEN, "Bat", BLACK, self.choose_bat, game=self.game),
            Button(pygame.Rect(button_x, button_y2, button_width, button_height), BLUE, DARK_BLUE, "Bowl", WHITE, self.choose_bowl, game=self.game)
        ]

    def choose_bat(self):
        self.game.start_match(True)

    def choose_bowl(self):
        self.game.start_match(False)

    def handle_events(self, event):
        for button in self.buttons:
            button.handle_click(event)

    def render(self):
        screen.fill(WHITE)
        draw_label("Choose to Bat or Bowl", font, (width // 2, int(height * 0.12)))
        for button in self.buttons:
            button.draw_button(screen)


class InningsScreen(BaseScreen):
    """Display the matching innings even during the one-second handover."""

    def __init__(self, game, mode):
        super().__init__(game, mode)
        self.player_bats = mode == "batting"
        self.last_choices = ("-", "-")

    @property
    def innings(self):
        return self.game.match.player if self.player_bats else self.game.match.computer

    def calculate_result(self, number):
        match = self.game.match
        previous = self.innings.total_score
        ball = match.play_ball(number)
        self.last_choices = (ball.player, ball.computer)
        if ball.wicket:
            self.result_text = "Wicket!"
        elif self.player_bats and self.innings.total_score // 50 > previous // 50:
            milestone = self.innings.total_score // 50 * 50
            self.result_text = f"Congratulations! You reached {milestone} runs!"
        else:
            self.result_text = "+1 run" if ball.runs == 1 else f"+{ball.runs} runs"
        if match.outcome is not None:
            self.game.set_end_screen()
        else:
            self.game.show_innings()

    def render(self):
        innings = self.innings
        screen.fill(WHITE)
        title = "Batting" if self.player_bats else "Bowling"
        draw_label(title, font, (width // 2, int(height * 0.115)), max_height=height * 0.105)
        score = (f"Score: {innings.total_score}/{innings.wickets_lost}      "
                 f"Overs: {innings.overs_text} / {self.game.max_overs}")
        draw_label(score, small_font, (width // 2, int(height * 0.525)),
                   max_height=height * 0.078)
        ball_word = "ball" if innings.balls_left == 1 else "balls"
        wicket_word = "wicket" if innings.wickets_left == 1 else "wickets"
        remaining = (f"{innings.balls_left} {ball_word} left      "
                     f"{innings.wickets_left} {wicket_word} left")
        draw_label(remaining, button_font, (width // 2, int(height * 0.61)),
                   max_height=height * 0.064)
        status = ""
        if innings.target:
            needed = max(0, innings.target - innings.total_score)
            subject = "You need" if self.player_bats else "Computer needs"
            unit = "run" if needed == 1 else "runs"
            if not needed:
                status = "Target reached!"
            elif innings.balls_left and innings.wickets_left:
                status = f"Target: {innings.target}      {subject} {needed} {unit} to win"
            else:
                status = "End of match"
        elif innings.done:
            status = f"End of innings      Target: {innings.total_score + 1}"
        draw_label(status, button_font, (width // 2, int(height * 0.7)),
                   (30, 66, 141), max_height=height * 0.07)
        super().render()


class BattingScreen(InningsScreen):
    def __init__(self, game):
        super().__init__(game, mode="batting")


class BowlingScreen(InningsScreen):
    def __init__(self, game):
        super().__init__(game, mode="bowling")


class Game:
    TURN_MS = 1000

    def __init__(self, save_path=None):
        self.running = True
        self.save_path = (Path(save_path) if save_path is not None else
                          Path.home() / ".handcricket" / "q-v1.npz")
        self.learner = QLearner.load(self.save_path)
        self.toss_rng = random.Random()
        self.ai_rng = random.Random()
        self.max_overs = OVER_OPTIONS[0]
        self.max_wickets = WICKET_OPTIONS[0]
        self.difficulty = None
        self.player_wins = self.computer_wins = self.draws = 0
        self.menu_screen = MenuScreen(self)
        self.game_screen = GameScreen(self)
        self.exit_confirmation_screen = ExitConfirmationScreen(self)
        self.reset()
        self.current_screen = self.menu_screen

    def reset(self):
        """Keep session counters, the chosen settings and learned values."""
        self.match = None
        self.previous_screen = None
        self.user_choice = None
        self.feedback_screen = None
        self.release_at = 0
        self.settings_screen = SettingsScreen(self)
        self.toss_screen = TossScreen(self)
        self.toss_decision_screen = TossDecisionScreen(self)
        self.bat_bowl_choice_screen = BatBowlChoiceScreen(self)
        self.batting_screen = BattingScreen(self)
        self.bowling_screen = BowlingScreen(self)
        self.end_screen = None
        self.current_screen = self.toss_screen

    def difficulty_reset(self):
        self.reset()
        self.difficulty = None
        self.current_screen = self.game_screen

    def start_match(self, player_first):
        self.match = Match(self.difficulty, self.max_overs, self.max_wickets,
                           player_first, self.learner, self.ai_rng)
        self.show_innings()

    def show_innings(self):
        self.current_screen = (self.batting_screen if self.match.current.player_bats
                               else self.bowling_screen)

    def save_progress(self):
        if self.learner.dirty:
            try:
                self.learner.save(self.save_path)
            except OSError as exc:
                warnings.warn(f"Could not save learning progress to {self.save_path}: {exc}")

    def set_end_screen(self):
        if self.match.outcome == -1:
            self.player_wins += 1
        elif self.match.outcome == 1:
            self.computer_wins += 1
        else:
            self.draws += 1
        self.save_progress()
        self.end_screen = EndScreen(self)
        self.current_screen = self.end_screen

    @property
    def input_lock(self):
        return self.feedback_screen is not None

    def show_turn(self, screen_to_show):
        self.feedback_screen = screen_to_show
        self.release_at = pygame.time.get_ticks() + self.TURN_MS

    def update(self):
        if self.input_lock and pygame.time.get_ticks() >= self.release_at:
            self.feedback_screen = None

    def handle_events(self):
        clicked = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return
            if self.input_lock:
                continue
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if clicked:
                    continue
                clicked = True
            self.current_screen.handle_events(event)

    def render_screen(self):
        (self.feedback_screen or self.current_screen).render()
        pygame.display.flip()

    def run(self):
        clock = pygame.time.Clock()
        try:
            while self.running:
                self.handle_events()
                self.update()
                self.render_screen()
                clock.tick(60)
        finally:
            self.save_progress()


def main():
    try:
        init_display()
        Game().run()
    finally:
        pygame.quit()


if __name__ == "__main__":
    if "--benchmark" in sys.argv:
        sys.argv.remove("--benchmark")
        run_benchmark()
    else:
        main()
