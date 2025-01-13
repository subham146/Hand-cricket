import pygame
import random

# Initialize Pygame
pygame.init()

# Set the screen size
width, height = 800, 600

# Create the screen
screen = pygame.display.set_mode((width, height))

# Set the screen title
pygame.display.set_caption("Hand Cricket")

# Load the desired font from the system
# Replace 'path/to/your/font.ttf' with the actual path to your font file
try:
    custom_font_path = 'Handcricket/resources/caramel.ot'
    font = pygame.font.Font(custom_font_path, 72)
    small_font = pygame.font.Font(custom_font_path, 58)
    button_font = pygame.font.Font(custom_font_path, 48)
    exit_font = pygame.font.Font(custom_font_path, 68)
    print("Custom font loaded successfully")
except FileNotFoundError:
    print("Font file not found. Using default font.")
    font = pygame.font.SysFont(None, 72)
    small_font = pygame.font.SysFont(None, 58)
    button_font = pygame.font.SysFont(None, 48)
    exit_font = pygame.font.SysFont(None, 68)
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
except pygame.error as e:
    print(f"Unable to load background image: {e}")
    background_image = None





class Button:
    def __init__(self, rect, color, hover_color, text, text_color, callback, border_radius=20):
        self.rect = rect
        self.color = color
        self.hover_color = hover_color
        self.text = text
        self.text_color = text_color
        self.callback = callback
        self.border_radius = border_radius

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
            if self.is_hovered():
                self.callback()

