import random
from collections import defaultdict
import numpy as np
import matplotlib.pyplot as plt

states = list(range(7))
actions = list(range(7))
q_table = np.zeros((7, 7))
alpha = 0.1
gamma = 0.9
epsilon = 0.1

def simulate_game(difficulty, num_games=100000):
    global q_table
    user_wins = 0
    computer_wins = 0
    draws = 0

    for _ in range(num_games):
        player_freq = defaultdict(int)
        player_score = 0
        computer_score = 0

        def get_comp_number(player_freq, mode):
            global q_table
            if difficulty == "Easy":
                return random.randint(0, 6)
            elif difficulty == "Medium":
                if player_freq:
                    noisy_freq = {num: freq + random.uniform(0, 1) for num, freq in player_freq.items()}
                    most_freq = max(noisy_freq, key=noisy_freq.get)
                    other_nums = [n for n in range(7) if n != most_freq]
                    if mode == "batting":
                        if random.random() < 0.9:  # 70% avoid frequent
                            weights = [player_freq.get(n, 1) + 1 for n in other_nums]
                            return random.choices(other_nums, weights=weights, k=1)[0]
                        else:
                            return most_freq
                    else:  # bowling
                        if random.random() < 0.5:
                            return most_freq
                        else:
                            if other_nums:
                                weights = [player_freq.get(n, 1) + 1 for n in other_nums]
                                return random.choices(other_nums, weights=weights, k=1)[0]
                            else:
                                return most_freq
                else:
                    return random.randint(0, 6)
            elif difficulty == "Hard":
                # Use last user number as state
                if player_freq:
                    state = list(player_freq.keys())[-1]
                else:
                    state = random.randint(0, 6)

                if state < 0 or state >= len(states):
                    return random.randint(0, 6)

                # Epsilon-greedy action selection
                if random.random() < epsilon:
                    action = random.choice(actions)
                else:
                    max_q = np.max(q_table[state])
                    best_actions = [a for a, q in enumerate(q_table[state]) if q == max_q]
                    action = random.choice(best_actions)

                next_state = action
                if next_state < 0 or next_state >= len(states):
                    return random.randint(0, 6)

                # Improved reward logic
                if mode == "batting":
                    if state == action:
                        reward = -20  # Strong penalty for getting out
                    else:
                        reward = 10 + 2 * action  # Strong reward for runs scored
                elif mode == "bowling":
                    if state == action:
                        reward = 15  # Strong reward for getting player out
                    else:
                        reward = -2 * state  # Strong penalty for runs conceded

                # Q-learning update
                q_table[state, action] += alpha * (reward + gamma * np.max(q_table[next_state]) - q_table[state, action])

                return action
            else:
                return random.randint(0, 6)

        user_bats_first = random.choice([True, False])

        if user_bats_first:
            while True:
                user_num = random.randint(0, 6)
                player_freq[user_num] += 1
                comp_num = get_comp_number(player_freq, "bowling")
                if user_num == comp_num:
                    break
                player_score += user_num if user_num != 0 else comp_num
            target = player_score + 1

            player_freq = defaultdict(int)
            while True:
                user_num = random.randint(0, 6)
                player_freq[user_num] += 1
                comp_num = get_comp_number(player_freq, "batting")
                if user_num == comp_num:
                    break
                computer_score += comp_num if comp_num != 0 else user_num
                if computer_score >= target:
                    break
        else:
            while True:
                user_num = random.randint(0, 6)
                player_freq[user_num] += 1
                comp_num = get_comp_number(player_freq, "batting")
                if user_num == comp_num:
                    break
                computer_score += comp_num if comp_num != 0 else user_num
            target = computer_score + 1

            player_freq = defaultdict(int)
            while True:
                user_num = random.randint(0, 6)
                player_freq[user_num] += 1
                comp_num = get_comp_number(player_freq, "bowling")
                if user_num == comp_num:
                    break
                player_score += user_num if user_num != 0 else comp_num
                if player_score >= target:
                    break

        if player_score > computer_score:
            user_wins += 1
        elif player_score < computer_score:
            computer_wins += 1
        else:
            draws += 1

        # After determining winner at the end of simulate_game
        if difficulty == "Hard":
            if player_score > computer_score:
                q_table += -5  # Penalize for computer loss
            elif player_score < computer_score:
                q_table += 5   # Reward for computer win

    return user_wins / num_games * 100, computer_wins / num_games * 100, draws / num_games * 100

# Run simulation
easy_results = simulate_game("Easy")
medium_results = simulate_game("Medium")
hard_results = simulate_game("Hard")

print("Results for 1,00,000 games in 0.9 randomness :")
print(f"Easy Mode    - User Win: {easy_results[0]:.2f}%, Computer Win: {easy_results[1]:.2f}%, Draw: {easy_results[2]:.2f}%")
print(f"Medium Mode  - User Win: {medium_results[0]:.2f}%, Computer Win: {medium_results[1]:.2f}%, Draw: {medium_results[2]:.2f}%")
print(f"Hard Mode    - User Win: {hard_results[0]:.2f}%, Computer Win: {hard_results[1]:.2f}%, Draw: {hard_results[2]:.2f}%")

# Plotting
labels = ['User Win %', 'Computer Win %', 'Draw %']
x = range(len(labels))
plt.figure(figsize=(8,5))
plt.bar([i-0.15 for i in x], easy_results, width=0.3, label='Easy', color='skyblue')
plt.bar([i+0.15 for i in x], medium_results, width=0.3, label='Medium', color='orange')
plt.bar([i+0.45 for i in x], hard_results, width=0.3, label='Hard', color='lightgreen')
plt.xlabel('Game Outcomes')
plt.xticks(x, labels)
plt.ylabel('Percentage')
plt.title('Hand Cricket Simulation Results (1,00,000 games)')
plt.legend()
plt.tight_layout()
plt.show()
