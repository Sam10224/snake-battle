# Snake Battle

Snake Battle is a modern, competitive take on the classic Snake game, built with Python and Pygame. Play against a smart computer-controlled snake on a large grid, using keyboard or gamepad controls. The game features smooth graphics, a scoring HUD, and an AI opponent that uses pathfinding to chase food and avoid collisions.

## Features

- **Player vs Computer**: Compete against an AI snake that uses breadth-first search to find food and avoid obstacles.
- **Modern Controls**: Supports keyboard (arrows/WASD) and gamepad input.
- **Large Play Area**: 60x40 grid with a visible HUD and subtle grid lines.
- **Smooth Graphics**: Clean, modern visuals with colored snakes and food.
- **Pause & Restart**: Pause the game or restart at any time.

## Controls

- **Move**: Arrow keys, WASD, or gamepad
- **Pause**: `P`
- **Restart**: `R`

## How to Run

1. Install Python 3.8+ and [Pygame](https://www.pygame.org/):
   ```bash
   pip install pygame
   ```
2. Run the game:
   ```bash
   python main.py
   ```

## Gameplay

- Eat food to grow and score points.
- Avoid running into walls, yourself, or the other snake.
- The game ends if either snake crashes or the board is full.
- The winner is displayed at the end of each round.

## File Overview

- `main.py` — All game logic, rendering, and controls.

## License

This project is provided as-is for educational and entertainment purposes.
