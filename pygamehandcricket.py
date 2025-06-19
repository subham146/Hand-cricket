import pygame
import random
from collections import defaultdict
import numpy as np

# Q-table  parameters
states = list(range(7))  # Possible states (0 to 6)
actions = list(range(7))  # Possible actions (0 to 6)
batting_q_table = np.zeros((len(states), len(actions)))  # Initialize Batting Q-table with zeros
bowling_q_table = np.zeros((len(states), len(actions)))  # Initialize Bowling Q-table with zeros
alpha = 0.1  # Learning rate
gamma = 0.9  # Discount factor
epsilon = 0.2  # Exploration rate

# Initialize Pygame
pygame.init()

# Set the screen size
display_info = pygame.display.Info()
width, height = display_info.current_w, display_info.current_h

# Create the screen
screen = pygame.display.set_mode((width, height))

# Set the screen title
pygame.display.set_caption("Hand Cricket")

# Load the desired font from the system
# Replace 'path/to/your/font.ttf' with the actual path to your font file
try:
    custom_font_path = 'Handcricket/resources/caramel.otf'
    font = pygame.font.Font(custom_font_path, int(height * 0.09))
    small_font = pygame.font.Font(custom_font_path, int(height * 0.07))
    small_font2 = pygame.font.Font(custom_font_path, int(height * 0.065))
    button_font = pygame.font.Font(custom_font_path, int(height * 0.06))
    exit_font = pygame.font.Font(custom_font_path, int(height * 0.085))
    print("Custom font loaded successfully")
except FileNotFoundError:
    print("Font file not found. Using default font.")
    font = pygame.font.SysFont(None, int(height * 0.09))
    small_font = pygame.font.SysFont(None, int(height * 0.07))
    small_font2 = pygame.font.SysFont(None, int(height * 0.065))
    button_font = pygame.font.SysFont(None, int(height * 0.06))
    exit_font = pygame.font.SysFont(None, int(height * 0.085))
    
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


# Load the background image
# Load the background image with error handling
try:
    background_image = pygame.image.load('Handcricket/resources/download.jpg')
    background_image = pygame.transform.smoothscale(background_image, (width, height))
except (pygame.error, FileNotFoundError)  as e:
    print(f"Unable to load background image: {e}")
    background_image = None





