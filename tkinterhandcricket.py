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

# Set the font
font = pygame.font.SysFont(None, 72)
button_font = pygame.font.SysFont(None, 48)
exit_font = pygame.font.SysFont(None, 68)


class Button:
    def __init__(self, rect, color, hover_color, text, text_color, callback, border_radius=20):
        self.rect = rect
        self.color = color
        self.hover_color = hover_color
        self.text = text
        self.text_color = text_color
        self.callback = callback
        self.border_radius = border_radius

    def draw_button(self, screen):
        mouse_pos = pygame.mouse.get_pos()
        if self.rect.collidepoint(mouse_pos):
            pygame.draw.rect(screen, self.hover_color, self.rect, border_radius=self.border_radius)
        else:
            pygame.draw.rect(screen, self.color, self.rect, border_radius=self.border_radius)
        button_text = button_font.render(self.text, True, self.text_color)
        button_text_rect = button_text.get_rect(center=self.rect.center)
        screen.blit(button_text, button_text_rect)

    def draw_cbutton(self, screen):
        mouse_pos = pygame.mouse.get_pos()
        # Calculate the center and radius of the circle
        center = (self.rect.centerx, self.rect.centery)
        radius = self.rect.width // 2  # Assuming the button is a square

        # Draw the circle with hover effect
        if self.rect.collidepoint(mouse_pos):
            pygame.draw.circle(screen, self.hover_color, center, radius)
        else:
            pygame.draw.circle(screen, self.color, center, radius)

        # Render the text and center it within the circle
        button_text = button_font.render(self.text, True, self.text_color)
        button_text_rect = button_text.get_rect(center=center)
        screen.blit(button_text, button_text_rect)
        
    def handle_click(self, event):
        """Handles mouse click events for the button."""
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                # Check if the callback expects a 'screen' parameter
                callback_params = self.callback.__code__.co_varnames
                if 'screen' in callback_params:
                    self.callback(screen)
                else:
                    self.callback()


def start_button_callback():
    global current_screen
    print("Start Button Clicked!")
    current_screen = "game"

def easy_callback():
    global current_screen
    current_screen = "toss"
    print("Button 1 Clicked!")

def medium_callback():
    global current_screen
    current_screen = "toss"
    print("Button 2 Clicked!")

def hard_callback():
    global current_screen
    current_screen = "toss"
    print("Button 3 Clicked!")

def exit_button_callback():
    print("Exit Button Clicked!")
    global running, current_screen
    current_screen = "exit_confirmation"

def exit_yes_callback():
    print("Yes Exit Button Clicked!")
    global running
    running = False

def exit_no_callback():
    print("No Exit Button Clicked!")
    global current_screen
    current_screen = "menu"

def even_toss(screen):
    print("Even Toss")
    global current_screen
    current_screen = "toss-desicion"

def odd_toss(screen):
    global current_screen
    current_screen = "toss-desicion"
    print("Odd Toss")

def number_callback_0():
    print("Number 0")

def number_callback_1():
    print("Number 1")

def number_callback_2():
    print("Number 2")

def number_callback_3():
    print("Number 3")

def number_callback_4():
    print("Number 4")

def number_callback_5():
    print("Number 5")

def number_callback_6():
    print("Number 6")


