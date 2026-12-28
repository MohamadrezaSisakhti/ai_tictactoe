"""
Q-learning Agent (جدولی) برای بازی دوز.
گام ۷ - روش دوم برای مقایسه با Minimax مبتنی بر دیتاست
(طراحی: عرفان دهستانی | طبق design_step7.md)

ایده‌ی ساده:
    برای هر «تخته + حرکت» یک عدد Q نگه می‌داریم که می‌گوید این حرکت چقدر خوب است.
    در آموزش، بازی می‌کنیم و بعد از هر بازی عددها را به‌روز می‌کنیم:
        برد = +1 ،  مساوی = 0 ،  باخت = -1
    بعد از آموزش، همیشه حرکتی را می‌زنیم که Q بیشتری دارد.

قرارداد (مثل MinimaxAgent):
    agent = QLearningAgent(player=1)
    agent.train(n_games=10000, seed=0)       # یادگیری
    action = agent.select_action(env)        # عدد ۰ تا ۸ یا None
    agent.q_size                             # تعداد ورودی‌های جدول Q
"""

import random

WIN_LINES = [
    (0, 1, 2), (3, 4, 5), (6, 7, 8),   # سطرها
    (0, 3, 6), (1, 4, 7), (2, 5, 8),   # ستون‌ها
    (0, 4, 8), (2, 4, 6),              # قطرها
]


def find_winner(board):
    """برنده‌ی تخته: 1 یا -1، و اگر کسی نبرده 0."""
    for a, b, c in WIN_LINES:
        if board[a] != 0 and board[a] == board[b] == board[c]:
            return board[a]
    return 0


def legal_moves(board):
    return [i for i in range(9) if board[i] == 0]


def from_my_view(board, me):
    """تخته را طوری می‌نویسیم که مهره‌های «من» همیشه +1 باشند.
    این‌طوری یک جدول برای هر دو نقش (X و O) کافی است."""
    return tuple(v * me for v in board)


class QLearningAgent:
    def __init__(self, player=1, alpha=0.3, epsilon=0.2, table=None):
        if player not in (1, -1):
            raise ValueError("player must be 1 (X) or -1 (O).")
        self.player = player
        self.alpha = alpha          # سرعت یادگیری
        self.epsilon = epsilon      # احتمال حرکت تصادفی «فقط در آموزش»
        self.q = table if table is not None else {}   # کلید: (تخته از دید من، حرکت)
        self.train_games = 0        # چند بازی آموزش دیده
        self.nodes = 0              # برای هم‌شکل بودن با Minimax: چند ورودی جدول خوانده شد

    @property
    def q_size(self):
        return len(self.q)

    def _q(self, state, action):
        return self.q.get((state, action), 0.0)

    def _best_action(self, state, moves):
        """حرکتی با بیشترین Q؛ اگر چند تا برابر بودند، کوچک‌ترین شماره (بدون تصادف)."""
        best_value = max(self._q(state, a) for a in moves)
        return min(a for a in moves if self._q(state, a) == best_value)

    # ------------------------------------------------------------------
    def train(self, n_games, seed=0):
        """n_games بازی در برابر بازیکن تصادفی؛ نقش من یک‌درمیان X و O است."""
        rng = random.Random(seed)

        for game in range(n_games):
            me = 1 if (self.train_games + game) % 2 == 0 else -1
            board = [0] * 9
            turn = 1                                  # X همیشه اول بازی می‌کند
            my_moves = []                             # لیست (تخته از دید من، حرکت)
            reward = 0

            while True:
                moves = legal_moves(board)
                if turn == me:
                    state = from_my_view(board, me)
                    if rng.random() < self.epsilon:   # گاهی امتحان کردن حرکت تازه
                        action = rng.choice(moves)
                    else:
                        best = max(self._q(state, a) for a in moves)
                        action = rng.choice([a for a in moves if self._q(state, a) == best])
                    my_moves.append((state, action))
                    board[action] = me
                else:
                    board[rng.choice(moves)] = turn   # حریف تصادفی

                winner = find_winner(board)
                if winner != 0:
                    reward = 1 if winner == me else -1
                    break
                if not legal_moves(board):
                    reward = 0
                    break
                turn = -turn

            # به‌روزرسانی از آخرین حرکتِ من به اولین
            for i in range(len(my_moves) - 1, -1, -1):
                state, action = my_moves[i]
                if i == len(my_moves) - 1:
                    target = reward                   # آخرین حرکت: پاداش واقعی
                else:
                    next_state = my_moves[i + 1][0]
                    next_moves = legal_moves(next_state)
                    target = max(self._q(next_state, a) for a in next_moves)
                old = self._q(state, action)
                self.q[(state, action)] = old + self.alpha * (target - old)

        self.train_games += n_games
        return self

    # ------------------------------------------------------------------
    def select_action(self, env):
        """بهترین خانه (۰ تا ۸) طبق جدول Q؛ بدون تصادف و بدون دست زدن به تخته‌ی اصلی."""
        legal = env.get_legal_actions()
        if not legal:
            return None
        me = int(env.current_player)
        board = [int(v) for v in env.board]           # کپی
        state = from_my_view(board, me)
        self.nodes += len(legal)
        return self._best_action(state, legal)


# ----------------------------------------------------------------------
# خودآزمایی سریع:  python qlearning_agent.py
# ----------------------------------------------------------------------
if __name__ == "__main__":
    from tictactoe_env import TicTacToeEnv
    from baseline_agent import RandomBaselineAgent

    def play(agent_x, agent_o):
        env = TicTacToeEnv()
        env.reset()
        while not env.done:
            agent = agent_x if env.current_player == 1 else agent_o
            before = env.board.copy()
            action = agent.select_action(env)
            assert (env.board == before).all(), "بازیکن تخته‌ی اصلی را تغییر داد"
            assert action in env.get_legal_actions(), f"حرکت غیرمجاز {action}"
            env.step(action)
        return int(env.winner)

    agent_fresh = QLearningAgent()
    assert agent_fresh.select_action(TicTacToeEnv()) == 0          # بدون آموزش: همه Q=0 -> کوچک‌ترین شماره
    print("OK  بدون آموزش حرکت مجاز می‌دهد")

    agent = QLearningAgent().train(20000, seed=0)
    print(f"آموزش {agent.train_games} بازی، اندازه‌ی جدول Q: {agent.q_size}")

    for me, name in ((1, "X"), (-1, "O")):
        results = []
        for g in range(200):
            q_agent = QLearningAgent(player=me, table=agent.q)
            rnd = RandomBaselineAgent(player=-me, seed=1000 + g)
            results.append(play(q_agent, rnd) if me == 1 else play(rnd, q_agent))
        w, d, l = (sum(1 for r in results if r == me),
                   sum(1 for r in results if r == 0),
                   sum(1 for r in results if r == -me))
        print(f"OK  Q-learning در نقش {name} در برابر تصادفی (200 بازی): برد {w}  مساوی {d}  باخت {l}")
        assert w > 100, "باید از بازیکن تصادفی بهتر باشد"

    # تکرارپذیری: با همان seed دو بار آموزش => همان جدول
    a1 = QLearningAgent().train(2000, seed=5)
    a2 = QLearningAgent().train(2000, seed=5)
    assert a1.q == a2.q
    print("OK  آموزش با seed ثابت تکرارپذیر است")
    print("\nهمه‌ی تست‌ها درست بود.")
