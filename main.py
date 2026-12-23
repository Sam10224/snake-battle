import random
from collections import deque

import pygame
from pygame import Vector2

# -----------------------------------------------------------------------------
# Configuration
# -----------------------------------------------------------------------------
GRID_SIZE = 20
COLS = 60
ROWS = 40
HUD_HEIGHT = 52

BOARD_WIDTH = GRID_SIZE * COLS
BOARD_HEIGHT = GRID_SIZE * ROWS
WINDOW_WIDTH = BOARD_WIDTH
WINDOW_HEIGHT = BOARD_HEIGHT + HUD_HEIGHT

FPS = 60
MOVE_INTERVAL_MS = 100
MOVE_EVENT = pygame.USEREVENT + 1

BLACK = (12, 14, 18)
HUD_BG = (25, 29, 36)
GRID_LINE = (22, 25, 31)
WHITE = (240, 244, 248)
GREEN = (45, 220, 100)
GREEN_HEAD = (120, 255, 155)
BLUE = (60, 170, 255)
BLUE_HEAD = (150, 215, 255)
RED = (255, 75, 75)
YELLOW = (255, 215, 80)

DIRECTIONS = (
    Vector2(1, 0),   # right
    Vector2(0, 1),   # down
    Vector2(-1, 0),  # left
    Vector2(0, -1),  # up
)


def cell(position: Vector2) -> tuple[int, int]:
    """Convert a grid position to a hashable integer coordinate."""
    return int(position.x), int(position.y)


def inside_board(position: tuple[int, int]) -> bool:
    x, y = position
    return 0 <= x < COLS and 0 <= y < ROWS


# -----------------------------------------------------------------------------
# Game objects
# -----------------------------------------------------------------------------
class Food:
    def __init__(self, occupied: set[tuple[int, int]] | None = None):
        self.pos: Vector2 | None = self.gen_pos(occupied or set())

    def gen_pos(self, occupied: set[tuple[int, int]]) -> Vector2 | None:
        """Choose an empty grid cell. Return None if the board is full."""
        available = [
            (x, y)
            for x in range(COLS)
            for y in range(ROWS)
            if (x, y) not in occupied
        ]
        if not available:
            return None
        return Vector2(random.choice(available))

    def draw(self, screen: pygame.Surface) -> None:
        if self.pos is None:
            return

        rect = pygame.Rect(
            int(self.pos.x * GRID_SIZE + 3),
            int(HUD_HEIGHT + self.pos.y * GRID_SIZE + 3),
            GRID_SIZE - 6,
            GRID_SIZE - 6,
        )
        pygame.draw.rect(screen, RED, rect, border_radius=5)


class Snake:
    def __init__(
        self,
        direction: tuple[int, int],
        body: list[Vector2],
        color: tuple[int, int, int],
        head_color: tuple[int, int, int],
    ):
        self.direction = Vector2(direction)
        self.body = [Vector2(part) for part in body]
        self.color = color
        self.head_color = head_color

    def set_direction(self, new_direction: Vector2 | tuple[int, int]) -> None:
        """Change direction, rejecting invalid and 180-degree turns."""
        direction = Vector2(new_direction)
        if direction.length_squared() != 1:
            return
        if direction == -self.direction:
            return
        self.direction = direction

    def next_head(self) -> Vector2:
        return self.body[0] + self.direction

    def move(self, grow: bool = False) -> None:
        self.body.insert(0, self.next_head())
        if not grow:
            self.body.pop()

    def draw(self, screen: pygame.Surface) -> None:
        for index, part in enumerate(self.body):
            inset = 1 if index else 0
            rect = pygame.Rect(
                int(part.x * GRID_SIZE + inset),
                int(HUD_HEIGHT + part.y * GRID_SIZE + inset),
                GRID_SIZE - inset * 2,
                GRID_SIZE - inset * 2,
            )
            color = self.head_color if index == 0 else self.color
            pygame.draw.rect(screen, color, rect, border_radius=4)


class Player(Snake):
    def __init__(self):
        super().__init__(
            direction=(0, 1),
            body=[Vector2(10, 11), Vector2(10, 10), Vector2(10, 9)],
            color=GREEN,
            head_color=GREEN_HEAD,
        )