# Create buttons for the menu screen
#position, size, colors(color, hover_color), text(text, text_color), callback function
menu_buttons = [
    Button(pygame.Rect((width // 2 - 200), (height // 2 + 50), 400, 75), (0, 255, 0), (0, 200, 0), "Play", (0, 0, 0), start_button_callback),
    Button(pygame.Rect((width // 2 - 200), (height // 2 + 150), 400, 75), (255, 0, 0), (200, 0, 0), "Exit", (255, 255, 255), exit_button_callback)
]

# Create buttons for the game screen
game_buttons = [
    Button(pygame.Rect((width // 2 - 200), (height // 2 - 150), 400, 75), (255, 0, 255), (200, 0, 200), "Easy", (0, 0, 0), easy_callback),
    Button(pygame.Rect((width // 2 - 200), (height // 2 - 50), 400, 75), (0, 0, 255), (0, 0, 200), "Medium", (255, 255, 255), medium_callback),
    Button(pygame.Rect((width // 2 - 200), (height // 2 + 50), 400, 75), (255, 255, 0), (200, 200, 0), "Hard", (0, 0, 0), hard_callback)
]

exit_buttons = [
    Button(pygame.Rect((width // 2 - 250), (height // 2), 200, 50), (0, 255, 0), (0, 200, 0), "Yes", (0, 0, 0), exit_yes_callback),
    Button(pygame.Rect((width // 2 + 50), (height // 2), 200, 50), (255, 0, 0), (200, 0, 0), "No", (255, 255, 255), exit_no_callback)
]

toss_buttons = [
    Button(pygame.Rect((width // 2 - 200), (height // 2 + 50), 400, 75), (0, 255, 0), (0, 200, 0), "EVEN", (0, 0, 0), even_toss),
    Button(pygame.Rect((width // 2 - 200), (height // 2 + 150), 400, 75), (0, 255, 0), (0, 200, 0), "ODD", (0, 0, 0), odd_toss )
]

# Define number buttons
number_buttons = [
    Button((width // 2, height // 2 - 250), 30, (0, 255, 0), (0, 200, 0), "0", (0, 0, 0), number_callback_0),
    Button((width // 2, height // 2 - 150), 30, (0, 255, 0), (0, 200, 0), "1", (0, 0, 0), number_callback_1),
    Button((width // 2, height // 2 - 50), 30, (0, 255, 0), (0, 200, 0), "2", (0, 0, 0), number_callback_2),
    Button((width // 2, height // 2 + 50), 30, (0, 255, 0), (0, 200, 0), "3", (0, 0, 0), number_callback_3),
    Button((width // 2, height // 2 + 150), 30, (0, 255, 0), (0, 200, 0), "4", (0, 0, 0), number_callback_4),
    Button((width // 2, height // 2 + 250), 30, (0, 255, 0), (0, 200, 0), "5", (0, 0, 0), number_callback_5),
    Button((width // 2, height // 2 + 350), 30, (0, 255, 0), (0, 200, 0), "6", (0, 0, 0), number_callback_6)
]



# Set the running variable to True
running = True
current_screen = "menu"

while running :
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if current_screen == "menu":
            for button in menu_buttons:
                button.handle_click(event)
        elif current_screen == "game":
            for button in game_buttons:
                button.handle_click(event)
        elif current_screen == "exit_confirmation":
            for button in exit_buttons:
                button.handle_click(event)
        elif current_screen == "toss":
            for button in toss_buttons:
                button.handle_click(event)
        elif current_screen == "toss-desicion":
            for button in number_buttons:
                button.handle_click(event)
    #fill the screen with white color
    screen.fill((255,255,255))


    if current_screen == "exit_confirmation":
        text = exit_font.render("Are you sure you want to exit?", True, (0, 0, 0))
        textpos = text.get_rect(centerx=(width // 2))
        textpos.top = height // 3
        screen.blit(text, textpos)
    
        for button in exit_buttons:
            button.draw_button(screen)

    if current_screen == "menu":
        text = font.render("Let's play Hand Cricket!", True, (0,0,0))
        textpos = text.get_rect(centerx = (width//2))
        textpos.top = 50
        screen.blit(text, textpos)

        for button in menu_buttons:
            button.draw_button(screen)

    if current_screen == "game":
        # Render the game screen
        text = font.render("Choose Difficulty", True, (0, 0, 0))
        textpos = text.get_rect(centerx=(width // 2))
        textpos.top = 50
        screen.blit(text, textpos)

        for button in game_buttons:
            button.draw_button(screen)

    if current_screen == "toss":
        text= font.render("Toss", True, (0,0,0))
        textpos = text.get_rect(centerx = (width//2))
        textpos.top = 50
        screen.blit(text, textpos)

        for button in toss_buttons:
            button.draw_button(screen)


    if current_screen == "toss-desicion":
        text = font.render("Choose a number", True, (0, 0, 0))
        textpos = text.get_rect(centerx=(width // 2))
        textpos.top = 50
        screen.blit(text, textpos)

        for button in number_buttons:
            button.draw_cbutton(screen)


    #change the whole screen to white color
    pygame.display.flip()





# Quit Pygame
pygame.quit()