class Button:
    def __init__(self, rect, color, hover_color, text, text_color, callback, border_radius=20, game= None):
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
        button_text = button_font.render(self.text, True, self.text_color)
        button_text_rect = button_text.get_rect(center=self.rect.center)
        screen.blit(button_text, button_text_rect)

    def handle_click(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # Prevent ghost click: only allow if mouse was not already down
            if self.is_hovered():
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
        if background_image:
            screen.blit(background_image, (0, 0))  # Draw the background image
        text = font.render("Let's play Hand Cricket!", True, WHITE)
        textpos = text.get_rect(centerx=(width // 2))
        textpos.top = int(height * 0.08)  # 8% from the top
        screen.blit(text, textpos)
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
        if self.game.player_score > self.game.computer_score:
            print(f"player score: {self.game.player_score}")
            print(f"computer score: {self.game.computer_score}")
            return f"Player Wins!"
        elif self.game.player_score < self.game.computer_score:
            print(f"player score: {self.game.player_score}")
            print(f"computer score: {self.game.computer_score}")
            return f"Computer Wins!"
        else:
            print(f"player score: {self.game.player_score}")
            print(f"computer score: {self.game.computer_score}")
            return f"It's a Draw!"

    def handle_events(self, event):
        for button in self.buttons:
            button.handle_click(event)

    def render(self):
        screen.fill(WHITE)
        result_surface = font.render(self.result_text, True, BLACK)
        result_rect = result_surface.get_rect(center=(width // 2, height // 2 - 100))
        screen.blit(result_surface, result_rect)

        for button in self.buttons:
            button.draw_button(screen)

        pygame.display.flip()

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
        text = exit_font.render("Are you sure you want to exit?", True, BLACK)
        textpos = text.get_rect(centerx=(width // 2))
        textpos.top = int(height * 0.15)  # 8% from the top
        screen.blit(text, textpos)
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

class SettingsScreen: 
    def __init__(self, game):
        self.game = game
        menu_button_width = int(width * 0.33)
        menu_button_height = int(height * 0.10)
        menu_button_x = width // 2 - menu_button_width // 2

        self.buttons = [
            Button(pygame.Rect(menu_button_x, int(height * 0.65), menu_button_width, menu_button_height), GREEN, DARK_GREEN, "Play", BLACK, self.to_play, game=self.game)
        ]

        # Example dropdown for overs selection
        dropdown_width = int(width * 0.18)
        dropdown_height = int(height * 0.07)
        dropdown_x = int (width * 0.60)  # Centered horizontally
        dropdown_y = int(height * 0.40)
        self.overs_dropdown = Dropdown(
            pygame.Rect(dropdown_x, dropdown_y, dropdown_width, dropdown_height),
            ["2 Overs", "5 Overs", "10 Overs"],
            button_font
        )

        # Example dropdown for wickets selection
        dropdown1_x = int(width * 0.60)  # Centered horizontally
        dropdown1_y = int(height * 0.50)
        self.wickets_dropdown = Dropdown(
            pygame.Rect(dropdown1_x, dropdown1_y , dropdown_width, dropdown_height),
            ["1 Wicket", "2 Wickets", "3 Wickets"],
            button_font
        )

    def to_play(self):
        self.game.current_screen = self.game.toss_screen

    def handle_events(self, event):
        self.overs_dropdown.handle_event(event)
        self.wickets_dropdown.handle_event(event)
        for button in self.buttons:
            button.handle_click(event)

    def render(self):
        screen.fill(WHITE)
        text = font.render("Select Match", True, BLACK)
        textpos = text.get_rect(centerx=(width // 2))
        textpos.top = int(height * 0.08)

        text2 = small_font2.render("Select Overs", True, BLACK)
        text2pos = text2.get_rect(centerx=(width * 0.30))
        text2pos.top = int(height * 0.40)
        screen.blit(text2, text2pos)

        text3 = small_font2.render("Select Wickets", True, BLACK)
        text3pos = text3.get_rect(centerx=(width * 0.30))
        text3pos.top = int(height * 0.50)
        screen.blit(text3, text3pos)

        screen.blit(text, textpos)
        for button in self.buttons:
            button.draw_button(screen)

        self.overs_dropdown.draw(screen)
        self.wickets_dropdown.draw(screen)
        

class Dropdown:
    def __init__(self, rect, options, font, selected_index=0):
        self.rect = rect
        self.options = options
        self.font = font
        self.selected_index = selected_index
        self.expanded = False

    def draw(self, screen):
        # Draw main box
        pygame.draw.rect(screen, (200, 200, 200), self.rect)
        text = self.font.render(self.options[self.selected_index], True, (0, 0, 0))
        screen.blit(text, text.get_rect(center=self.rect.center))
        # Draw options if expanded
        if self.expanded:
            for i, option in enumerate(self.options):
                option_rect = pygame.Rect(self.rect.x, self.rect.y + (i+1)*self.rect.height, self.rect.width, self.rect.height)
                pygame.draw.rect(screen, (220, 220, 220), option_rect)
                text = self.font.render(option, True, (0, 0, 0))
                screen.blit(text, text.get_rect(center=option_rect.center))

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                self.expanded = not self.expanded
            elif self.expanded:
                for i, option in enumerate(self.options):
                    option_rect = pygame.Rect(self.rect.x, self.rect.y + (i+1)*self.rect.height, self.rect.width, self.rect.height)
                    if option_rect.collidepoint(event.pos):
                        self.selected_index = i
                        self.expanded = False
                        break
                else:
                    self.expanded = False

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
    def __init__(self, game, mode = None):
        self.game = game
        self.mode = mode
        # Example for a row of 7 buttons centered horizontally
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
                GREEN,
                DARK_GREEN,
                str(i),
                BLACK,
                lambda i=i: self.number_callback(i),
                game=self.game
            )
            for i in range(7)
        ]
        self.result_text = ""
        self.congratulatory_message = ""
        
    def handle_events(self, event):
        if self.game.input_lock:
            print("Input is locked, please wait for the next turn.")
            return
        
        # Handle button clicks
        for button in self.number_buttons:
            if event.type == pygame.MOUSEBUTTONDOWN and button.rect.collidepoint(event.pos):
                button.handle_click(event)
                break  # Prevent multiple button triggers

    def number_callback(self, number):

        if self.game.input_lock:
            print("Input is locked, please wait for the next turn.")
            return  # Prevent further input if input is locked
        
        # Reset the input lock
        self.game.input_lock = True

        self.game.player_number = number
        self.game.player_frequency[number] += 1

        if self.game.difficulty == "Easy":
            self.game.computer_number = random.randint(0, 6)
        elif self.game.difficulty == "Medium":
            if isinstance(self, BattingScreen):
                self.game.computer_number = self.medium_algorithm('bowling')
            elif isinstance(self, BowlingScreen):
                self.game.computer_number = self.medium_algorithm('batting')
            else :
                self.game.computer_number = random.randint(0, 6)
        elif self.game.difficulty == "Hard":
            if isinstance(self, BattingScreen):
                self.game.computer_number = self.hard_algorithm('bowling')
            elif isinstance(self, BowlingScreen):
                self.game.computer_number = self.hard_algorithm('batting')
            else :
                self.game.computer_number = random.randint(0, 6)


        # Ensure the computer_number is valid
        if self.game.computer_number is None:
            print("Error: Computer number is not set correctly!")
            self.game.computer_number = random.randint(0, 6)

        # Debugging: Print the computer's number
        print(f"Computer Number: {self.game.computer_number}")

        # Ensure the computer_number is valid before updating the frequency
        if self.game.computer_number != "":
            self.game.computer_frequency[self.game.computer_number] += 1
        else:
            print("Error: Computer number is not set correctly!")

        #print the frequency of the numbers chosen by player and computer
        print(f"Player Frequency: {self.game.player_frequency}")
        print(f"Computer Frequency: {self.game.computer_frequency}")
        
        # Ensure both numbers are set before calculating the result
        if self.game.player_number != "" and self.game.computer_number != "":
            self.calculate_result()

         # Render the result text and numbers before the delay
        self.render()
        pygame.display.flip()

        # Delay for 1 second before transitioning to the next screen
        pygame.time.wait(1000)

        self.game.input_lock = False  # Unlock input after processing the turn
        pygame.event.clear()  # Clear the event queue to prevent any leftover events from being processed

    def medium_algorithm(self, mode):
        # Implement medium difficulty algorithm here
        # Example: Choose a number based on the player's frequency
        if self.game.player_frequency:
            # Add randomness to the frequency data to break ties
            noisy_frequency = {num: freq + random.uniform(0, 1) for num, freq in self.game.player_frequency.items()}
            most_frequent_number = max(noisy_frequency, key=noisy_frequency.get)

            if mode == "bowling":
                # Strict 50/50 split between most frequent and other numbers
                if random.random() < 0.5:
                    print("Computer(bowling) chose the most frequent number")
                    return most_frequent_number
                else:
                    # Choose a number that is not the most frequent one
                    other_numbers = [num for num in range(7) if num != most_frequent_number]
                    if other_numbers:
                        # Add randomness to make it challenging
                        weights = [self.game.player_frequency.get(num, 1) + 1 for num in other_numbers]
                        print(f"Available numbers: {other_numbers}, Weights: {weights}")
                        return random.choices(other_numbers, weights=weights, k=1)[0]
                    # Fallback to the most frequent number if no other numbers are available
                    print("Fallback: Computer(bowling) chose the most frequent number")
                    return most_frequent_number

            elif mode == "batting":
                # Choose a number based on the player's frequency
                if random.random() < 0.2:
                    print("Computer(batting) chose the most frequent number")
                    return most_frequent_number
                else:
                    # Choose a number that is not the most frequent one
                    other_numbers = [num for num in range(7) if num != most_frequent_number]
                    if other_numbers:
                        # Add randomness to make it challenging
                        weights = [self.game.player_frequency.get(num, 1) + 1 for num in other_numbers]
                        print(f"Available numbers: {other_numbers}, Weights: {weights}")
                        return random.choices(other_numbers, weights=weights, k=1)[0]
                    # Fallback to the most frequent number if no other numbers are available
                    print("Fallback: Computer(batting) chose the most frequent number")
                    return most_frequent_number

        # Fallback to a random number if no frequency data is available
        return random.randint(0, 6)

    def hard_algorithm(self, mode):
        # Implement hard difficulty algorithm here
        # Implement q-learning strategy here as an example of reinforcement learning
        # Update Q-table using the Q-learning formula
        if mode == "batting":
            q_table = batting_q_table
        else:
            q_table = bowling_q_table

        # Ensure the game.player_number is a valid state
        try:
            state = int(self.game.player_number)  # Ensure state is an integer
        except (ValueError, TypeError):
            print("Error: Invalid state for Q-table lookup")
            return random.randint(0, 6)

        if state < 0 or state >= len(states):
            print("Error: Invalid state for Q-table lookup")
            return random.randint(0, 6)
        # Choose action based on epsilon-greedy strategy
        if random.random() < epsilon:
            action = random.choice(actions)
        else:
            max_q = np.max(q_table[state])
            best_actions = [a for a, q in enumerate(q_table[state]) if q == max_q]
            action = random.choice(best_actions)

        next_state = action
        if not isinstance(next_state, int) or next_state < 0 or next_state >= len(states):
            print("Error: Invalid next state for Q-table lookup")
            return random.randint(0, 6)
        
        # --- Reward logic ---
        reward = 0
        if mode == "batting":
            if self.game.player_number == action:
                reward = -10  # Out!
            else:
                reward = action  # Double the rewards for runs scored
        elif mode == "bowling":
            if self.game.player_number == action:
                reward = 10  # Got player out!
            else:
                reward = -self.game.player_number  # Penalize for runs conceded

        

        q_table[state, action] += alpha * (reward + gamma * np.max(q_table[next_state]) - q_table[state, action])

        # Track last state and action for debugging
        self.game.last_q_state = state
        self.game.last_q_action = action
        self.game.last_q_mode = mode

        # Debugging: Print the Q-table update
        if mode == "batting":
            print(f"Batting Q-table updated: {batting_q_table}")
        else:
            print(f"Bowling Q-table updated: {bowling_q_table}")
        # Return the action chosen by the computer
        return action


    def render(self):
        self.render_player_computer_choices()

        for button in self.number_buttons:
            button.draw_button(screen)

    def render_player_computer_choices(self):
        player_choice_text = small_font.render("Player", True, BLACK)
        computer_choice_text = small_font.render("Computer", True, BLACK)

        player_number_text = small_font.render(f"{self.game.player_number}", True, BLACK)
        computer_number_text = small_font.render(f"{self.game.computer_number}", True, BLACK)

        player_textpos = player_choice_text.get_rect(centerx=(width // 4 - 10))
        player_textpos.top = int(height * 0.25)  # 20% from the top
        computer_textpos = computer_choice_text.get_rect(centerx=(3 * (width // 4)))
        computer_textpos.top = int(height * 0.25)  # 20% from the top

        player_number_textpos = player_number_text.get_rect(centerx=(width // 4 - 10))
        player_number_textpos.top = player_textpos.bottom + int (height * 0.02)
        computer_number_textpos = computer_number_text.get_rect(centerx=(3 * (width // 4)))
        computer_number_textpos.top = computer_textpos.bottom + int (height * 0.02)

        screen.blit(player_choice_text, player_textpos)
        screen.blit(computer_choice_text, computer_textpos)
        screen.blit(player_number_text, player_number_textpos)
        screen.blit(computer_number_text, computer_number_textpos)

        result_text_rendered = small_font.render(self.result_text, True, BLACK)
        result_text_rect = result_text_rendered.get_rect(centerx=(width // 2))
        result_text_rect.top = player_number_textpos.bottom + 50
        screen.blit(result_text_rendered, result_text_rect)

class TossDecisionScreen(BaseScreen):
    def __init__(self, game):
        super().__init__(game, mode = "toss")

    def calculate_result(self):
        total = self.game.player_number + self.game.computer_number
        if (total % 2 == 0 and self.game.user_choice == "Even") or (total % 2 != 0 and self.game.user_choice == "Odd"):
            self.result_text = "Player wins the toss."
            self.game.current_screen = self.game.bat_bowl_choice_screen  # Transition to Bat/Bowl choice screen
        else:
            self.result_text = "Computer wins the toss."
            self.computer_choose_bat_bowl()
    
    def computer_choose_bat_bowl(self):
        # Simple logic for computer's choice, can be more complex
        if random.choice(["Bat", "Bowl"]) == "Bat":
            self.game.user_choice = "Bowl"  # Player will bowl if computer bats
            self.game.current_screen = self.game.bowling_screen  # Transition to Batting screen
            self.result_text = "Computer chose to bat first"
            self.game.bowling_completed = True
            print("Computer chose to bat")
        else:
            self.game.user_choice = "Bat"  # Player will bat if computer bowls
            self.game.current_screen = self.game.batting_screen  # Transition to Bowling screen
            self.result_text = "Computer chose to bowl first"
            self.game.batting_completed = True
            print("Computer chose to bowl")

    def render(self):
        screen.fill(WHITE)
        text = font.render("Choose a number", True, BLACK)
        textpos = text.get_rect(centerx=(width // 2))
        textpos.top = int(height * 0.08)  # 8% from the top
        screen.blit(text, textpos)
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
        self.game.user_choice = "Bat"
        # Transition to the next screen or start the game
        self.game.current_screen = self.game.batting_screen  # Transition to Batting screen
        self.game.batting_completed = True
        print("User chose to bat")

    def choose_bowl(self):
        self.game.user_choice = "Bowl"
        # Transition to the next screen or start the game
        self.game.current_screen = self.game.bowling_screen  # Transition to Bowling screen
        self.game.bowling_completed = True
        print("User chose to bowl")

    def handle_events(self, event):
        for button in self.buttons:
            button.handle_click(event)

    def render(self):
        screen.fill(WHITE)
        text = font.render("Choose to Bat or Bowl", True, BLACK)
        textpos = text.get_rect(centerx=(width // 2))
        textpos.top = int(height * 0.08)  # 8% from the top
        screen.blit(text, textpos)
        for button in self.buttons:
            button.draw_button(screen)

class BattingScreen(BaseScreen):
    def __init__(self, game):
        super().__init__(game, mode = "batting")
        self.total_score = 0
        self.congratulatory_message = ""  # Initialize congratulatory message
        self.message_displayed = False # Flag to check if the congratulatory message is displayed

    def calculate_result(self):
        if self.game.player_number == self.game.computer_number:
            self.result_text = "Player is out!"
            self.game.player_score = self.total_score
            self.game.computer_target_score = self.total_score + 1
            if not self.game.bowling_completed:
                self.game.current_screen = self.game.bowling_screen
                self.game.bowling_completed = True
                self.game.current_screen.mode = "bowling"
            else:
                self.game.player_score = self.total_score
                print(f"user target score: {self.game.user_target_score}")
                self.game.set_end_screen()
        else:
            if self.game.player_number == 0:
                self.total_score += self.game.computer_number
            else:
                self.total_score += self.game.player_number

            # Check if the game is over and transition to the end screen
            if self.game.bowling_completed and self.total_score >= self.game.user_target_score:
                self.game.player_score = self.total_score
                print(f"Player wins! Player Score: {self.total_score}")
                self.game.set_end_screen()
                return  # Exit the method to prevent further execution
            
            # Check for multiples of 50 and set congratulatory 
            if self.total_score >= 50:
                nearest_multiple= (self.total_score // 50) * 50
                if nearest_multiple <= self.total_score <= nearest_multiple + 5:
                    self.congratulatory_message = f"Congratulations! Player reached {self.total_score} runs!"
                    self.message_displayed = True
                    print(f"Congratulations! Player reached {self.total_score} runs!")
                else :
                    self.congratulatory_message = ""
            else :
                self.congratulatory_message = ""

        print(f"Player Number: {self.game.player_number}, Computer Number: {self.game.computer_number}")
        print(f"user Total Score: {self.total_score}")

        # Calculate remaining runs and print the message once
        if self.game.bowling_completed:
            remaining_runs = self.game.user_target_score - self.total_score
            if remaining_runs < 0:
                remaining_runs = 0
            if remaining_runs > 0:
                print(f"User needs {remaining_runs} runs to win")



    def render(self):
        screen.fill(WHITE)
        text = font.render("Batting", True, BLACK)
        textpos = text.get_rect(centerx=(width // 2))
        textpos.top = int(height * 0.08)  # 8% from the top
        screen.blit(text, textpos)

        # Display the total score
        score_text = small_font.render(f"Score: {self.total_score}", True, BLACK)
        score_textpos = score_text.get_rect(centerx=(width // 2))
        score_textpos.top = int(height * 0.55)  # 55% from the top
        screen.blit(score_text, score_textpos)

        # Display the congratulatory message
        if self.congratulatory_message and self.message_displayed:
            congrats_text = small_font2.render(self.congratulatory_message, True, RED)
            congrats_textpos = congrats_text.get_rect(centerx=(width // 2))
            congrats_textpos.top = int(height * 0.38)  # 65% from the top
            screen.blit(congrats_text, congrats_textpos)
            self.message_displayed = False

        #Render the target score for second batter and dynamically updates with remainng runs
        if self.game.bowling_completed:
            remaining_runs = self.game.user_target_score - self.total_score
            if remaining_runs < 0:
                remaining_runs = 0
            if remaining_runs > 0:
                target_score_text = small_font2.render(f"User needs {remaining_runs} runs to win", True, BLACK)
                target_score_textpos = target_score_text.get_rect(centerx=(width // 2))
                target_score_textpos.top = int(height * 0.65)  # 65% from the top
                screen.blit(target_score_text, target_score_textpos)


        # Render other elements for batting screen
        super().render()

class BowlingScreen(BaseScreen):
    def __init__(self, game):
        super().__init__(game, mode = "bowling")
        self.total_score = 0

    def calculate_result(self):
        if self.game.player_number == self.game.computer_number:
            self.result_text = "Computer is out!"
            self.game.computer_score = self.total_score
            self.game.user_target_score = self.total_score + 1
            if not self.game.batting_completed:
                self.game.current_screen = self.game.batting_screen
                self.game.batting_completed = True
                self.game.current_screen.mode = "batting"
            else:
                self.game.computer_score = self.total_score
                self.game.set_end_screen()
        else:
            if self.game.computer_number == 0:
                self.total_score += self.game.player_number
            else:
                self.total_score += self.game.computer_number
        
            # Check if the game is over and transition to the end screen
            if self.game.batting_completed and self.total_score >= self.game.computer_target_score:
                self.game.computer_score = self.total_score
                print(f"Computer wins! Computer Score: {self.total_score}")
                self.game.set_end_screen()
                return  # Exit the method to prevent further execution
        
        print(f"Player Number: {self.game.player_number}, Computer Number: {self.game.computer_number}")
        print(f"Computer Total Score: {self.total_score}")

        # Calculate remaining runs and print the message once
        if self.game.batting_completed:
            remaining_runs = self.game.computer_target_score - self.total_score
            if remaining_runs < 0:
                remaining_runs = 0
            if remaining_runs > 0:
                print(f"Computer needs {remaining_runs} runs to win")

    def render(self):
        screen.fill(WHITE)
        text = font.render("Bowling", True, BLACK)
        textpos = text.get_rect(centerx=(width // 2))
        textpos.top = int(height * 0.08)  # 8% from the top
        screen.blit(text, textpos)

        # Display the total score
        score_text = small_font.render(f"Score: {self.total_score}", True, BLACK)
        score_textpos = score_text.get_rect(centerx=(width // 2))
        score_textpos.top = int(height * 0.55)  # 55% from the top
        screen.blit(score_text, score_textpos)

        #Render the target score for second batter
        if  self.game.batting_completed:
            remaining_runs = self.game.computer_target_score - self.total_score
            if remaining_runs < 0:
                remaining_runs = 0
            if remaining_runs > 0:
                target_score_text = small_font2.render(f"Computer needs {remaining_runs} runs to win", True, BLACK)
                target_score_textpos = target_score_text.get_rect(centerx=(width // 2))
                target_score_textpos.top = int(height * 0.65)  # 60% from the top
                screen.blit(target_score_text, target_score_textpos)

        # Render other elements for bowling screen
        super().render()

class Game:
    def __init__(self):
        self.running = True
        self.input_lock = False # Lock to prevent input during transitions
        self.attributes()
        self.screens()
        self.difficulty = None
        self.menu_screen = MenuScreen(self)
        self.game_screen = GameScreen(self)
        self.exit_confirmation_screen = ExitConfirmationScreen(self)
        self.current_screen = self.menu_screen

    def attributes(self):
        self.player_number = ""
        self.computer_number = ""
        self.player_score = 0
        self.computer_score = 0
        self.user_target_score = 0
        self.computer_target_score = 0
        self.user_choice = None
        self.batting_completed = False
        self.bowling_completed = False
        self.previous_screen = None

        # Initialize frequency dictionary
        self.player_frequency = defaultdict(int)
        self.computer_frequency = defaultdict(int)

    def screens(self):
        self.toss_screen = TossScreen(self)
        self.settings_screen = SettingsScreen(self)
        self.toss_decision_screen = TossDecisionScreen(self)
        self.bat_bowl_choice_screen = BatBowlChoiceScreen(self)
        self.batting_screen = BattingScreen(self)
        self.bowling_screen = BowlingScreen(self)
        self.end_screen = None

    def reset(self): #Reset the game attributes and screens
        self.attributes()
        self.screens()
        self.current_screen = self.toss_screen
        self.congratulatory_message = ""  # Reset congratulatory message

    def difficulty_reset(self):
        self.attributes()
        self.screens()
        self.difficulty = None
        self.current_screen = self.game_screen

    def set_end_screen(self):
        # Give final reward for Hard mode
        if self.difficulty == "Hard":
            if hasattr(self, 'last_q_state') and hasattr(self, 'last_q_action') and hasattr(self, 'last_q_mode'):
                if self.player_score > self.computer_score:
                    final_reward = -10
                elif self.player_score < self.computer_score:
                    final_reward = 10
                else:
                    final_reward = 0
                if self.last_q_mode == "batting":
                    q_table = batting_q_table
                else:
                    q_table = bowling_q_table
                q_table[self.last_q_state, self.last_q_action] += alpha * (final_reward - q_table[self.last_q_state, self.last_q_action])

        # Update win counters
        if not hasattr(self, 'player_wins'):
            self.player_wins = 0
        if not hasattr(self, 'computer_wins'):
            self.computer_wins = 0
        if not hasattr(self, 'draws'):
            self.draws = 0

        if self.player_score > self.computer_score:
            self.player_wins += 1
        elif self.player_score < self.computer_score:
            self.computer_wins += 1
        else:
            self.draws += 1

        total_games = self.player_wins + self.computer_wins + self.draws
        if total_games > 0:
            print(f"Games played: {total_games}")
            print(f"Player win %: {self.player_wins / total_games * 100:.2f}%")
            print(f"Computer win %: {self.computer_wins / total_games * 100:.2f}%")
            print(f"Draw %: {self.draws / total_games * 100:.2f}%")

        # Set the end screen
        self.end_screen = EndScreen(self)
        self.current_screen = self.end_screen

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            self.current_screen.handle_events(event)

    def render_screen(self):
        self.current_screen.render()
        pygame.display.flip()

    def run(self):
        while self.running:
            self.handle_events()
            self.render_screen()

# Create and run the game
game = Game()
game.run()

# Quit Pygame
pygame.quit()