class Computer(Snake):
    """Computer snake using breadth-first search to find food."""

    def __init__(self):
        super().__init__(
            direction=(1, 0),
            body=[Vector2(40, 11), Vector2(39, 11), Vector2(38, 11)],
            color=BLUE,
            head_color=BLUE_HEAD,
        )

    def choose_direction(
        self,
        food: Vector2 | None,
        other_body: list[Vector2],
    ) -> None:
        if food is None:
            return

        start = cell(self.body[0])
        target = cell(food)

        # Treat both snakes' bodies as obstacles. This is intentionally
        # conservative: the AI will not plan through a segment that may move.
        blocked = {cell(part) for part in self.body[1:]}
        blocked.update(cell(part) for part in other_body)

        # Search the board for a shortest safe path to the food.
        queue = deque([start])
        visited = {start}
        first_step: dict[tuple[int, int], Vector2] = {}
        reverse_direction = -self.direction

        while queue:
            current = queue.popleft()
            for direction in DIRECTIONS:
                if current == start and direction == reverse_direction:
                    continue

                next_cell = (
                    current[0] + int(direction.x),
                    current[1] + int(direction.y),
                )
                if not inside_board(next_cell):
                    continue
                if next_cell in blocked or next_cell in visited:
                    continue

                visited.add(next_cell)
                first_step[next_cell] = (
                    direction if current == start else first_step[current]
                )

                if next_cell == target:
                    self.direction = first_step[next_cell]
                    return

                queue.append(next_cell)

        # No path to the food was found. Prefer a safe move that leaves the AI
        # with the largest reachable area; use food distance to break ties.
        choices: list[tuple[int, int, Vector2]] = []
        occupied_after_move = blocked | {start}

        for direction in DIRECTIONS:
            if direction == reverse_direction:
                continue

            candidate = (
                start[0] + int(direction.x),
                start[1] + int(direction.y),
            )
            if not inside_board(candidate) or candidate in blocked:
                continue

            area = self._reachable_area(candidate, occupied_after_move)
            distance = abs(candidate[0] - target[0]) + abs(candidate[1] - target[1])
            choices.append((area, -distance, direction))

        if choices:
            self.direction = max(choices, key=lambda item: (item[0], item[1]))[2]

    @staticmethod
    def _reachable_area(
        start: tuple[int, int],
        blocked: set[tuple[int, int]],
    ) -> int:
        queue = deque([start])
        visited = {start}

        while queue:
            x, y = queue.popleft()
            for direction in DIRECTIONS:
                candidate = (x + int(direction.x), y + int(direction.y))
                if not inside_board(candidate):
                    continue
                if candidate in blocked or candidate in visited:
                    continue
                visited.add(candidate)
                queue.append(candidate)

        return len(visited)