class MenuScreen:
    def __init__(self, game):
        self.game = game
        self.buttons = [
            Button(pygame.Rect((width // 2 - 200), (height // 2 + 50), 400, 75), GREEN, DARK_GREEN, "Play", BLACK, self.start_game),
            Button(pygame.Rect((width // 2 - 200), (height // 2 + 150), 400, 75), RED, DARK_RED, "Exit", WHITE, self.exit_game)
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
        screen.blit(background_image, (0, 0))  # Draw the background image
        text = font.render("Let's play Hand Cricket!", True, WHITE)
        textpos = text.get_rect(centerx=(width // 2))
        textpos.top = 50
        screen.blit(text, textpos)
        for button in self.buttons:
            button.draw_button(screen)

class EndScreen:
    def __init__(self, game):
        self.game = game
        self.result_text = self.determine_winner()
        self.play_again_button = pygame.Rect((width // 2 - 100, height // 2, 200, 50))
        self.exit_button = pygame.Rect((width // 2 - 100, height // 2 + 70, 200, 50))

    
    def determine_winner(self):
        if self.game.player_score > self.game.computer_score:
            print(f"player score: {self.game.player_score}")
            print(f"computer score: {self.game.computer_score}")
            return f"Player Wins! Player Score: {self.game.player_score}"
        elif self.game.player_score < self.game.computer_score:
            print(f"player score: {self.game.player_score}")
            print(f"computer score: {self.game.computer_score}")
            return f"Computer Wins! Computer Score: {self.game.computer_score}"
        else:
            print(f"player score: {self.game.player_score}")
            print(f"computer score: {self.game.computer_score}")
            return f"It's a Draw! Player Score: {self.game.player_score}"

    def render(self):
        screen.fill(WHITE)
        result_surface = font.render(self.result_text, True, BLACK)
        result_rect = result_surface.get_rect(center=(width // 2, height // 2 - 100))
        screen.blit(result_surface, result_rect)

        pygame.draw.rect(screen, GRAY, self.play_again_button)
        play_again_text = button_font.render("Play Again", True, BLACK)
        play_again_rect = play_again_text.get_rect(center=self.play_again_button.center)
        screen.blit(play_again_text, play_again_rect)

        pygame.draw.rect(screen, GRAY, self.exit_button)
        exit_text = button_font.render("Exit", True, BLACK)
        exit_rect = exit_text.get_rect(center=self.exit_button.center)
        screen.blit(exit_text, exit_rect)

        pygame.display.flip()

    def handle_events(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.play_again_button.collidepoint(event.pos):
                self.game.reset()
                self.game.current_screen = self.game.batting_screen
            elif self.exit_button.collidepoint(event.pos):
                pygame.quit()

class ExitConfirmationScreen:
    def __init__(self, game):
        self.game = game
        self.buttons = [
            Button(pygame.Rect((width // 2 - 250), (height // 2 - 50), 150, 75), RED, DARK_RED, "Yes", WHITE, self.confirm_exit),
            Button(pygame.Rect((width // 2 + 120), (height // 2 - 50), 150, 75), GREEN, DARK_GREEN, "No", BLACK, self.cancel_exit)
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
        textpos.top = 150
        screen.blit(text, textpos)
        for button in self.buttons:
            button.draw_button(screen)

class GameScreen:
    def __init__(self, game):
        self.game = game
        self.buttons = [
            Button(pygame.Rect((width // 2 - 200), (height // 2 - 150), 400, 75), PURPLE, DARK_PURPLE, "Easy", BLACK, self.easy_callback),
            Button(pygame.Rect((width // 2 - 200), (height // 2 - 50), 400, 75), BLUE, DARK_BLUE, "Medium", WHITE, self.medium_callback),
            Button(pygame.Rect((width // 2 - 200), (height // 2 + 50), 400, 75), YELLOW, DARK_YELLOW, "Hard", BLACK, self.hard_callback)
        ]

    def easy_callback(self):
        self.game.difficulty = "Easy"
        self.game.current_screen = self.game.toss_screen

    def medium_callback(self):
        self.game.difficulty = "Medium"
        self.game.current_screen = self.game.toss_screen

    def hard_callback(self):
        self.game.difficulty = "Hard"
        self.game.current_screen = self.game.toss_screen

    def handle_events(self, event):
        for button in self.buttons:
            button.handle_click(event)

    def render(self):
        screen.fill(WHITE)
        text = font.render("Choose Difficulty", True, BLACK)
        textpos = text.get_rect(centerx=(width // 2))
        textpos.top = 50
        screen.blit(text, textpos)

        for button in self.buttons:
            button.draw_button(screen)

class TossScreen:
    def __init__(self, game):
        self.game = game
        self.buttons = [
            Button(pygame.Rect((width // 2 - 200), (height // 2 + 50), 400, 75), GREEN, DARK_GREEN, "Even", BLACK, self.even_toss),
            Button(pygame.Rect((width // 2 - 200), (height // 2 + 150), 400, 75), GREEN, DARK_GREEN, "Odd", BLACK, self.odd_toss)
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
        textpos.top = 50
        screen.blit(text, textpos)
        for button in self.buttons:
            button.draw_button(screen)

class BaseScreen:
    def __init__(self, game):
        self.game = game
        self.number_buttons = [
            Button(
                pygame.Rect(
                    (width // 2 - 335 + i * 100, height // 2 + 50, 70, 70)
                ),
                GREEN,
                DARK_GREEN,
                str(i),
                BLACK,
                lambda i=i: self.number_callback(i)
            )
            for i in range(7)
        ]
        self.result_text = ""
        

    def handle_events(self, event):
        for button in self.number_buttons:
            button.handle_click(event)

    def number_callback(self, number):
        self.game.player_number = number
        if self.game.difficulty == "Easy":
            self.game.computer_number = random.randint(0, 6)
        elif self.game.difficulty == "Medium":
            self.game.computer_number = self.medium_algorithm()
        elif self.game.difficulty == "Hard":
            self.game.computer_number = self.hard_algorithm()
        
        # Ensure both numbers are set before calculating the result
        if self.game.player_number != "" and self.game.computer_number != "":
            self.calculate_result()

         # Render the result text and numbers before the delay
        self.render()
        pygame.display.flip()

        # Delay for 1 second before transitioning to the next screen
        pygame.time.wait(1000)

    def medium_algorithm(self):
        # Implement medium difficulty algorithm here
        return random.randint(0, 6)  # Placeholder

    def hard_algorithm(self):
        # Implement hard difficulty algorithm here
        return random.randint(0, 6)  # Placeholder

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
        player_textpos.top = 150
        computer_textpos = computer_choice_text.get_rect(centerx=(3 * (width // 4)))
        computer_textpos.top = 150

        player_number_textpos = player_number_text.get_rect(centerx=(width // 4 - 10))
        player_number_textpos.top = player_textpos.bottom + 10
        computer_number_textpos = computer_number_text.get_rect(centerx=(3 * (width // 4)))
        computer_number_textpos.top = computer_textpos.bottom + 10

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
        super().__init__(game)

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
        textpos.top = 50
        screen.blit(text, textpos)
        super().render()

class BatBowlChoiceScreen:
    def __init__(self, game):
        self.game = game
        self.buttons = [
            Button(pygame.Rect((width // 2 - 200), (height // 2 - 150), 400, 75), GREEN, DARK_GREEN, "Bat", BLACK, self.choose_bat),
            Button(pygame.Rect((width // 2 - 200), (height // 2 - 50), 400, 75), BLUE, DARK_BLUE, "Bowl", WHITE, self.choose_bowl)
        ]

    def choose_bat(self):
        self.game.user_choice = "Bat"
        # Transition to the next screen or start the game
        self.game.current_screen = self.game.batting_screen  # Transition to Batting screen
        self.game.batting_completed = True
        self.game.bowling_completed = False
        print("User chose to bat")

    def choose_bowl(self):
        self.game.user_choice = "Bowl"
        # Transition to the next screen or start the game
        self.game.current_screen = self.game.bowling_screen  # Transition to Bowling screen
        self.game.batting_completed = False
        self.game.bowling_completed = True
        print("User chose to bowl")

    def handle_events(self, event):
        for button in self.buttons:
            button.handle_click(event)

    def render(self):
        screen.fill(WHITE)
        text = font.render("Choose to Bat or Bowl", True, BLACK)
        textpos = text.get_rect(centerx=(width // 2))
        textpos.top = 50
        screen.blit(text, textpos)
        for button in self.buttons:
            button.draw_button(screen)

class BattingScreen(BaseScreen):
    def __init__(self, game):
        super().__init__(game)
        self.total_score = 0

    def calculate_result(self):
        if self.game.player_number == self.game.computer_number:
            self.result_text = "Player is out!"
            self.game.computer_target_score = self.total_score + 1
            if not self.game.bowling_completed:
                self.game.current_screen = self.game.bowling_screen
                self.game.bowling_completed = True
            else:
                self.game.player_score = self.total_score
                print(f"user target score: {self.game.user_target_score}")
                self.game.set_end_screen()
        elif self.game.bowling_completed and self.total_score >= self.game.user_target_score:
            self.game.player_score = self.total_score
            print(f"computer target score: {self.game.user_target_score}")
            self.game.set_end_screen()
        else:
            if self.game.player_number == 0:
                self.total_score += self.game.computer_number
            else:
                self.total_score += self.game.player_number

        # Update the scores
        if self.game.bowling_completed:
            self.game.computer_score = self.total_score
        else:
            self.game.player_score = self.total_score
                

        


    def render(self):
        screen.fill(WHITE)
        text = font.render("Batting Screen", True, BLACK)
        textpos = text.get_rect(centerx=(width // 2))
        textpos.top = 50
        screen.blit(text, textpos)

        # Display the total score
        score_text = font.render(f"Total Score: {self.total_score}", True, BLACK)
        score_textpos = score_text.get_rect(centerx=(width // 2))
        score_textpos.top = 500
        screen.blit(score_text, score_textpos)

        # Render other elements for batting screen
        super().render()

class BowlingScreen(BaseScreen):
    def __init__(self, game):
        super().__init__(game)
        self.total_score = 0

    def calculate_result(self):
        if self.game.player_number == self.game.computer_number:
            self.result_text = "Computer is out!"
            self.game.user_target_score = self.total_score + 1
            if not self.game.batting_completed:
                self.game.current_screen = self.game.batting_screen
                self.game.batting_completed = True
            else:
                self.game.computer_score = self.total_score
                self.game.set_end_screen()
        elif self.game.batting_completed and self.total_score >= self.game.computer_target_score:
            self.game.computer_score = self.total_score
            print(f"user target score: {self.game.computer_target_score}")
            self.game.set_end_screen()
        else:
            if self.game.computer_number == 0:
                self.total_score += self.game.player_number
            else:
                self.total_score += self.game.computer_number

        if self.game.batting_completed:
            self.game.player_score = self.total_score
        else:
            self.game.computer_score = self.total_score


    def render(self):
        screen.fill(WHITE)
        text = font.render("Bowling Screen", True, BLACK)
        textpos = text.get_rect(centerx=(width // 2))
        textpos.top = 50
        screen.blit(text, textpos)

        # Display the total score
        score_text = font.render(f"Total Score: {self.total_score}", True, BLACK)
        score_textpos = score_text.get_rect(centerx=(width // 2))
        score_textpos.top = 500
        screen.blit(score_text, score_textpos)

        # Render other elements for bowling screen
        super().render()

class Game:
    def __init__(self):
        self.running = True
        self.player_number = ""
        self.computer_number = ""
        self.player_score = 0
        self.computer_score = 0
        self.user_target_score = 0
        self.computer_target_score = 0
        self.user_choice = None
        self.difficulty = None  # Initialize difficulty attribute
        self.menu_screen = MenuScreen(self)
        self.game_screen = GameScreen(self)
        self.toss_screen = TossScreen(self)
        self.toss_decision_screen = TossDecisionScreen(self)
        self.bat_bowl_choice_screen = BatBowlChoiceScreen(self)
        self.batting_screen = BattingScreen(self)  # Add Batting screen
        self.bowling_screen = BowlingScreen(self)  # Add Bowling screen
        self.batting_completed = False
        self.bowling_completed = False
        self.exit_confirmation_screen = ExitConfirmationScreen(self)
        self.end_screen = None  # Add End screen
        self.current_screen = self.menu_screen
        self.previous_screen = None


    def set_end_screen(self):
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