# -----------------------------------------------------------------------------
# Game controller
# -----------------------------------------------------------------------------
class Game:
    def __init__(self):
        pygame.init()
        pygame.joystick.init()

        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Snake Battle")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Arial", 22, bold=True)
        self.small_font = pygame.font.SysFont("Arial", 16)
        self.large_font = pygame.font.SysFont("Arial", 44, bold=True)

        self.joysticks: list[pygame.joystick.JoystickType] = []
        for index in range(pygame.joystick.get_count()):
            joystick = pygame.joystick.Joystick(index)
            joystick.init()
            self.joysticks.append(joystick)

        self.player_score = 0
        self.computer_score = 0
        self.paused = False
        self.game_over = False
        self.result = ""
        self.reset_round()

    def reset_round(self) -> None:
        self.player = Player()
        self.computer = Computer()
        occupied = {cell(part) for part in self.player.body + self.computer.body}
        self.food = Food(occupied)
        self.paused = False
        self.game_over = False
        self.result = ""

    def restart(self) -> None:
        self.player_score = 0
        self.computer_score = 0
        self.reset_round()

    def update(self) -> None:
        if self.paused or self.game_over:
            return

        self.computer.choose_direction(self.food.pos, self.player.body)

        old_player_head = cell(self.player.body[0])
        old_computer_head = cell(self.computer.body[0])
        player_next = cell(self.player.next_head())
        computer_next = cell(self.computer.next_head())

        player_eats = self.food.pos is not None and player_next == cell(self.food.pos)
        computer_eats = self.food.pos is not None and computer_next == cell(self.food.pos)

        # Move both snakes before checking collisions so movement is simultaneous.
        self.player.move(grow=player_eats)
        self.computer.move(grow=computer_eats)

        player_dead = self._is_dead(self.player, self.computer)
        computer_dead = self._is_dead(self.computer, self.player)

        # Explicitly catch a head-to-head collision or the snakes swapping cells.
        new_player_head = cell(self.player.body[0])
        new_computer_head = cell(self.computer.body[0])
        swapped_heads = (
            new_player_head == old_computer_head
            and new_computer_head == old_player_head
        )
        if new_player_head == new_computer_head or swapped_heads:
            player_dead = True
            computer_dead = True

        if player_dead or computer_dead:
            self.game_over = True
            if player_dead and computer_dead:
                self.result = "It's a draw!"
            elif player_dead:
                self.result = "Computer wins!"
            else:
                self.result = "Player wins!"
            return

        if player_eats:
            self.player_score += 1
        if computer_eats:
            self.computer_score += 1

        if player_eats or computer_eats:
            occupied = {
                cell(part)
                for part in self.player.body + self.computer.body
            }
            self.food.pos = self.food.gen_pos(occupied)
            if self.food.pos is None:
                self.game_over = True
                self.result = "The board is full!"

    @staticmethod
    def _is_dead(snake: Snake, other: Snake) -> bool:
        head = cell(snake.body[0])
        if not inside_board(head):
            return True
        if head in {cell(part) for part in snake.body[1:]}:
            return True
        return head in {cell(part) for part in other.body}
        return False

    def _handle_key(self, key: int) -> None:
        key_directions = {
            pygame.K_UP: Vector2(0, -1),
            pygame.K_w: Vector2(0, -1),
            pygame.K_DOWN: Vector2(0, 1),
            pygame.K_s: Vector2(0, 1),
            pygame.K_LEFT: Vector2(-1, 0),
            pygame.K_a: Vector2(-1, 0),
            pygame.K_RIGHT: Vector2(1, 0),
            pygame.K_d: Vector2(1, 0),
        }

        if key in key_directions:
            self.player.set_direction(key_directions[key])
        elif key == pygame.K_p and not self.game_over:
            self.paused = not self.paused
        elif key == pygame.K_r:
            self.restart()

    def _handle_joystick_event(self, event: pygame.event.Event) -> None:
        # Standard gamepad D-pad. Pygame reports positive hat-y as UP.
        if event.type == pygame.JOYHATMOTION:
            x, y = event.value
            if x:
                self.player.set_direction((x, 0))
            elif y:
                self.player.set_direction((0, -y))

        # Optional support for the button numbering used by the original code.
        # Button layouts differ between controllers; the D-pad hat is preferred.
        elif event.type == pygame.JOYBUTTONDOWN:
            button_directions = {
                11: (0, -1),  # up
                12: (0, 1),   # down
                13: (-1, 0),  # left
                14: (1, 0),   # right
            }
            if event.button in button_directions:
                self.player.set_direction(button_directions[event.button])

        # Analog-stick support with a small dead zone.
        elif event.type == pygame.JOYAXISMOTION and abs(event.value) > 0.5:
            if event.axis == 0:
                self.player.set_direction((1 if event.value > 0 else -1, 0))
            elif event.axis == 1:
                self.player.set_direction((0, 1 if event.value > 0 else -1))

    def draw(self) -> None:
        self.screen.fill(BLACK)

        # HUD
        pygame.draw.rect(self.screen, HUD_BG, (0, 0, WINDOW_WIDTH, HUD_HEIGHT))
        pygame.draw.line(
            self.screen,
            (55, 62, 72),
            (0, HUD_HEIGHT - 1),
            (WINDOW_WIDTH, HUD_HEIGHT - 1),
            2,
        )

        player_text = self.font.render(
            f"PLAYER  {self.player_score}", True, GREEN_HEAD
        )
        computer_text = self.font.render(
            f"CPU  {self.computer_score}", True, BLUE_HEAD
        )
        controls_text = self.small_font.render(
            "Move: Arrows / WASD / Gamepad     P: Pause     R: Restart",
            True,
            WHITE,
        )
        self.screen.blit(player_text, (16, 13))
        self.screen.blit(
            computer_text,
            (WINDOW_WIDTH - computer_text.get_width() - 16, 13),
        )
        self.screen.blit(
            controls_text,
            (
                (WINDOW_WIDTH - controls_text.get_width()) // 2,
                18,
            ),
        )

        # A subtle grid makes movement easier to follow.
        for x in range(0, BOARD_WIDTH, GRID_SIZE):
            pygame.draw.line(
                self.screen,
                GRID_LINE,
                (x, HUD_HEIGHT),
                (x, WINDOW_HEIGHT),
            )
        for y in range(HUD_HEIGHT, WINDOW_HEIGHT, GRID_SIZE):
            pygame.draw.line(
                self.screen,
                GRID_LINE,
                (0, y),
                (WINDOW_WIDTH, y),
            )

        self.food.draw(self.screen)
        self.player.draw(self.screen)
        self.computer.draw(self.screen)

        if self.paused or self.game_over:
            self._draw_overlay()

        pygame.display.flip()

    def _draw_overlay(self) -> None:
        overlay = pygame.Surface((WINDOW_WIDTH, BOARD_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 175))
        self.screen.blit(overlay, (0, HUD_HEIGHT))

        if self.game_over:
            heading = self.large_font.render(self.result, True, YELLOW)
            instruction = self.font.render(
                "Press R to play again or close the window to quit",
                True,
                WHITE,
            )
        else:
            heading = self.large_font.render("PAUSED", True, YELLOW)
            instruction = self.font.render("Press P to resume", True, WHITE)

        center_x = WINDOW_WIDTH // 2
        center_y = HUD_HEIGHT + BOARD_HEIGHT // 2
        self.screen.blit(
            heading,
            (center_x - heading.get_width() // 2, center_y - 45),
        )
        self.screen.blit(
            instruction,
            (center_x - instruction.get_width() // 2, center_y + 15),
        )

    def run(self) -> None:
        pygame.time.set_timer(MOVE_EVENT, MOVE_INTERVAL_MS)
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    self._handle_key(event.key)
                elif event.type in (
                    pygame.JOYHATMOTION,
                    pygame.JOYBUTTONDOWN,
                    pygame.JOYAXISMOTION,
                ):
                    self._handle_joystick_event(event)
                elif event.type == MOVE_EVENT:
                    self.update()

            self.draw()
            self.clock.tick(FPS)

        pygame.time.set_timer(MOVE_EVENT, 0)
        pygame.quit()


def main() -> None:
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
