# LLD practice problems

Machine-coding problems with runnable solutions.

## Contents

- [Problem: Tic-tac-toe and Snake & Ladder (game modeling)](#problem-tic-tac-toe-and-snake--ladder-game-modeling)
- [Problem: Chess](#problem-chess)
- [Problem: Snake game](#problem-snake-game)
- [Problem: Library management](#problem-library-management)
- [Problem: Meeting room scheduler / calendar](#problem-meeting-room-scheduler--calendar)
- [Problem: Hotel booking](#problem-hotel-booking)
- [Problem: Car / bike rental](#problem-car--bike-rental)
- [Problem: Parking lot](#problem-parking-lot)
- [Problem: Splitwise (expense sharing)](#problem-splitwise-expense-sharing)
- [Problem: Elevator system](#problem-elevator-system)
- [Problem: Rate limiter](#problem-rate-limiter)
- [Problem: Shopping cart + coupons](#problem-shopping-cart--coupons)
- [Problem: Vending machine](#problem-vending-machine)
- [Problem: Text editor with undo and redo](#problem-text-editor-with-undo-and-redo)
- [Problem: ATM](#problem-atm)
- [Problem: Food ordering (Zomato / Swiggy)](#problem-food-ordering-zomato--swiggy)
- [Problem: Ride sharing (Uber-style LLD)](#problem-ride-sharing-uber-style-lld)
- [Problem: Customer issue resolution system](#problem-customer-issue-resolution-system)
- [Problem: Task tracker (Jira-style)](#problem-task-tracker-jira-style)
- [Problem: Online auction](#problem-online-auction)
- [Problem: Cricket scoreboard](#problem-cricket-scoreboard)
- [Problem: Logging framework](#problem-logging-framework)
- [Problem: Notification / pub-sub system](#problem-notification--pub-sub-system)
- [Problem: In-memory file system](#problem-in-memory-file-system)
- [Problem: Stack Overflow / Q&A](#problem-stack-overflow--qa)
- [Problem: LRU cache and LFU cache (with TTL)](#problem-lru-cache-and-lfu-cache-with-ttl)
- [Problem: Key-value store with transactions](#problem-key-value-store-with-transactions)
- [Problem: Task scheduler / job scheduler](#problem-task-scheduler--job-scheduler)

---

## Problem: Tic-tac-toe and Snake & Ladder (game modeling)

**How often asked:** common · **Builds on:** [OOP in depth](lld-oop.md#oop-in-depth), [Class relationships and UML](lld-oop.md#class-relationships-and-uml), [Modeling techniques that come up in every problem](lld-oop.md#modeling-techniques-that-come-up-in-every-problem)

**Game modeling pattern:** `Game` owns board, players, turn order, status; `Player` is data; moves are validated before changing anything; win check is separate; randomness (dice) is injected so tests are deterministic.

**Tic-tac-toe (N×N, O(1) win check):** keep counters per row, column and both diagonals (+1 for X, −1 for O); a counter reaching ±N means a win.

```python
class TicTacToe:
    def __init__(self, n: int = 3, players=("X", "O")):
        self.n, self.players = n, players
        self.board = [[None] * n for _ in range(n)]
        self._rows, self._cols = [0] * n, [0] * n
        self._diag = self._anti = 0
        self.turn, self.moves, self.winner = 0, 0, None

    def play(self, r: int, c: int) -> str | None:
        """Returns the winner, 'DRAW', or None if the game continues."""
        if self.winner:
            raise ValueError("game over")
        if not (0 <= r < self.n and 0 <= c < self.n) or self.board[r][c]:
            raise ValueError("invalid move")
        player = self.players[self.turn]
        self.board[r][c] = player
        d = 1 if self.turn == 0 else -1
        self._rows[r] += d; self._cols[c] += d
        if r == c: self._diag += d
        if r + c == self.n - 1: self._anti += d
        self.moves += 1
        if self.n in (abs(self._rows[r]), abs(self._cols[c]), abs(self._diag), abs(self._anti)):
            self.winner = player
        elif self.moves == self.n * self.n:
            self.winner = "DRAW"
        self.turn ^= 1
        return self.winner

g = TicTacToe()
for move in [(0, 0), (1, 0), (1, 1), (2, 0)]:
    assert g.play(*move) is None
assert g.play(2, 2) == "X"

g = TicTacToe()
for r, c in [(0, 0), (0, 1), (0, 2), (1, 1), (1, 0), (1, 2), (2, 1), (2, 0)]:
    assert g.play(r, c) is None
assert g.play(2, 2) == "DRAW"
```

**Snake & Ladder:** board 1..100; snakes `head → tail`, ladders `bottom → top`; players take turns in order; roll moves forward; a roll that passes 100 means no move; landing on a snake/ladder jumps; first to exactly 100 wins.

```python
import random
from collections import deque

class SnakeLadderGame:
    def __init__(self, players: list[str], snakes: dict[int, int], ladders: dict[int, int],
                 size: int = 100, dice=None):
        if len(set(players)) != len(players) or len(players) < 2:
            raise ValueError("need 2+ unique players")
        for head, tail in snakes.items():
            if not (1 < tail < head < size):
                raise ValueError(f"bad snake {head}->{tail}")
        for bottom, top in ladders.items():
            if not (1 < bottom < top < size):
                raise ValueError(f"bad ladder {bottom}->{top}")
        if set(snakes) & set(ladders):
            raise ValueError("a cell can't start both a snake and a ladder")
        self.size = size
        self.jumps = {**snakes, **ladders}
        self.positions = {p: 0 for p in players}
        self.turns = deque(players)
        self.dice = dice or (lambda: random.randint(1, 6))
        self.winner: str | None = None

    def play_turn(self) -> tuple[str, int, int]:
        if self.winner:
            raise RuntimeError("game over")
        player = self.turns[0]
        roll = self.dice()
        target = self.positions[player] + roll
        if target <= self.size:                     # overshoot = stay
            self.positions[player] = self.jumps.get(target, target)
        if self.positions[player] == self.size:
            self.winner = player
        else:
            self.turns.rotate(-1)
        return player, roll, self.positions[player]

rolls = iter([1, 6, 3, 4, 2])
g = SnakeLadderGame(["ann", "bob"], snakes={9: 2}, ladders={4: 96}, dice=lambda: next(rolls))
assert g.play_turn() == ("ann", 1, 1)
assert g.play_turn() == ("bob", 6, 6)
assert g.play_turn() == ("ann", 3, 96)               # ladder 4 → 96
assert g.play_turn() == ("bob", 4, 10)
assert g.play_turn() == ("ann", 2, 98)
rolls2 = iter([5, 1, 2])
g.dice = lambda: next(rolls2)
assert g.play_turn() == ("bob", 5, 15)
assert g.play_turn() == ("ann", 1, 99)
g.play_turn()                                         # bob 15 → 17
g.dice = lambda: 1
assert g.play_turn() == ("ann", 1, 100) and g.winner == "ann"
```

**Follow-ups:** multiple dice / "6 gives another turn" (rule strategy) · undo (Command) · AI player for tic-tac-toe (strategy `choose_move`, minimax) · chess: `Piece` subclasses generate candidate moves; `Board.is_legal(move)` also checks the king isn't left in check — candidate move ≠ legal move.


## Problem: Chess

**How often asked:** common · **Builds on:** [Polymorphism](lld-oop.md#polymorphism), [Inheritance](lld-oop.md#inheritance), [Validate → compute → commit](lld-oop.md#validate--compute--commit)

Chess is the classic "show me polymorphism" problem. Nobody expects castling and en passant in 45 minutes; they expect a clean way for each piece to describe its own moves, and the one rule that ties them together: **a move is legal only if it doesn't leave your own king in check.**

**Clarify:** two players, standard board; validate moves; detect check, checkmate and stalemate. Usually out of scope at first: castling, en passant, promotion, timers, draw by repetition — mention them as extensions.

**Entities**
- `Color` · `Piece` (abstract) → `King`, `Queen`, `Rook`, `Bishop`, `Knight`, `Pawn`. Each knows which squares it attacks and moves to.
- `Board` — a dict from square to piece (sparse: only occupied squares).
- `Game` — whose turn, move history, legality, status.

**The key design idea:** most pieces are "a set of directions, and whether they slide". Rook = 4 straight directions, sliding; bishop = 4 diagonals, sliding; queen = both; king = all 8, one step; knight = 8 jumps. One shared `attacks()` handles all of them, and only the pawn (which moves and captures differently) overrides it.

```python
from enum import Enum

class Color(Enum):
    WHITE = "white"
    BLACK = "black"

    @property
    def other(self) -> "Color":
        return Color.BLACK if self is Color.WHITE else Color.WHITE

Square = tuple[int, int]                     # (file 0–7 = a–h, rank 0–7 = 1–8)
ORTH = ((1, 0), (-1, 0), (0, 1), (0, -1))
DIAG = ((1, 1), (1, -1), (-1, 1), (-1, -1))

class Piece:
    directions: tuple = ()
    slides = False

    def __init__(self, color: Color):
        self.color = color

    def attacks(self, board: dict, sq: Square) -> list[Square]:
        out = []
        for df, dr in self.directions:
            f, r = sq[0] + df, sq[1] + dr
            while 0 <= f < 8 and 0 <= r < 8:
                target = board.get((f, r))
                if target is None or target.color is not self.color:
                    out.append((f, r))
                if target is not None or not self.slides:
                    break                     # blocked, or a one-step piece
                f, r = f + df, r + dr
        return out

    def moves(self, board: dict, sq: Square) -> list[Square]:
        return self.attacks(board, sq)

class Rook(Piece):   directions, slides = ORTH, True
class Bishop(Piece): directions, slides = DIAG, True
class Queen(Piece):  directions, slides = ORTH + DIAG, True
class King(Piece):   directions = ORTH + DIAG
class Knight(Piece): directions = ((1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1))

class Pawn(Piece):
    def _step(self) -> int:
        return 1 if self.color is Color.WHITE else -1

    def attacks(self, board, sq):
        out = []
        for df in (-1, 1):
            t = (sq[0] + df, sq[1] + self._step())
            p = board.get(t)
            if p is not None and p.color is not self.color:
                out.append(t)
        return out

    def moves(self, board, sq):
        out, one = self.attacks(board, sq), (sq[0], sq[1] + self._step())
        if 0 <= one[1] < 8 and board.get(one) is None:
            out.append(one)
            two = (sq[0], sq[1] + 2 * self._step())
            start_rank = 1 if self.color is Color.WHITE else 6
            if sq[1] == start_rank and board.get(two) is None:
                out.append(two)
        return out

class IllegalMove(Exception): ...

def parse(name: str) -> Square:
    return ord(name[0]) - ord("a"), int(name[1]) - 1

class Game:
    BACK_RANK = (Rook, Knight, Bishop, Queen, King, Bishop, Knight, Rook)

    def __init__(self):
        self.board: dict[Square, Piece] = {}
        for f, cls in enumerate(self.BACK_RANK):
            self.board[(f, 0)], self.board[(f, 7)] = cls(Color.WHITE), cls(Color.BLACK)
            self.board[(f, 1)], self.board[(f, 6)] = Pawn(Color.WHITE), Pawn(Color.BLACK)
        self.turn, self.history = Color.WHITE, []

    @staticmethod
    def _after(board: dict, frm: Square, to: Square) -> dict:
        new = dict(board)
        new[to] = new.pop(frm)                 # captures by overwriting
        return new

    @staticmethod
    def in_check(board: dict, color: Color) -> bool:
        king = next(sq for sq, p in board.items() if isinstance(p, King) and p.color is color)
        return any(king in p.attacks(board, sq) for sq, p in board.items() if p.color is not color)

    def legal_moves(self, color: Color) -> list[tuple[Square, Square]]:
        return [(sq, to) for sq, p in self.board.items() if p.color is color
                for to in p.moves(self.board, sq)
                if not self.in_check(self._after(self.board, sq, to), color)]

    def move(self, frm: str, to: str) -> str:
        f, t = parse(frm), parse(to)
        piece = self.board.get(f)
        if piece is None or piece.color is not self.turn:
            raise IllegalMove(f"no {self.turn.value} piece on {frm}")
        if t not in piece.moves(self.board, f):
            raise IllegalMove(f"{type(piece).__name__} can't move {frm}→{to}")
        after = self._after(self.board, f, t)
        if self.in_check(after, self.turn):
            raise IllegalMove("that would leave your king in check")
        self.board, self.turn = after, self.turn.other
        self.history.append((frm, to))
        return self.status()

    def status(self) -> str:
        if self.legal_moves(self.turn):
            return "CHECK" if self.in_check(self.board, self.turn) else "ONGOING"
        return "CHECKMATE" if self.in_check(self.board, self.turn) else "STALEMATE"

g = Game()
# blocked by own pawn; not black's turn
for bad in [("e1", "e2"), ("e7", "e5")]:
    try:
        g.move(*bad); raise AssertionError("should be illegal")
    except IllegalMove:
        pass
assert g.move("f2", "f3") == "ONGOING"
assert g.move("e7", "e5") == "ONGOING"
assert g.move("g2", "g4") == "ONGOING"
# fool's mate, the shortest possible game
assert g.move("d8", "h4") == "CHECKMATE"
assert len(g.history) == 4
```

**Why each piece class, and not one big `if piece_type == ...`?** Adding a fairy piece (a "camel" that jumps 3+1) is one new subclass with its directions. Rules that involve the whole game — check, castling rights, en passant — live in `Game`, because a single piece can't know them.

**Extensions, and where each goes**
- *Castling:* a `Game` rule — king and rook haven't moved (track it in history), squares between are empty, and the king doesn't pass through an attacked square.
- *Promotion:* `Game.move` takes an optional piece type when a pawn reaches the last rank.
- *Undo:* the move history already exists; store captured pieces with each move (Command pattern) — see [Problem: Text editor with undo and redo](#problem-text-editor-with-undo-and-redo).
- *Timers:* a `Clock` per player, injected so tests don't sleep.
- *Performance:* recomputing check by scanning every piece is fine here; engines use bitboards (64-bit integers per piece type), which an LLD round never expects.


## Problem: Snake game

**How often asked:** occasional (LeetCode 353, "Design Snake Game") · **Builds on:** [Allocation with fast lookup](lld-oop.md#allocation-with-fast-lookup)

The snake is a queue: the head is added at the front each move, and the tail leaves from the back — unless it just ate. The only subtle bug is the order of operations: **the tail moves before you check whether the head hits the body**, so moving into the square the tail is leaving is allowed.

- Body as a `deque` (O(1) at both ends) plus a `set` of occupied cells (O(1) collision checks).
- Food appears in a fixed order (as LeetCode gives it).

```python
from collections import deque

class SnakeGame:
    DIRS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}

    def __init__(self, width: int, height: int, food: list[list[int]]):
        self.w, self.h = width, height
        self.food = deque(tuple(f) for f in food)
        self.body = deque([(0, 0)])            # head at the left
        self.cells = {(0, 0)}
        self.score = 0

    def move(self, direction: str) -> int:
        dr, dc = self.DIRS[direction]
        head = (self.body[0][0] + dr, self.body[0][1] + dc)
        if not (0 <= head[0] < self.h and 0 <= head[1] < self.w):
            return -1                          # hit a wall
        if self.food and self.food[0] == head:
            self.food.popleft()
            self.score += 1                    # grows: the tail stays
        else:
            self.cells.discard(self.body.pop())   # the tail leaves first
        if head in self.cells:
            return -1                          # bit itself
        self.body.appendleft(head)
        self.cells.add(head)
        return self.score

game = SnakeGame(3, 2, [[1, 2], [0, 1]])
assert [game.move(d) for d in "RDRUL"] == [0, 0, 1, 1, 2]
assert game.move("U") == -1

full = SnakeGame(2, 2, [[0, 1], [1, 1], [1, 0]])
# the snake now fills the whole grid
assert [full.move(d) for d in "RDL"] == [1, 2, 3]
# moving into the cell the tail just left is fine
assert full.move("U") == 3
```

**Follow-ups:** random food placement on a free cell (keep a list of free cells, swap-remove for O(1)) · a game loop with a tick and keyboard input (separate the model from the loop, so this class stays testable) · two snakes (collision checks against both bodies).


## Problem: Library management

**How often asked:** common · **Builds on:** [OOP in depth](lld-oop.md#oop-in-depth), [Class relationships and UML](lld-oop.md#class-relationships-and-uml), [Modeling techniques that come up in every problem](lld-oop.md#modeling-techniques-that-come-up-in-every-problem)

**Clarify:** catalog of books with multiple physical copies; members borrow (limit per member), return, reserve when none available; fines for late returns; search by title/author.

**Entities**
- `Book(isbn, title, author)` — catalog information. `BookCopy(id, isbn, status, held_for, hold_until)` — the physical item (**key modeling point: book ≠ copy**).
- `Member(id, name, max_loans, fines)` · `Loan(id, copy_id, member_id, due, returned_on)`.
- Reservation queue per ISBN (FIFO). `FinePolicy` strategy. Observer callback to notify members.

**Invariants:** a copy is AVAILABLE, ON_HOLD (for one member), or BORROWED (one open loan); a member's open loans ≤ max; members with unpaid fines can't borrow.

```python
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import date, timedelta
from enum import Enum, auto
from itertools import count

class CopyStatus(Enum):
    AVAILABLE = auto()
    ON_HOLD = auto()
    BORROWED = auto()

class LibraryError(Exception): ...

@dataclass(frozen=True)
class Book:
    isbn: str
    title: str
    author: str

@dataclass
class BookCopy:
    id: int
    isbn: str
    status: CopyStatus = CopyStatus.AVAILABLE
    held_for: str | None = None
    hold_until: date | None = None

@dataclass
class Member:
    id: str
    name: str
    max_loans: int = 3
    fines: int = 0

@dataclass
class Loan:
    id: int
    copy_id: int
    member_id: str
    due: date
    returned_on: date | None = None

def per_day_fine(rate: int = 10, cap: int = 500):
    return lambda days_late: min(cap, max(0, days_late) * rate)

class Library:
    LOAN_DAYS, HOLD_DAYS = 14, 3

    def __init__(self, fine_policy=per_day_fine(), notify=lambda member_id, msg: None):
        self.books: dict[str, Book] = {}
        self.copies: dict[int, BookCopy] = {}
        self.members: dict[str, Member] = {}
        self.loans: dict[int, Loan] = {}
        self._open_loan_by_copy: dict[int, int] = {}
        self._reservations: dict[str, deque] = defaultdict(deque)
        self._fine, self._notify = fine_policy, notify
        self._copy_ids, self._loan_ids = count(1), count(1)

    def add_book(self, book: Book, copies: int = 1) -> list[int]:
        self.books[book.isbn] = book
        ids = []
        for _ in range(copies):
            c = BookCopy(next(self._copy_ids), book.isbn)
            self.copies[c.id] = c
            ids.append(c.id)
        return ids

    def add_member(self, m: Member) -> None:
        self.members[m.id] = m

    def search(self, title: str = "", author: str = "") -> list[Book]:
        t, a = title.lower(), author.lower()
        return [b for b in self.books.values() if t in b.title.lower() and a in b.author.lower()]

    def _usable_by(self, c: BookCopy, member_id: str, today: date) -> bool:
        if c.status is CopyStatus.AVAILABLE:
            return True
        if c.status is CopyStatus.ON_HOLD:
            # expired holds are free
            return c.held_for == member_id or c.hold_until < today
        return False

    def checkout(self, member_id: str, isbn: str, today: date) -> Loan:
        m = self.members.get(member_id)
        if m is None or isbn not in self.books:
            raise LibraryError("unknown member or book")
        if m.fines:
            raise LibraryError("pay fines first")
        open_loans = sum(1 for l in self.loans.values() if l.member_id == member_id and not l.returned_on)
        if open_loans >= m.max_loans:
            raise LibraryError("loan limit reached")
        candidates = [c for c in self.copies.values() if c.isbn == isbn and self._usable_by(c, member_id, today)]
        if not candidates:
            raise LibraryError("no copy available; reserve instead")
        # own hold first
        copy = min(candidates, key=lambda c: (c.held_for != member_id, c.id))
        if member_id in self._reservations[isbn]:
            self._reservations[isbn].remove(member_id)
        copy.status, copy.held_for, copy.hold_until = CopyStatus.BORROWED, None, None
        loan = Loan(next(self._loan_ids), copy.id, member_id, today + timedelta(days=self.LOAN_DAYS))
        self.loans[loan.id] = loan
        self._open_loan_by_copy[copy.id] = loan.id
        return loan

    def return_copy(self, copy_id: int, today: date) -> int:
        loan_id = self._open_loan_by_copy.pop(copy_id, None)
        if loan_id is None:
            raise LibraryError("copy is not on loan")
        loan = self.loans[loan_id]
        loan.returned_on = today
        fine = self._fine((today - loan.due).days)
        self.members[loan.member_id].fines += fine
        copy = self.copies[copy_id]
        queue_ = self._reservations[copy.isbn]
        if queue_:
            nxt = queue_.popleft()
            copy.status, copy.held_for = CopyStatus.ON_HOLD, nxt
            copy.hold_until = today + timedelta(days=self.HOLD_DAYS)
            self._notify(nxt, f"'{self.books[copy.isbn].title}' is ready for pickup")
        else:
            copy.status = CopyStatus.AVAILABLE
        return fine

    def reserve(self, member_id: str, isbn: str, today: date) -> int:
        if any(self._usable_by(c, member_id, today) for c in self.copies.values() if c.isbn == isbn):
            raise LibraryError("a copy is available; check it out")
        q = self._reservations[isbn]
        if member_id in q:
            raise LibraryError("already reserved")
        q.append(member_id)
        return len(q)

    def pay_fine(self, member_id: str, amount: int) -> None:
        m = self.members[member_id]
        if not 0 < amount <= m.fines:
            raise LibraryError("invalid amount")
        m.fines -= amount

msgs = []
lib = Library(notify=lambda mid, msg: msgs.append((mid, msg)))
lib.add_book(Book("111", "Clean Code", "Robert Martin"), copies=1)
lib.add_member(Member("m1", "Asha")); lib.add_member(Member("m2", "Ravi"))
d0 = date(2025, 1, 1)
loan = lib.checkout("m1", "111", d0)
assert lib.search(author="martin")[0].isbn == "111"
try:
    lib.checkout("m2", "111", d0); assert False
except LibraryError:
    pass
assert lib.reserve("m2", "111", d0) == 1
fine = lib.return_copy(loan.copy_id, d0 + timedelta(days=17))     # 3 days late
assert fine == 30 and lib.members["m1"].fines == 30
assert msgs == [("m2", "'Clean Code' is ready for pickup")]
try:
    # fines + held for m2
    lib.checkout("m1", "111", d0 + timedelta(days=17)); assert False
except LibraryError:
    pass
loan2 = lib.checkout("m2", "111", d0 + timedelta(days=18))
assert lib.copies[loan2.copy_id].status is CopyStatus.BORROWED
lib.pay_fine("m1", 30)
assert lib.members["m1"].fines == 0
```

**Follow-ups:** renewals (extend `due` if nobody reserved) · e-books (copy without physical status, concurrent loan licenses) · search at scale (inverted index) · two librarians checking out the last copy (lock around checkout or a conditional DB update).

#### The modelling decision that decides this interview

Most weak answers have a `Book` with a `status` field. Then the library owns two copies of *Clean Code*, one is borrowed, and `Book.status` can't say what's true. Splitting **catalogue entry** (`Book`: what the title is) from **physical item** (`BookCopy`: where this copy is) fixes that, and it's the same split you'll use again and again: product vs inventory unit, flight vs seat, movie vs show. Say it out loud early; interviewers listen for it.

Reservations are where the second bug hides: when a copy is returned and someone is waiting, the copy must go to **that member** (`ON_HOLD` for a few days), not back to the shelf where the next walk-in could take it.


## Problem: Meeting room scheduler / calendar

**How often asked:** common · **Builds on:** [OOP in depth](lld-oop.md#oop-in-depth), [Class relationships and UML](lld-oop.md#class-relationships-and-uml), [Modeling techniques that come up in every problem](lld-oop.md#modeling-techniques-that-come-up-in-every-problem)

**Clarify:** rooms with capacity; book `[start, end)` for N attendees; pick a room automatically; cancel; list a room's bookings.

**Key idea:** keep each room's bookings **sorted by start**. A new interval `[s, e)` is free iff the booking just before it ends ≤ s and the booking just after starts ≥ e → `bisect`, O(log n) check.

**Room choice strategy:** smallest room with enough capacity that's free (saves big rooms).

```python
import bisect
from dataclasses import dataclass
from itertools import count

@dataclass(frozen=True)
class Booking:
    id: int
    room_id: str
    start: int
    end: int
    attendees: int

class Room:
    def __init__(self, room_id: str, capacity: int):
        self.id, self.capacity = room_id, capacity
        self._starts: list[int] = []
        self._bookings: list[Booking] = []      # sorted by start, non-overlapping

    def is_free(self, start: int, end: int) -> bool:
        i = bisect.bisect_left(self._starts, start)
        if i > 0 and self._bookings[i - 1].end > start:
            return False
        if i < len(self._bookings) and self._bookings[i].start < end:
            return False
        return True

    def add(self, booking: Booking) -> None:
        i = bisect.bisect_left(self._starts, booking.start)
        self._starts.insert(i, booking.start)
        self._bookings.insert(i, booking)

    def remove(self, booking: Booking) -> None:
        i = self._bookings.index(booking)
        del self._starts[i], self._bookings[i]

    def bookings(self) -> list[Booking]:
        return list(self._bookings)

class Scheduler:
    def __init__(self, rooms):
        self._rooms = sorted(rooms, key=lambda r: (r.capacity, r.id))
        self._by_id: dict[int, Booking] = {}
        self._ids = count(1)

    def book(self, start: int, end: int, attendees: int) -> Booking:
        if start >= end or attendees <= 0:
            raise ValueError("invalid request")
        for room in self._rooms:                       # smallest fitting room first
            if room.capacity >= attendees and room.is_free(start, end):
                booking = Booking(next(self._ids), room.id, start, end, attendees)
                room.add(booking)
                self._by_id[booking.id] = booking
                return booking
        raise LookupError("no room available")

    def cancel(self, booking_id: int) -> None:
        booking = self._by_id.pop(booking_id)
        next(r for r in self._rooms if r.id == booking.room_id).remove(booking)

s = Scheduler([Room("big", 10), Room("small", 4)])
b1 = s.book(9, 10, 3)
assert b1.room_id == "small"
assert s.book(9, 10, 3).room_id == "big"          # small is busy -> big
try:
    s.book(9, 11, 2); assert False
except LookupError:
    pass
assert s.book(10, 11, 4).room_id == "small"       # [9,10) and [10,11) don't overlap
s.cancel(b1.id)
assert s.book(9, 10, 2).room_id == "small"
```

**Follow-ups**
- *Recurring meetings?* Expand occurrences in a window and book all-or-nothing.
- *Find the earliest free slot of length L for a set of people?* Merge everyone's busy intervals (sort + merge), then scan gaps.
- *Many rooms?* Index rooms by capacity; an interval tree per room for overlap queries.

#### Why a sorted list and not a minute-by-minute grid?

A boolean array per room per minute (`busy[room][minute]`) makes the overlap check trivial and is a perfectly good answer for a small, fixed horizon (one day, 15-minute slots). It falls apart for arbitrary times, long horizons and many rooms: memory grows with time, not with bookings, and a one-hour check touches 60 cells. Keeping each room's bookings sorted and binary-searching the neighbours costs O(log n) per check and memory proportional to bookings. If the interviewer pushes further (thousands of bookings per room, frequent range queries), an **interval tree** answers "anything overlapping [s, e)?" in O(log n + k).


## Problem: Hotel booking

**How often asked:** common · **Builds on:** [OOP in depth](lld-oop.md#oop-in-depth), [Class relationships and UML](lld-oop.md#class-relationships-and-uml), [Modeling techniques that come up in every problem](lld-oop.md#modeling-techniques-that-come-up-in-every-problem)

**Clarify:** rooms of types (single/double/suite) with nightly rates; search availability for a date range; book (system picks a room); check-in/check-out; cancel; weekend surcharge.

**Entities**
- `Room(number, type, rate)` · `Reservation(id, guest, room, check_in, check_out, status, amount)`.
- `ReservationStatus`: `RESERVED → CHECKED_IN → CHECKED_OUT`, `RESERVED → CANCELLED` (transition table).
- `PricingStrategy` — per night; weekend surcharge.
- `Hotel` — owns rooms and reservations.

**Key idea:** a stay is a half-open date range `[check_in, check_out)`; two stays conflict iff `a.in < b.out and b.in < a.out`. Only RESERVED/CHECKED_IN reservations block a room.

```python
from dataclasses import dataclass
from datetime import date, timedelta
from enum import Enum, auto
from itertools import count

class RoomType(Enum):
    SINGLE = auto()
    DOUBLE = auto()
    SUITE = auto()

class ResStatus(Enum):
    RESERVED = auto()
    CHECKED_IN = auto()
    CHECKED_OUT = auto()
    CANCELLED = auto()

ALLOWED = {
    ResStatus.RESERVED: {ResStatus.CHECKED_IN, ResStatus.CANCELLED},
    ResStatus.CHECKED_IN: {ResStatus.CHECKED_OUT},
    ResStatus.CHECKED_OUT: set(),
    ResStatus.CANCELLED: set(),
}
BLOCKING = {ResStatus.RESERVED, ResStatus.CHECKED_IN}

class HotelError(Exception): ...

@dataclass(frozen=True)
class Room:
    number: int
    type: RoomType
    rate: int

@dataclass
class Reservation:
    id: int
    guest: str
    room: int
    check_in: date
    check_out: date
    amount: int
    status: ResStatus = ResStatus.RESERVED

def weekend_surcharge(pct: int = 20):
    def price(room: Room, check_in: date, check_out: date) -> int:
        total, d = 0, check_in
        while d < check_out:
            weekend = d.weekday() in (4, 5)              # Friday and Saturday nights
            total += room.rate * (100 + pct) // 100 if weekend else room.rate
            d += timedelta(days=1)
        return total
    return price

class Hotel:
    def __init__(self, rooms: list[Room], pricing=weekend_surcharge()):
        self.rooms = {r.number: r for r in rooms}
        self.reservations: dict[int, Reservation] = {}
        self._pricing, self._ids = pricing, count(1)

    def _is_free(self, room_no: int, check_in: date, check_out: date) -> bool:
        return not any(r.room == room_no and r.status in BLOCKING
                       and r.check_in < check_out and check_in < r.check_out
                       for r in self.reservations.values())

    def search(self, room_type: RoomType, check_in: date, check_out: date) -> list[Room]:
        if check_in >= check_out:
            raise HotelError("check-out must be after check-in")
        return [r for r in sorted(self.rooms.values(), key=lambda r: r.number)
                if r.type is room_type and self._is_free(r.number, check_in, check_out)]

    def book(self, guest: str, room_type: RoomType, check_in: date, check_out: date) -> Reservation:
        free = self.search(room_type, check_in, check_out)
        if not free:
            raise HotelError("no room available")
        room = free[0]
        res = Reservation(next(self._ids), guest, room.number, check_in, check_out,
                          self._pricing(room, check_in, check_out))
        self.reservations[res.id] = res
        return res

    def _move(self, res_id: int, new: ResStatus) -> Reservation:
        res = self.reservations[res_id]
        if new not in ALLOWED[res.status]:
            raise HotelError(f"{res.status.name} -> {new.name} not allowed")
        res.status = new
        return res

    def check_in(self, res_id: int, today: date) -> None:
        res = self.reservations[res_id]
        if not res.check_in <= today < res.check_out:
            raise HotelError("not within the stay dates")
        self._move(res_id, ResStatus.CHECKED_IN)

    def check_out(self, res_id: int) -> None: self._move(res_id, ResStatus.CHECKED_OUT)
    def cancel(self, res_id: int) -> None: self._move(res_id, ResStatus.CANCELLED)

h = Hotel([Room(101, RoomType.DOUBLE, 1000), Room(102, RoomType.DOUBLE, 1000), Room(201, RoomType.SUITE, 5000)])
# Thu, Fri, Sat nights
r1 = h.book("asha", RoomType.DOUBLE, date(2024, 5, 2), date(2024, 5, 5))
assert r1.room == 101 and r1.amount == 1000 + 1200 + 1200
r2 = h.book("ravi", RoomType.DOUBLE, date(2024, 5, 4), date(2024, 5, 6))
assert r2.room == 102
try:
    h.book("x", RoomType.DOUBLE, date(2024, 5, 4), date(2024, 5, 5)); assert False
except HotelError:
    pass
# back-to-back ok
assert [r.number for r in h.search(RoomType.DOUBLE, date(2024, 5, 5), date(2024, 5, 6))] == [101]
h.cancel(r2.id)
assert [r.number for r in h.search(RoomType.DOUBLE, date(2024, 5, 4), date(2024, 5, 5))] == [102]
h.check_in(r1.id, date(2024, 5, 2)); h.check_out(r1.id)
try:
    h.cancel(r1.id); assert False
except HotelError:
    pass
```

**Follow-ups:** faster availability (per-room sorted interval list + bisect, as in the meeting scheduler; or an interval tree) · overbooking policy · room upgrades (strategy chooses a higher type if none free) · concurrency (lock around search+book, or DB exclusion constraint on date ranges).

#### Why the system picks the room

Guests book a *room type*, not room 204. Letting the hotel assign the actual room at booking time (or even at check-in) keeps flexibility: if 204 needs repairs, any free double will do. In code it means `book()` takes a type and a date range, and a small allocation step chooses a room — the place to plug in rules like "prefer rooms on the same floor for a group" later without touching anything else.

The thing that breaks first under load is the availability check: scanning every reservation for every room is O(rooms × reservations). Per-room sorted lists with binary search (as in the meeting scheduler) make it O(rooms × log n), which is plenty for a single hotel.


## Problem: Car / bike rental

**How often asked:** occasional · **Builds on:** [OOP in depth](lld-oop.md#oop-in-depth), [Class relationships and UML](lld-oop.md#class-relationships-and-uml), [Modeling techniques that come up in every problem](lld-oop.md#modeling-techniques-that-come-up-in-every-problem)

**Clarify:** branches with vehicles of types (sedan, SUV, bike) and hourly prices; book a vehicle type at a branch for `[start, end)`; system picks the cheapest free vehicle; show availability; dynamic pricing (+10% when ≥ 80% of that type at the branch is booked for the slot).

```python
from dataclasses import dataclass, field
from itertools import count

class RentalError(Exception): ...

@dataclass(frozen=True)
class Vehicle:
    id: str
    type: str
    price_per_hour: int

@dataclass
class Branch:
    name: str
    vehicles: dict[str, Vehicle] = field(default_factory=dict)

@dataclass(frozen=True)
class RentalBooking:
    id: int
    branch: str
    vehicle_id: str
    start: int
    end: int
    amount: int

def surge_when_busy(threshold: float = 0.8, pct: int = 10):
    def price(base: int, hours: int, booked_ratio: float) -> int:
        amount = base * hours
        return amount * (100 + pct) // 100 if booked_ratio >= threshold else amount
    return price

class RentalService:
    def __init__(self, pricing=surge_when_busy()):
        self.branches: dict[str, Branch] = {}
        self.bookings: dict[int, RentalBooking] = {}
        self._pricing, self._ids = pricing, count(1)

    def add_branch(self, name: str) -> None:
        self.branches[name] = Branch(name)

    def add_vehicle(self, branch: str, v: Vehicle) -> None:
        self.branches[branch].vehicles[v.id] = v

    def _busy(self, vehicle_id: str, start: int, end: int) -> bool:
        return any(b.vehicle_id == vehicle_id and b.start < end and start < b.end for b in self.bookings.values())

    def available(self, branch: str, vtype: str, start: int, end: int) -> list[Vehicle]:
        if start >= end:
            raise RentalError("invalid slot")
        vs = [v for v in self.branches[branch].vehicles.values() if v.type == vtype]
        return sorted((v for v in vs if not self._busy(v.id, start, end)), key=lambda v: (v.price_per_hour, v.id))

    def book(self, branch: str, vtype: str, start: int, end: int) -> RentalBooking:
        total = [v for v in self.branches[branch].vehicles.values() if v.type == vtype]
        free = self.available(branch, vtype, start, end)
        if not free:
            raise RentalError("no vehicle available")
        booked_ratio = (len(total) - len(free)) / len(total)
        # cheapest-first selection strategy
        v = free[0]
        booking = RentalBooking(next(self._ids), branch, v.id, start, end,
                                self._pricing(v.price_per_hour, end - start, booked_ratio))
        self.bookings[booking.id] = booking
        return booking

    def cancel(self, booking_id: int) -> None:
        if self.bookings.pop(booking_id, None) is None:
            raise RentalError("unknown booking")

svc = RentalService()
svc.add_branch("koramangala")
for i, price in enumerate([100, 100, 100, 100, 120]):
    svc.add_vehicle("koramangala", Vehicle(f"s{i}", "sedan", price))
bookings = [svc.book("koramangala", "sedan", 10, 12) for _ in range(4)]
assert [b.amount for b in bookings] == [200, 200, 200, 200]
last = svc.book("koramangala", "sedan", 10, 12)     # 4/5 booked → surge
assert last.vehicle_id == "s4" and last.amount == 264
try:
    svc.book("koramangala", "sedan", 11, 13); assert False
except RentalError:
    pass
assert [v.id for v in svc.available("koramangala", "sedan", 12, 14)] == ["s0", "s1", "s2", "s3", "s4"]
svc.cancel(bookings[0].id)
assert svc.book("koramangala", "sedan", 11, 13).vehicle_id == "s0"
```

**Follow-ups:** pick the nearest branch if none free (strategy over branches) · late return fees · vehicle maintenance blocking (a "booking" of type MAINTENANCE) · indexes per vehicle (sorted intervals + bisect) for speed.

This is the hotel problem with different nouns: a vehicle is a room, a rental is a stay, and both reduce to "find a resource of this type with no overlapping interval". If you've done one, reuse the structure and spend the time on what's different — **branches** (availability is per branch, and a cross-branch fallback is a strategy over branches), **one-way rentals** (the vehicle ends up at another branch, so its location changes after the rental), and **maintenance** (model it as a blocking interval, not a special status, so the overlap check handles it for free).


## Problem: Parking lot

**How often asked:** very common · **Builds on:** [SOLID with code](lld-oop.md#solid-with-code), [Design patterns](lld-oop.md#design-patterns)

**Clarify:** floors and spot sizes? vehicle types? pricing rule (per hour, per type)? multiple gates at once? payment? display board?
Assume: spots SMALL/MEDIUM/LARGE on several floors; bike→small, car→medium, truck→large; a vehicle may use a bigger spot if its size is full; hourly price per vehicle type (started hours, min 1); multiple gates (thread-safe).

**Entities**
- `Spot(id, floor, size)` — immutable metadata.
- `Ticket(id, plate, vehicle_type, spot_id, entered_at)` — immutable record.
- `ParkingLot` — **owns** free spots, active tickets, plate → ticket index.
- Pricing strategy — callable `(vehicle_type, seconds) → amount`.

**Invariants**
- A spot is either free (in a free heap) or referenced by exactly one active ticket.
- One active ticket per plate.

**Design decisions**
- Free spots kept in a **min-heap per size** keyed by `(floor, id)` → O(log n) allocation of the lowest-floor spot, no scanning.
- Try the vehicle's own size first, then larger sizes.
- Exit computes the fee **before** releasing anything (a pricing error leaves state intact).
- One lock around park/exit — two gates can't take the same spot.

```python
import heapq
from dataclasses import dataclass
from enum import IntEnum
from itertools import count
from math import ceil
from threading import Lock
from time import monotonic

class Size(IntEnum):
    SMALL = 1
    MEDIUM = 2
    LARGE = 3

VEHICLE_SIZE = {"bike": Size.SMALL, "car": Size.MEDIUM, "truck": Size.LARGE}

@dataclass(frozen=True)
class Spot:
    id: str
    floor: int
    size: Size

@dataclass(frozen=True)
class Ticket:
    id: int
    plate: str
    vehicle_type: str
    spot_id: str
    entered_at: float

class ParkingError(Exception): ...

def hourly_pricing(rate_per_hour: dict[str, int]):
    def price(vehicle_type: str, seconds: float) -> int:
        hours = max(1, ceil(seconds / 3600))
        return hours * rate_per_hour[vehicle_type]
    return price

class ParkingLot:
    def __init__(self, spots: list[Spot], pricing, clock=monotonic):
        self._spots = {s.id: s for s in spots}
        if len(self._spots) != len(spots):
            raise ValueError("duplicate spot id")
        self._free: dict[Size, list] = {size: [] for size in Size}
        for s in spots:
            heapq.heappush(self._free[s.size], (s.floor, s.id))
        self._tickets: dict[int, Ticket] = {}
        self._ticket_by_plate: dict[str, int] = {}
        self._ids = count(1)
        self._pricing, self._clock = pricing, clock
        self._lock = Lock()

    def park(self, plate: str, vehicle_type: str) -> Ticket:
        if vehicle_type not in VEHICLE_SIZE:
            raise ParkingError(f"unknown vehicle type {vehicle_type}")
        if not plate.strip():
            raise ParkingError("plate required")
        need = VEHICLE_SIZE[vehicle_type]
        with self._lock:
            if plate in self._ticket_by_plate:
                raise ParkingError("vehicle already parked")
            for size in Size:                          # smallest fitting size first
                if size >= need and self._free[size]:
                    _, spot_id = heapq.heappop(self._free[size])
                    break
            else:
                raise ParkingError("no spot available")
            ticket = Ticket(next(self._ids), plate, vehicle_type, spot_id, self._clock())
            self._tickets[ticket.id] = ticket
            self._ticket_by_plate[plate] = ticket.id
            return ticket

    def exit(self, ticket_id: int) -> int:
        with self._lock:
            ticket = self._tickets.get(ticket_id)
            if ticket is None:
                raise ParkingError("invalid or already used ticket")
            fee = self._pricing(ticket.vehicle_type, self._clock() - ticket.entered_at)
            # commit only after fee succeeded
            del self._tickets[ticket_id]
            del self._ticket_by_plate[ticket.plate]
            spot = self._spots[ticket.spot_id]
            heapq.heappush(self._free[spot.size], (spot.floor, spot.id))
            return fee

    def free_spots(self, vehicle_type: str) -> int:
        need = VEHICLE_SIZE[vehicle_type]
        with self._lock:
            return sum(len(self._free[s]) for s in Size if s >= need)

now = [0.0]
lot = ParkingLot(
    [Spot("S1", 0, Size.SMALL), Spot("M1", 0, Size.MEDIUM), Spot("M2", 1, Size.MEDIUM), Spot("L1", 0, Size.LARGE)],
    hourly_pricing({"bike": 20, "car": 40, "truck": 100}),
    clock=lambda: now[0],
)
bike = lot.park("KA01", "bike")
assert bike.spot_id == "S1"
assert lot.park("KA02", "bike").spot_id == "M1"          # small full → medium
assert lot.park("KA03", "car").spot_id == "M2"
assert lot.park("KA04", "truck").spot_id == "L1"
try:
    lot.park("KA05", "car"); assert False
except ParkingError:
    pass
try:
    lot.park("KA01", "bike"); assert False               # already inside
except ParkingError:
    pass
now[0] = 3601
assert lot.exit(bike.id) == 40                           # 2 started hours × 20
assert lot.free_spots("bike") == 1
try:
    lot.exit(bike.id); assert False                      # ticket reused
except ParkingError:
    pass
```

**Complexity:** park/exit O(log S); free count O(sizes).

**Follow-ups**
- *Display board per floor?* Observer: the lot publishes `spot_taken/spot_freed(floor, size)`; boards keep counters.
- *Reserved/EV spots?* Add a spot attribute + an allocation strategy that filters; `park()` asks the strategy instead of the heap directly.
- *Payment before exit?* `exit()` returns the fee and moves the ticket to `PAYMENT_PENDING`; a `pay(ticket_id)` call releases the spot. Keep fee calculation separate from payment.
- *Lost ticket?* Look up by plate; charge a max daily fee.
- *Multiple lots / many servers?* Spot state moves to a DB; allocation = `UPDATE spots SET occupied = true WHERE id = (SELECT id ... FOR UPDATE SKIP LOCKED LIMIT 1)`.

#### What usually happens in round two

Parking lot is so common that interviewers rarely stop at the basic version. Expect one of these extensions, and notice that a good first design absorbs each with a small change:
- *"Add EV spots that charge per kWh"* → a new spot attribute and a pricing strategy; `park()` doesn't change.
- *"Monthly pass holders park free"* → a pricing decorator that checks the pass before delegating to the normal tariff.
- *"Two entrances, cars arriving at the same moment"* → the lock around allocation already handles it; say why a lock per spot size would also work and when you'd bother.
- *"Show free spots per floor on a display"* → Observer on spot changes.

If one of these forces you to rewrite `park()`, the first design was too rigid — that's exactly what the extension is testing.


## Problem: Splitwise (expense sharing)

**How often asked:** very common · **Builds on:** [SOLID with code](lld-oop.md#solid-with-code), [Design patterns](lld-oop.md#design-patterns)

**Clarify:** users; expenses paid by one user, split among participants: EQUAL, EXACT, PERCENT; show balances; settle up; simplify debts.

**Entities**
- `SplitStrategy` → `EqualSplit`, `ExactSplit`, `PercentSplit` — each validates input and returns `{user: share}` summing exactly to the amount.
- `Expense(id, paid_by, amount, shares, description)` — append-only log.
- `ExpenseManager` — owns users, expenses and **pairwise net debts** `owes[debtor][creditor]`.

**Invariants**
- Shares sum exactly to the expense amount (integer paise; remainder distributed).
- Between two users only one direction of debt is stored (netted).
- Sum of everyone's net balance is 0.

```python
import heapq
from abc import ABC, abstractmethod
from collections import defaultdict
from dataclasses import dataclass
from itertools import count

class SplitError(Exception): ...

def _spread(total: int, weights: list[int]) -> list[int]:
    """Split total proportionally to weights; leftover paise go to the first users with weight > 0."""
    wsum = sum(weights)
    parts = [total * w // wsum for w in weights]
    eligible = [i for i, w in enumerate(weights) if w > 0]
    for i in eligible[:total - sum(parts)]:
        parts[i] += 1
    return parts

class SplitStrategy(ABC):
    @abstractmethod
    def shares(self, amount: int, users: list[str], values: dict | None) -> dict[str, int]: ...

class EqualSplit(SplitStrategy):
    def shares(self, amount, users, values=None):
        return dict(zip(users, _spread(amount, [1] * len(users))))

class ExactSplit(SplitStrategy):
    def shares(self, amount, users, values):
        if set(values) != set(users) or sum(values.values()) != amount:
            raise SplitError("exact amounts must cover all users and sum to the total")
        if any(v < 0 for v in values.values()):
            raise SplitError("negative share")
        return dict(values)

class PercentSplit(SplitStrategy):
    def shares(self, amount, users, values):
        if set(values) != set(users) or sum(values.values()) != 100:
            raise SplitError("percentages must cover all users and sum to 100")
        if any(v < 0 for v in values.values()):
            raise SplitError("negative percentage")
        return dict(zip(users, _spread(amount, [values[u] for u in users])))

@dataclass(frozen=True)
class Expense:
    id: int
    paid_by: str
    amount: int
    shares: dict
    description: str

class ExpenseManager:
    def __init__(self):
        self._users: set[str] = set()
        self._expenses: list[Expense] = []
        # debtor -> creditor -> amount
        self._owes = defaultdict(lambda: defaultdict(int))
        self._ids = count(1)

    def add_user(self, user: str) -> None:
        self._users.add(user)

    def add_expense(self, paid_by: str, amount: int, users: list[str],
                    strategy: SplitStrategy, values: dict | None = None, description: str = "") -> Expense:
        if amount <= 0:
            raise SplitError("amount must be positive")
        unknown = ({paid_by} | set(users)) - self._users
        if unknown:
            raise SplitError(f"unknown users {sorted(unknown)}")
        if len(set(users)) != len(users) or not users:
            raise SplitError("participants must be unique and non-empty")
        shares = strategy.shares(amount, users, values)        # validates; may raise
        expense = Expense(next(self._ids), paid_by, amount, shares, description)
        for user, share in shares.items():
            if user != paid_by and share:
                self._add_debt(user, paid_by, share)
        self._expenses.append(expense)
        return expense

    def settle(self, debtor: str, creditor: str, amount: int) -> None:
        if amount <= 0 or amount > self._owes[debtor][creditor]:
            raise SplitError("invalid settlement amount")
        self._add_debt(creditor, debtor, amount)               # payment reverses debt

    def _add_debt(self, debtor: str, creditor: str, amount: int) -> None:
        reverse = self._owes[creditor][debtor]
        if reverse >= amount:
            self._owes[creditor][debtor] = reverse - amount
        else:
            self._owes[creditor][debtor] = 0
            self._owes[debtor][creditor] += amount - reverse
        for a, b in ((debtor, creditor), (creditor, debtor)):
            if self._owes[a][b] == 0:
                del self._owes[a][b]

    def balances(self) -> dict[tuple[str, str], int]:
        return {(d, c): amt for d, row in self._owes.items() for c, amt in row.items()}

    def net(self, user: str) -> int:
        """Positive: others owe this user. Negative: this user owes."""
        owed = sum(row.get(user, 0) for row in self._owes.values())
        owes = sum(self._owes[user].values()) if user in self._owes else 0
        return owed - owes

    def simplify(self) -> list[tuple[str, str, int]]:
        """Greedy: biggest debtor pays biggest creditor. At most n-1 payments."""
        nets = {u: self.net(u) for u in self._users}
        creditors = [(-v, u) for u, v in nets.items() if v > 0]
        debtors = [(v, u) for u, v in nets.items() if v < 0]
        heapq.heapify(creditors); heapq.heapify(debtors)
        plan = []
        while creditors and debtors:
            c_amt, c = heapq.heappop(creditors)
            d_amt, d = heapq.heappop(debtors)
            pay = min(-c_amt, -d_amt)
            plan.append((d, c, pay))
            if -c_amt > pay:
                heapq.heappush(creditors, (c_amt + pay, c))
            if -d_amt > pay:
                heapq.heappush(debtors, (d_amt + pay, d))
        return plan

m = ExpenseManager()
for u in "ABCD":
    m.add_user(u)
m.add_expense("A", 300, ["A", "B", "C"], EqualSplit(), description="dinner")
m.add_expense("B", 150, ["A", "B", "C"], EqualSplit(), description="cab")
assert m.balances() == {("B", "A"): 50, ("C", "A"): 100, ("C", "B"): 50}
assert (m.net("A"), m.net("B"), m.net("C")) == (150, 0, -150)
assert m.simplify() == [("C", "A", 150)]
m.add_expense("D", 1001, ["D", "A"], PercentSplit(), {"D": 50, "A": 50})
# D's share got the extra paisa (501)
assert m.balances()[("A", "D")] == 500
try:
    m.add_expense("A", 100, ["A", "B"], ExactSplit(), {"A": 30, "B": 30}); assert False
except SplitError:
    pass
try:
    m.add_expense("A", 100, ["A", "B"], PercentSplit(), {"A": 150, "B": -50}); assert False
except SplitError:
    pass
assert _spread(10000, [1, 1, 1]) == [3334, 3333, 3333]
assert _spread(101, [0, 1, 1]) == [0, 51, 50]          # 0-weight user never gets a leftover paisa
m.settle("C", "A", 100)
assert ("C", "A") not in m.balances()
assert sum(m.net(u) for u in "ABCD") == 0
```

**Follow-ups**
- *New split type (shares/ratios)?* New strategy (`ShareSplit` using `_spread` with weights) — `add_expense` unchanged.
- *Groups?* `Group(id, members)`; expenses tagged with a group; balances computed per group or globally.
- *Edit/delete an expense?* Apply the reverse shares (negate), then the new one; keep the original in the log (audit).
- *Is greedy simplification optimal?* It gives ≤ n−1 transactions; the true minimum is NP-hard (subset-sum), greedy is the accepted answer.

#### Why keep net balances, and not just the expense log?

You could recompute everyone's balances from the expense log on every request, and for a small group that's fine. Keeping `owes[debtor][creditor]` updated as each expense arrives makes "how much do I owe?" O(1), and it's what lets "simplify debts" work on a small summary instead of the whole history. The log is still kept — it's the audit trail, and it's how you rebuild balances if a bug corrupts them.

The bug interviewers most often catch here is money in floats: ₹100 split three ways must be 3334 + 3333 + 3333 paise, with the leftover paise assigned deterministically, so the shares always add up to exactly the amount.


## Problem: Elevator system

**How often asked:** very common · **Builds on:** [SOLID with code](lld-oop.md#solid-with-code), [Design patterns](lld-oop.md#design-patterns)

**Clarify:** N elevators, F floors; hall calls (up/down buttons on a floor) and car calls (buttons inside); goal: low wait time; capacity/emergency out of scope initially.

**Entities**
- `Elevator(id, floor, direction, stops)` — moves itself with **LOOK**: keep going in the current direction while there are stops ahead, then reverse.
- `Controller` — receives hall calls, **dispatches** to an elevator via a strategy, advances time with `step()`.
- `DispatchStrategy` — scores elevators for a hall call.

**Key decision:** separate **dispatch** (which elevator) from **movement** (in what order an elevator serves its stops). They change for different reasons. `step()` advances one floor per tick → deterministic, testable without threads.

```python
from enum import Enum

class Direction(Enum):
    UP = 1
    DOWN = -1
    IDLE = 0

class Elevator:
    def __init__(self, eid: int, floor: int = 0):
        self.id, self.floor, self.direction = eid, floor, Direction.IDLE
        self.stops: set[int] = set()
        self.served: list[int] = []                 # log of floors where doors opened

    def add_stop(self, floor: int) -> None:
        if floor == self.floor and self.direction is Direction.IDLE:
            self.served.append(floor)               # already here: open doors
        else:
            self.stops.add(floor)

    def step(self) -> None:
        if not self.stops:
            self.direction = Direction.IDLE
            return
        if self.direction is Direction.IDLE:        # head toward the nearest stop
            nearest = min(self.stops, key=lambda f: (abs(f - self.floor), f))
            self.direction = Direction.UP if nearest > self.floor else Direction.DOWN
        ahead = [f for f in self.stops if (f - self.floor) * self.direction.value > 0]
        if not ahead:                               # LOOK: reverse when nothing ahead
            self.direction = Direction.DOWN if self.direction is Direction.UP else Direction.UP
        self.floor += self.direction.value
        if self.floor in self.stops:
            self.stops.remove(self.floor)
            self.served.append(self.floor)
            if not self.stops:
                self.direction = Direction.IDLE

def nearest_suitable(elevators: list[Elevator], floor: int, direction: Direction, floors: int) -> Elevator:
    def cost(e: Elevator) -> tuple:
        distance = abs(e.floor - floor)
        if e.direction is Direction.IDLE:
            return (distance, e.id)
        moving_toward = (floor - e.floor) * e.direction.value >= 0
        if moving_toward and e.direction is direction:
            return (distance, e.id)                 # can pick up on the way
        # It must finish its current run first: in the worst case it goes to the
        # far end and comes back, so add a penalty of up to two full building heights.
        return (distance + 2 * floors, e.id)
    return min(elevators, key=cost)

class Controller:
    def __init__(self, n: int, floors: int, strategy=nearest_suitable):
        self.floors = floors
        self.elevators = [Elevator(i) for i in range(n)]
        self.strategy = strategy

    def _check(self, floor):
        if not 0 <= floor < self.floors:
            raise ValueError("invalid floor")

    def hall_call(self, floor: int, direction: Direction) -> int:
        self._check(floor)
        e = self.strategy(self.elevators, floor, direction, self.floors)
        e.add_stop(floor)
        return e.id

    def car_call(self, elevator_id: int, floor: int) -> None:
        self._check(floor)
        self.elevators[elevator_id].add_stop(floor)

    def step(self, ticks: int = 1) -> None:
        for _ in range(ticks):
            for e in self.elevators:
                e.step()

ctl = Controller(n=2, floors=20)
ctl.elevators[1].floor = 10
assert ctl.hall_call(8, Direction.DOWN) == 1          # elevator 1 is closer
assert ctl.hall_call(2, Direction.UP) == 0
ctl.step(2)
assert ctl.elevators[0].served == [2] and ctl.elevators[1].served == [8]
ctl.car_call(0, 7); ctl.car_call(0, 0)               # inside elevator 0 at floor 2
ctl.step(20)
# nearest first (0 is 2 away, 7 is 5 away)
assert ctl.elevators[0].served == [2, 0, 7]

e = Elevator(9, floor=5)
for f in (7, 2, 9):
    e.add_stop(f)
for _ in range(15):
    e.step()
# LOOK: finish going up, then come down
assert e.served == [7, 9, 2]
```

**Follow-ups**
- *Capacity/weight?* Elevator tracks load; dispatch skips full elevators.
- *Peak hours?* Swap strategies: zoning (elevators 0–1 serve floors 0–10), or send idle elevators to the lobby in the morning.
- *Emergency / maintenance?* State per elevator (`MAINTENANCE` excluded from dispatch; `EMERGENCY` clears stops and goes to ground) — State pattern if behavior diverges a lot.
- *Real system threads?* One thread per elevator calling `step()` on a timer + a lock around `stops`; or an event loop. Keep the logic testable as above.

#### How real buildings do it differently

Modern high-rise elevators often use **destination dispatch**: instead of pressing up/down, you enter your destination floor on a keypad in the lobby, and the system tells you which car to take. Because the controller knows destinations before passengers board, it can group people going to nearby floors into the same car, cutting stops per trip. If an interviewer asks how you'd improve throughput at peak hours, this is a great answer — and it maps neatly onto the design here: it's just a different `DispatchStrategy` that receives (origin, destination) instead of (floor, direction).


## Problem: Rate limiter

**How often asked:** very common · **Builds on:** [SOLID with code](lld-oop.md#solid-with-code), [Design patterns](lld-oop.md#design-patterns)

**Clarify:** limit per user/API key/IP? which algorithm, or pluggable? single process or many servers? what to return when limited?

**Entities**
- `RateLimitStrategy` (interface) → `TokenBucket`, `SlidingWindowLog`, `FixedWindowCounter`
- `RateLimiter` — keeps one strategy instance per client key, created by a factory (per-plan limits)
- Clock injected

**Algorithms** (tradeoffs in the [HLD guide](reliability-security-ops.md#rate-limiting))
- Token bucket: refill `elapsed × rate` tokens (capped), take one per request. Allows bursts up to capacity.
- Sliding window log: deque of timestamps; drop those older than the window; allow if fewer than the limit.
- Fixed window: counter per window index `int(now // window)`; simplest; allows 2× bursts at edges.

```python
from abc import ABC, abstractmethod
from collections import deque
from threading import Lock
from time import monotonic

class RateLimitStrategy(ABC):
    @abstractmethod
    def allow(self, now: float) -> bool: ...

class TokenBucket(RateLimitStrategy):
    def __init__(self, capacity: int, refill_per_sec: float):
        if capacity <= 0 or refill_per_sec <= 0:
            raise ValueError("capacity and rate must be positive")
        self._cap, self._rate = capacity, refill_per_sec
        self._tokens, self._last = float(capacity), None

    def allow(self, now):
        if self._last is not None:
            self._tokens = min(self._cap, self._tokens + (now - self._last) * self._rate)
        self._last = now
        if self._tokens >= 1:
            self._tokens -= 1
            return True
        return False

class SlidingWindowLog(RateLimitStrategy):
    def __init__(self, limit: int, window_sec: float):
        self._limit, self._window = limit, window_sec
        self._hits = deque()

    def allow(self, now):
        while self._hits and self._hits[0] <= now - self._window:
            self._hits.popleft()
        if len(self._hits) < self._limit:
            self._hits.append(now)
            return True
        return False

class FixedWindowCounter(RateLimitStrategy):
    def __init__(self, limit: int, window_sec: float):
        self._limit, self._window = limit, window_sec
        self._window_id, self._count = None, 0

    def allow(self, now):
        window_id = int(now // self._window)
        if window_id != self._window_id:
            self._window_id, self._count = window_id, 0
        if self._count < self._limit:
            self._count += 1
            return True
        return False

class RateLimiter:
    """One strategy instance per client; the factory decides the rule (e.g. per plan)."""

    def __init__(self, strategy_factory, clock=monotonic):
        self._factory, self._clock = strategy_factory, clock
        self._limiters: dict[str, RateLimitStrategy] = {}
        self._lock = Lock()   # one lock: simple and correct; see follow-ups for scaling

    def allow(self, client_id: str) -> bool:
        with self._lock:
            limiter = self._limiters.get(client_id)
            if limiter is None:
                limiter = self._limiters[client_id] = self._factory(client_id)
            return limiter.allow(self._clock())

now = [0.0]
plans = {"free": lambda: TokenBucket(2, 1), "pro": lambda: SlidingWindowLog(3, 10)}
user_plan = {"alice": "free", "bob": "pro"}
rl = RateLimiter(lambda cid: plans[user_plan[cid]](), clock=lambda: now[0])

assert [rl.allow("alice") for _ in range(3)] == [True, True, False]   # burst of 2
now[0] = 1.0
assert rl.allow("alice") and not rl.allow("alice")                   # 1 token refilled
assert [rl.allow("bob") for _ in range(4)] == [True, True, True, False]
now[0] = 11.0
assert rl.allow("bob")                                               # old hits slid out

fw = FixedWindowCounter(2, 60)
assert [fw.allow(t) for t in (0, 1, 2, 60)] == [True, True, False, True]
```

**Follow-ups**
- *One lock for all clients is a bottleneck?* Lock per client (strategy holds its own lock) or lock striping (N locks, `hash(client) % N`). The dict creation needs its own small lock or `setdefault`.
- *Memory grows with clients?* Evict idle clients (LRU of limiters, or a TTL sweep).
- *Many servers?* Move state to Redis with a Lua script ([Rate limiter (distributed)](hld-problems.md#problem-rate-limiter-distributed)).
- *Add a new algorithm?* New `RateLimitStrategy` subclass; nothing else changes.

#### In libraries you'll actually use

Guava's `RateLimiter` (Java) implements a smoothed token bucket — it spaces permits evenly rather than allowing the whole burst at once, with an optional warm-up period for services that need time to get "hot". It's a useful reference when an interviewer asks how token bucket behaves at the edges. For limits shared across many servers, the in-process version here becomes the Redis-based design in [the HLD rate limiter chapter](hld-problems.md#problem-rate-limiter-distributed).


## Problem: Shopping cart + coupons

**How often asked:** common · **Builds on:** [SOLID with code](lld-oop.md#solid-with-code), [Design patterns](lld-oop.md#design-patterns)

**Entities:** `Product(sku, price, category)` · `Inventory(sku → qty)` · `Cart(user, lines)` · `Coupon` (Strategy) · `CheckoutService`.

**Coupon types (each a strategy with `is_applicable(cart)` + `discount(cart)`):** percent off with a max cap · flat off above a minimum cart value · buy X get Y free on a SKU · category-specific percent.

**Rules:** one coupon per order (or stackable rules — clarify); discount never exceeds the subtotal; checkout reserves stock **all-or-nothing**.

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

@dataclass(frozen=True)
class Product:
    sku: str
    price: int
    category: str

@dataclass
class Cart:
    lines: dict[str, int] = field(default_factory=dict)       # sku -> qty

class Coupon(ABC):
    @abstractmethod
    def discount(self, cart: Cart, catalog: dict[str, Product]) -> int:
        """0 if not applicable."""

def subtotal(cart, catalog):
    return sum(catalog[s].price * q for s, q in cart.lines.items())

class PercentOff(Coupon):
    def __init__(self, pct: int, cap: int):
        self.pct, self.cap = pct, cap
    def discount(self, cart, catalog):
        return min(self.cap, subtotal(cart, catalog) * self.pct // 100)

class FlatOffAbove(Coupon):
    def __init__(self, off: int, minimum: int):
        self.off, self.minimum = off, minimum
    def discount(self, cart, catalog):
        return self.off if subtotal(cart, catalog) >= self.minimum else 0

class BuyXGetY(Coupon):
    def __init__(self, sku: str, x: int, y: int):
        self.sku, self.x, self.y = sku, x, y
    def discount(self, cart, catalog):
        qty = cart.lines.get(self.sku, 0)
        free = (qty // (self.x + self.y)) * self.y
        return free * catalog[self.sku].price if self.sku in catalog else 0

class CategoryPercent(Coupon):
    def __init__(self, category: str, pct: int):
        self.category, self.pct = category, pct
    def discount(self, cart, catalog):
        eligible = sum(catalog[s].price * q for s, q in cart.lines.items()
                       if catalog[s].category == self.category)
        return eligible * self.pct // 100

class OutOfStock(Exception): ...

class CheckoutService:
    def __init__(self, catalog: dict[str, Product], stock: dict[str, int], coupons: dict[str, Coupon]):
        self.catalog, self.stock, self.coupons = catalog, stock, coupons

    def checkout(self, cart: Cart, code: str | None = None) -> int:
        short = [s for s, q in cart.lines.items() if self.stock.get(s, 0) < q]
        if short:
            raise OutOfStock(short)                     # validate everything first
        total = subtotal(cart, self.catalog)
        if code is not None:
            coupon = self.coupons.get(code)
            if coupon is None:
                raise ValueError("invalid coupon")
            total -= min(total, coupon.discount(cart, self.catalog))
        for s, q in cart.lines.items():                 # then mutate
            self.stock[s] -= q
        return total

catalog = {"tee": Product("tee", 50000, "apparel"), "mug": Product("mug", 20000, "home")}
svc = CheckoutService(catalog, {"tee": 5, "mug": 1}, {
    "SAVE10": PercentOff(10, cap=5000),
    "FLAT100": FlatOffAbove(10000, minimum=100000),
    "TEE2+1": BuyXGetY("tee", 2, 1),
    "HOME20": CategoryPercent("home", 20),
})
cart = Cart({"tee": 3, "mug": 1})                       # subtotal 170000
assert svc.checkout(Cart(dict(cart.lines)), "SAVE10") == 165000   # 10% capped at 5000
# below minimum -> no discount
assert svc.checkout(Cart({"tee": 1}), "FLAT100") == 50000
try:
    svc.checkout(cart, "TEE2+1"); assert False                    # mug already sold out
except OutOfStock:
    pass
assert svc.checkout(Cart({"tee": 1}), "HOME20") == 50000          # no home items
```

**Follow-ups:** coupon usage limits per user (a redemption table + check) · expiry dates (a `valid_until` check in a base class or decorator) · "best coupon automatically" (evaluate all, pick max) · stock races (a lock around check+decrement, or `UPDATE ... WHERE qty >= n` in a DB).

#### Getting the money right

Order of operations is where cart designs go wrong. Compute the subtotal from current prices (not prices saved when the item was added), apply the coupon, clamp the discount to the subtotal, **then** reserve stock — and if any line can't be reserved, release what was reserved and change nothing. Recording the price and discount on the order at checkout matters later: refunds must use what the customer actually paid, not today's price.

If stacking is allowed, the order coupons apply in changes the result (10% off then ₹100 off ≠ ₹100 off then 10% off), so define it explicitly — usually percentage discounts first, flat discounts after, each capped.


## Problem: Vending machine

**How often asked:** very common · **Builds on:** [Modeling techniques that come up in every problem](lld-oop.md#modeling-techniques-that-come-up-in-every-problem), [Design patterns](lld-oop.md#design-patterns)

**Clarify:** products in slots with price and stock; accepts coins of fixed denominations; returns change with the coins it has; cancel refunds; out-of-stock and cannot-make-change cases; admin restock.

**Design:** **State pattern** — `Idle` and `HasMoney` (the "dispensing" step is atomic inside `select`). Each state object decides what `insert`, `select`, `cancel` mean.

**Key decisions**
- On `select`: validate product, stock, enough money, **and that change can be made** → only then deduct stock, coins, and return. Failure leaves everything unchanged.
- Change-making with **limited** coins: greedy can fail (change 6 with coins {5×1, 2×3, 1×0}: greedy takes 5 then fails; 2+2+2 works). Use a small bounded-coin DP that minimizes coin count.
- Inserted coins join the machine's coin pool before computing change (they can be returned as change).

```python
from abc import ABC
from collections import Counter
from dataclasses import dataclass

class VendingError(Exception): ...

@dataclass
class Slot:
    product: str
    price: int
    stock: int

def make_change(amount: int, coins: Counter) -> Counter | None:
    """Fewest coins summing to amount using limited coin counts; None if impossible."""
    best: dict[int, Counter] = {0: Counter()}
    for coin, n in sorted(coins.items()):
        # each physical coin used at most once
        for _ in range(n):
            nxt = dict(best)
            for total, combo in best.items():
                t = total + coin
                if t <= amount:
                    cand = combo + Counter({coin: 1})
                    if t not in nxt or sum(cand.values()) < sum(nxt[t].values()):
                        nxt[t] = cand
            best = nxt
    return best.get(amount)

class State(ABC):
    def insert(self, vm, coin): raise VendingError("invalid action")
    def select(self, vm, code): raise VendingError("insert money first")
    def cancel(self, vm): raise VendingError("nothing to cancel")

class Idle(State):
    def insert(self, vm, coin):
        vm._accept(coin)
        vm.state = HasMoney()

class HasMoney(State):
    def insert(self, vm, coin):
        vm._accept(coin)

    def select(self, vm, code):
        slot = vm.slots.get(code)
        if slot is None:
            raise VendingError("unknown product")
        if slot.stock == 0:
            raise VendingError("out of stock")
        paid = sum(c * n for c, n in vm.inserted.items())
        if paid < slot.price:
            raise VendingError(f"insert {slot.price - paid} more")
        pool = vm.coins + vm.inserted
        change = make_change(paid - slot.price, pool)
        if change is None:
            raise VendingError("cannot make change; cancel or use exact amount")
        # commit only after every check passed
        slot.stock -= 1
        vm.coins = pool - change
        vm.inserted = Counter()
        vm.state = Idle()
        return slot.product, change

    def cancel(self, vm):
        refund, vm.inserted = vm.inserted, Counter()
        vm.state = Idle()
        return refund

class VendingMachine:
    ACCEPTED = {1, 2, 5, 10, 20}

    def __init__(self, slots: dict[str, Slot], coins: dict[int, int]):
        self.slots, self.coins = slots, Counter(coins)
        self.inserted, self.state = Counter(), Idle()

    def _accept(self, coin):
        if coin not in self.ACCEPTED:
            raise VendingError("coin rejected")
        self.inserted[coin] += 1

    def insert(self, coin: int): self.state.insert(self, coin)
    def select(self, code: str): return self.state.select(self, code)
    def cancel(self): return self.state.cancel(self)

    def restock(self, code: str, qty: int):
        if not isinstance(self.state, Idle):
            raise VendingError("transaction in progress")
        self.slots[code].stock += qty

vm = VendingMachine({"A1": Slot("chips", 14, 2), "B1": Slot("soda", 25, 0)}, {5: 1, 2: 3})
try:
    vm.select("A1"); assert False                    # no money yet
except VendingError:
    pass
vm.insert(10); vm.insert(10)
product, change = vm.select("A1")
assert product == "chips" and change == Counter({2: 3})   # greedy (5 + ?) would fail
assert vm.slots["A1"].stock == 1 and vm.coins == Counter({10: 2, 5: 1})
vm.insert(20); vm.insert(5)
try:
    vm.select("B1"); assert False                    # out of stock, money kept
except VendingError:
    pass
assert vm.cancel() == Counter({20: 1, 5: 1}) and isinstance(vm.state, Idle)
vm.insert(20)
try:
    # change 6 impossible now (only 10s and 5s)
    vm.select("A1"); assert False
except VendingError as e:
    assert "change" in str(e)
assert vm.slots["A1"].stock == 1                      # unchanged
```

**Follow-ups**
- *Card/UPI payment?* `PaymentMethod` strategy; the cash path keeps change logic, card path skips it.
- *Maintenance mode?* A `Maintenance` state that only accepts `restock`/`collect_cash`.
- *Multiple items in one transaction?* Keep a running balance; `select` repeatedly; change at the end.

#### Why the State pattern here, and not an `if state ==` table?

For the order lifecycle in other problems, an enum plus a transition table is enough: the *allowed transitions* differ by state, but the *behaviour* of each action doesn't. A vending machine is different — what `insert`, `select` and `cancel` **do** changes completely by state (in `Idle`, `select` is an error; in `HasMoney`, it runs the whole dispense logic). Putting that in one class means every method grows an `if state == …` ladder, and adding a `Maintenance` state means editing all of them. State objects keep each state's behaviour together and make new states additive. Saying *why* you chose the pattern is worth more than using it.


## Problem: Text editor with undo and redo

**How often asked:** common · **Builds on:** [Behavioral](lld-oop.md#behavioral)

"Add undo" is a follow-up in many problems (chess, drawing apps, spreadsheets), and the text editor is the cleanest place to practise it. There are two standard answers, and knowing when to use which is the point.

**Command:** every edit is an object that knows how to **do** and **undo** itself. Two stacks: undo and redo. A new edit clears the redo stack (you can't redo into a different future).

**Memento:** before each edit, save a snapshot of the state; undo restores the previous snapshot. Simpler, but each snapshot is a full copy.

```python
from abc import ABC, abstractmethod

class Editor:
    def __init__(self):
        self.text = ""

class Command(ABC):
    @abstractmethod
    def execute(self, ed: Editor) -> None: ...
    @abstractmethod
    def undo(self, ed: Editor) -> None: ...
    def merge(self, other: "Command") -> bool:
        return False                           # most commands don't combine

class Insert(Command):
    def __init__(self, pos: int, s: str):
        self.pos, self.s = pos, s

    def execute(self, ed):
        ed.text = ed.text[:self.pos] + self.s + ed.text[self.pos:]

    def undo(self, ed):
        ed.text = ed.text[:self.pos] + ed.text[self.pos + len(self.s):]

    def merge(self, other):
        """Typing 'h' then 'i' should undo as one step."""
        if isinstance(other, Insert) and other.pos == self.pos + len(self.s) and " " not in other.s:
            self.s += other.s
            return True
        return False

class Delete(Command):
    def __init__(self, pos: int, n: int):
        self.pos, self.n, self.removed = pos, n, ""

    def execute(self, ed):
        self.removed = ed.text[self.pos:self.pos + self.n]   # remember what to put back
        ed.text = ed.text[:self.pos] + ed.text[self.pos + self.n:]

    def undo(self, ed):
        ed.text = ed.text[:self.pos] + self.removed + ed.text[self.pos:]

class History:
    def __init__(self, ed: Editor):
        self.ed, self.undo_stack, self.redo_stack = ed, [], []

    def run(self, cmd: Command) -> None:
        cmd.execute(self.ed)
        self.redo_stack.clear()
        if not (self.undo_stack and self.undo_stack[-1].merge(cmd)):
            self.undo_stack.append(cmd)

    def undo(self) -> None:
        if self.undo_stack:
            cmd = self.undo_stack.pop()
            cmd.undo(self.ed)
            self.redo_stack.append(cmd)

    def redo(self) -> None:
        if self.redo_stack:
            cmd = self.redo_stack.pop()
            cmd.execute(self.ed)
            self.undo_stack.append(cmd)

ed = Editor()
h = History(ed)
for i, ch in enumerate("hello"):
    h.run(Insert(i, ch))                       # typed one key at a time
h.run(Insert(5, " world"))
# "hello" merged into one step
assert ed.text == "hello world" and len(h.undo_stack) == 2
h.run(Delete(0, 6))
assert ed.text == "world"
h.undo()
assert ed.text == "hello world"
h.undo()
assert ed.text == "hello"
h.redo()
assert ed.text == "hello world"
h.run(Insert(0, ">"))                          # a new edit…
h.redo()                                       # …means nothing left to redo
assert ed.text == ">hello world" and not h.redo_stack

class Snapshots:
    """Memento version: store copies of the state."""
    def __init__(self, ed: Editor):
        self.ed, self.past = ed, []

    def edit(self, change) -> None:
        # the memento: an opaque copy of the state
        self.past.append(self.ed.text)
        change(self.ed)

    def undo(self) -> None:
        if self.past:
            self.ed.text = self.past.pop()

ed2 = Editor()
snap = Snapshots(ed2)
snap.edit(lambda e: setattr(e, "text", "draft"))
snap.edit(lambda e: setattr(e, "text", e.text.upper()))
snap.undo()
assert ed2.text == "draft"
```

**Which one?**
- **Command** stores only the change, so it's cheap for big documents, and it doubles as an operation log (collaboration, autosave, macros). The cost is that every operation must have a correct inverse — easy for insert/delete, hard for "apply a filter to an image".
- **Memento** works for any change without writing inverses, but memory grows with document size × history length. Real apps often combine them: commands for each edit, plus an occasional snapshot so they don't replay thousands of commands.
- In both, the **redo stack is cleared by a new edit** — interviewers check this.


## Problem: ATM

**How often asked:** common · **Builds on:** [Modeling techniques that come up in every problem](lld-oop.md#modeling-techniques-that-come-up-in-every-problem), [Design patterns](lld-oop.md#design-patterns)

**Design:** **State pattern** for the session (`Idle → CardInserted → Authenticated`) and **Chain of Responsibility** (or a simple greedy plan) for the cash dispenser.

**Key decisions**
- Plan the notes **before** debiting the account; then debit; then dispense (commit the plan). If the plan fails, nothing changes.
- With denominations where each is a multiple of the next smaller one (2000, 500, 100), greedy with limited note counts finds a solution whenever one exists. For arbitrary denominations use DP.
- 3 wrong PINs → retain the card.

```python
from abc import ABC

class ATMError(Exception): ...

class Bank:
    def __init__(self):
        self._accounts = {}           # card -> [pin, balance]

    def open(self, card, pin, balance):
        self._accounts[card] = [pin, balance]

    def verify(self, card, pin) -> bool:
        return card in self._accounts and self._accounts[card][0] == pin

    def debit(self, card, amount):
        acct = self._accounts[card]
        if acct[1] < amount:
            raise ATMError("insufficient balance")
        acct[1] -= amount

    def balance(self, card):
        return self._accounts[card][1]

class CashDispenser:
    def __init__(self, notes: dict[int, int]):      # denomination -> count
        self.notes = dict(notes)

    def plan(self, amount: int) -> dict[int, int]:
        plan, left = {}, amount
        for d in sorted(self.notes, reverse=True):
            use = min(left // d, self.notes[d])
            if use:
                plan[d], left = use, left - use * d
        if left:
            raise ATMError("cannot dispense this amount")
        return plan

    def commit(self, plan):
        for d, n in plan.items():
            self.notes[d] -= n

class State(ABC):
    def insert_card(self, atm, card): raise ATMError("invalid action")
    def enter_pin(self, atm, pin): raise ATMError("invalid action")
    def withdraw(self, atm, amount): raise ATMError("invalid action")
    def eject(self, atm): raise ATMError("invalid action")

class Idle(State):
    def insert_card(self, atm, card):
        atm.card, atm.attempts, atm.state = card, 0, CardInserted()

class CardInserted(State):
    def enter_pin(self, atm, pin):
        if atm.bank.verify(atm.card, pin):
            atm.state = Authenticated()
            return
        atm.attempts += 1
        if atm.attempts >= 3:
            atm.retained.append(atm.card)
            atm.card, atm.state = None, Idle()
            raise ATMError("card retained")
        raise ATMError("wrong pin")

    def eject(self, atm):
        atm.card, atm.state = None, Idle()

class Authenticated(State):
    def withdraw(self, atm, amount):
        if amount <= 0:
            raise ATMError("invalid amount")
        plan = atm.dispenser.plan(amount)        # 1. can we dispense?
        # 2. debit (may fail; nothing changed yet)
        atm.bank.debit(atm.card, amount)
        atm.dispenser.commit(plan)               # 3. dispense
        return plan

    def eject(self, atm):
        atm.card, atm.state = None, Idle()

class ATM:
    def __init__(self, bank, dispenser):
        self.bank, self.dispenser = bank, dispenser
        self.state, self.card, self.attempts, self.retained = Idle(), None, 0, []

    def insert_card(self, card): self.state.insert_card(self, card)
    def enter_pin(self, pin): self.state.enter_pin(self, pin)
    def withdraw(self, amount): return self.state.withdraw(self, amount)
    def eject(self): self.state.eject(self)

bank = Bank(); bank.open("c1", "1234", 10000)
atm = ATM(bank, CashDispenser({2000: 2, 500: 4, 100: 10}))
atm.insert_card("c1")
try:
    atm.withdraw(500); assert False        # not authenticated yet
except ATMError:
    pass
atm.enter_pin("1234")
assert atm.withdraw(4700) == {2000: 2, 500: 1, 100: 2}
try:
    atm.withdraw(130); assert False         # not a multiple of 100
except ATMError:
    pass
assert bank.balance("c1") == 5300
atm.eject()
atm.insert_card("c1")
for _ in range(2):
    try:
        atm.enter_pin("0000")
    except ATMError:
        pass
try:
    atm.enter_pin("0000"); assert False
except ATMError as e:
    assert str(e) == "card retained" and isinstance(atm.state, Idle)
```

**Follow-ups:** debit succeeded but the dispenser jammed → reverse the debit (compensation) and log for reconciliation · deposits · mini statement · concurrent use of the same account from two ATMs → the bank's debit must be atomic (DB conditional update).

#### The order of operations is the design

Debit-then-dispense and dispense-then-debit both fail badly: one can take money without giving cash, the other can give cash without taking money. The safe sequence is **plan the notes → debit → dispense**, with a compensating credit if the dispenser fails after the debit. Real ATMs also keep a journal of every step on local storage, so after a power cut the machine and the bank can reconcile exactly what happened — the same idea as a write-ahead log.

State pattern earns its place here because each session state really does behave differently: in `Idle`, entering a PIN is meaningless; in `CardInserted`, a withdrawal isn't allowed yet.


## Problem: Food ordering (Zomato / Swiggy)

**How often asked:** very common · **Builds on:** [Modeling techniques that come up in every problem](lld-oop.md#modeling-techniques-that-come-up-in-every-problem), [Design patterns](lld-oop.md#design-patterns)

**Clarify:** users browse restaurants and menus, add to cart (one restaurant per cart), place order, restaurant accepts, rider assigned, status updates, cancellation rules. Out of scope: payments, search ranking, real maps.

**Entities**
- `MenuItem(id, name, price)` · `Restaurant(id, location, menu, available_items, is_open)`
- `Cart` per user — `restaurant_id` + `{item_id: qty}`
- `Order(id, user, restaurant, items, total, status, rider)` · `OrderStatus` enum with allowed transitions
- `Rider(id, location, busy)` · `RiderAssignmentStrategy` (nearest available)
- `FoodDeliveryService` — orchestrates; publishes status events to listeners (Observer)

**Invariants**
- A cart holds items from exactly one restaurant.
- Order status only moves along allowed transitions.
- A rider has at most one active order.

```python
from dataclasses import dataclass, field
from enum import Enum, auto
from itertools import count
from math import dist

class OrderStatus(Enum):
    PLACED = auto()
    ACCEPTED = auto()
    PREPARING = auto()
    PICKED_UP = auto()
    DELIVERED = auto()
    CANCELLED = auto()

S = OrderStatus
ALLOWED = {
    S.PLACED: {S.ACCEPTED, S.CANCELLED},
    S.ACCEPTED: {S.PREPARING, S.CANCELLED},
    S.PREPARING: {S.PICKED_UP},
    S.PICKED_UP: {S.DELIVERED},
    S.DELIVERED: set(),
    S.CANCELLED: set(),
}

class OrderError(Exception): ...

@dataclass(frozen=True)
class MenuItem:
    id: str
    name: str
    price: int

@dataclass
class Restaurant:
    id: str
    location: tuple[float, float]
    menu: dict[str, MenuItem]
    available: set[str] = field(default_factory=set)
    is_open: bool = True

@dataclass
class Rider:
    id: str
    location: tuple[float, float]
    order_id: int | None = None

@dataclass
class Cart:
    restaurant_id: str
    items: dict[str, int] = field(default_factory=dict)

@dataclass
class Order:
    id: int
    user_id: str
    restaurant_id: str
    items: dict[str, int]
    total: int
    status: OrderStatus = S.PLACED
    rider_id: str | None = None

def nearest_available(riders, location):
    free = [r for r in riders if r.order_id is None]
    return min(free, key=lambda r: dist(r.location, location), default=None)

class FoodDeliveryService:
    def __init__(self, assign_rider=nearest_available):
        self._restaurants: dict[str, Restaurant] = {}
        self._riders: dict[str, Rider] = {}
        self._orders: dict[int, Order] = {}
        self._carts: dict[str, Cart] = {}
        self._assign = assign_rider
        self._ids = count(1)
        self._listeners = []

    def add_restaurant(self, r: Restaurant): self._restaurants[r.id] = r
    def add_rider(self, r: Rider): self._riders[r.id] = r
    def subscribe(self, listener): self._listeners.append(listener)

    def add_to_cart(self, user_id: str, restaurant_id: str, item_id: str, qty: int = 1):
        rest = self._restaurants.get(restaurant_id)
        if rest is None or not rest.is_open:
            raise OrderError("restaurant unavailable")
        if item_id not in rest.menu or item_id not in rest.available:
            raise OrderError("item unavailable")
        if qty <= 0:
            raise OrderError("qty must be positive")
        cart = self._carts.get(user_id)
        if cart and cart.restaurant_id != restaurant_id:
            raise OrderError("cart has items from another restaurant")
        cart = self._carts.setdefault(user_id, Cart(restaurant_id))
        cart.items[item_id] = cart.items.get(item_id, 0) + qty

    def place_order(self, user_id: str) -> Order:
        cart = self._carts.get(user_id)
        if not cart or not cart.items:
            raise OrderError("cart is empty")
        rest = self._restaurants[cart.restaurant_id]
        if not rest.is_open or any(i not in rest.available for i in cart.items):
            # cart kept for the user to fix
            raise OrderError("some items are no longer available")
        total = sum(rest.menu[i].price * q for i, q in cart.items.items())
        order = Order(next(self._ids), user_id, rest.id, dict(cart.items), total)
        self._orders[order.id] = order
        del self._carts[user_id]
        self._publish(order, None)
        return order

    def update_status(self, order_id: int, new: OrderStatus) -> None:
        order = self._orders[order_id]
        if new not in ALLOWED[order.status]:
            raise OrderError(f"{order.status.name} -> {new.name} not allowed")
        if new is S.ACCEPTED:                          # assign before changing state
            rider = self._assign(self._riders.values(),
                                 self._restaurants[order.restaurant_id].location)
            if rider is None:
                raise OrderError("no rider available")
            rider.order_id, order.rider_id = order.id, rider.id
        if new in (S.DELIVERED, S.CANCELLED) and order.rider_id:
            self._riders[order.rider_id].order_id = None
        old, order.status = order.status, new
        self._publish(order, old)

    def _publish(self, order, old):
        for listener in self._listeners:
            listener(order, old)

svc = FoodDeliveryService()
svc.add_restaurant(Restaurant("r1", (0, 0), {"m1": MenuItem("m1", "Dosa", 12000),
                                             "m2": MenuItem("m2", "Idli", 6000)}, {"m1", "m2"}))
svc.add_restaurant(Restaurant("r2", (5, 5), {"p": MenuItem("p", "Pizza", 30000)}, {"p"}))
svc.add_rider(Rider("near", (1, 1))); svc.add_rider(Rider("far", (9, 9)))
log = []
svc.subscribe(lambda o, old: log.append(o.status.name))

svc.add_to_cart("u1", "r1", "m1", 2); svc.add_to_cart("u1", "r1", "m2")
try:
    svc.add_to_cart("u1", "r2", "p"); assert False
except OrderError:
    pass
order = svc.place_order("u1")
assert order.total == 30000
svc.update_status(order.id, S.ACCEPTED)
assert order.rider_id == "near"
try:
    # must go through PREPARING, PICKED_UP
    svc.update_status(order.id, S.DELIVERED); assert False
except OrderError:
    pass
for s in (S.PREPARING, S.PICKED_UP, S.DELIVERED):
    svc.update_status(order.id, s)
assert log == ["PLACED", "ACCEPTED", "PREPARING", "PICKED_UP", "DELIVERED"]
```

**Follow-ups**
- *Cancellation fee after PREPARING?* A `CancellationPolicy` strategy by status; `PREPARING` not in the cancel-allowed set today.
- *Batch two orders to one rider?* Change the rider model to a capacity + list of orders; the assignment strategy considers route overlap.
- *Coupons?* See [cart + coupons](#problem-shopping-cart--coupons) — discount strategies applied in `place_order`.
- *Concurrency?* Two orders accepted at once could pick the same rider → assignment under a lock, or a conditional update on the rider row.

#### Where this design bends first

- **Rider assignment** is the piece most likely to change — nearest rider today, batching or ETA-based scoring tomorrow — which is why it's a strategy and not code inside `place_order`.
- **The status machine** is the piece most likely to be wrong. List the transitions explicitly (`PLACED → ACCEPTED → PREPARING → PICKED_UP → DELIVERED`, cancellation only from some states) and reject everything else; interviewers like to ask "can a delivered order be cancelled?" to see whether the code knows.
- **Menu availability** changes during the order: an item can run out between "add to cart" and "place order", so `place_order` re-validates every line instead of trusting the cart.


## Problem: Ride sharing (Uber-style LLD)

**How often asked:** common · **Builds on:** [Modeling techniques that come up in every problem](lld-oop.md#modeling-techniques-that-come-up-in-every-problem), [Design patterns](lld-oop.md#design-patterns)

**Clarify:** riders request rides with pickup/drop and vehicle type; system picks the nearest available driver of that type within a radius; driver may decline (try the next); trip lifecycle; fare = base + per-km × surge; ratings.

**Entities**
- `Driver(id, vehicle_type, location, status, ratings)` · `Trip(id, rider, driver, pickup, drop, status, fare, declined_by)`.
- `TripStatus`: `ASSIGNED → STARTED → COMPLETED`, `ASSIGNED → CANCELLED`.
- Strategies: `MatchingStrategy` (nearest available), `PricingStrategy` (base + distance × surge), `SurgeStrategy` (demand/supply).

```python
from dataclasses import dataclass, field
from enum import Enum, auto
from itertools import count
from math import dist

class DriverStatus(Enum):
    AVAILABLE = auto()
    ON_TRIP = auto()
    OFFLINE = auto()

class TripStatus(Enum):
    ASSIGNED = auto()
    STARTED = auto()
    COMPLETED = auto()
    CANCELLED = auto()

ALLOWED = {
    TripStatus.ASSIGNED: {TripStatus.STARTED, TripStatus.CANCELLED},
    TripStatus.STARTED: {TripStatus.COMPLETED},
    TripStatus.COMPLETED: set(),
    TripStatus.CANCELLED: set(),
}

class RideError(Exception): ...

@dataclass
class Driver:
    id: str
    vehicle_type: str
    location: tuple[float, float]
    status: DriverStatus = DriverStatus.AVAILABLE
    ratings: list[int] = field(default_factory=list)

    @property
    def rating(self) -> float:
        return sum(self.ratings) / len(self.ratings) if self.ratings else 5.0

@dataclass
class Trip:
    id: int
    rider: str
    driver_id: str
    pickup: tuple[float, float]
    drop: tuple[float, float]
    vehicle_type: str
    status: TripStatus = TripStatus.ASSIGNED
    fare: int | None = None
    declined_by: set[str] = field(default_factory=set)

def nearest_available(drivers, pickup, vehicle_type, exclude, radius):
    options = [d for d in drivers if d.status is DriverStatus.AVAILABLE and d.vehicle_type == vehicle_type
               and d.id not in exclude and dist(d.location, pickup) <= radius]
    return min(options, key=lambda d: (dist(d.location, pickup), -d.rating, d.id), default=None)

def distance_pricing(base: dict[str, int], per_km: dict[str, int]):
    def fare(vehicle_type: str, km: float, surge: float) -> int:
        return round((base[vehicle_type] + per_km[vehicle_type] * km) * surge)
    return fare

class RideService:
    def __init__(self, pricing, match=nearest_available, radius_km: float = 5.0, surge=lambda svc: 1.0):
        self.drivers: dict[str, Driver] = {}
        self.trips: dict[int, Trip] = {}
        self._pricing, self._match, self._radius, self._surge = pricing, match, radius_km, surge
        self._ids = count(1)

    def add_driver(self, d: Driver) -> None: self.drivers[d.id] = d

    def update_location(self, driver_id: str, loc) -> None: self.drivers[driver_id].location = loc

    def request_ride(self, rider: str, pickup, drop, vehicle_type: str) -> Trip:
        driver = self._match(self.drivers.values(), pickup, vehicle_type, set(), self._radius)
        if driver is None:
            raise RideError("no driver nearby")
        trip = Trip(next(self._ids), rider, driver.id, pickup, drop, vehicle_type)
        driver.status = DriverStatus.ON_TRIP                # reserve the driver
        self.trips[trip.id] = trip
        return trip

    def decline(self, trip_id: int) -> Trip:
        trip = self.trips[trip_id]
        if trip.status is not TripStatus.ASSIGNED:
            raise RideError("can only decline an assigned trip")
        old = self.drivers[trip.driver_id]
        old.status = DriverStatus.AVAILABLE
        trip.declined_by.add(old.id)
        nxt = self._match(self.drivers.values(), trip.pickup, trip.vehicle_type, trip.declined_by, self._radius)
        if nxt is None:
            trip.status = TripStatus.CANCELLED
            raise RideError("no other driver available")
        nxt.status, trip.driver_id = DriverStatus.ON_TRIP, nxt.id
        return trip

    def _move(self, trip: Trip, new: TripStatus) -> None:
        if new not in ALLOWED[trip.status]:
            raise RideError(f"{trip.status.name} -> {new.name} not allowed")
        trip.status = new

    def start(self, trip_id: int) -> None: self._move(self.trips[trip_id], TripStatus.STARTED)

    def complete(self, trip_id: int) -> int:
        trip = self.trips[trip_id]
        fare = self._pricing(trip.vehicle_type, dist(trip.pickup, trip.drop), self._surge(self))
        self._move(trip, TripStatus.COMPLETED)
        trip.fare = fare
        driver = self.drivers[trip.driver_id]
        driver.status, driver.location = DriverStatus.AVAILABLE, trip.drop
        return fare

    def cancel(self, trip_id: int) -> None:
        trip = self.trips[trip_id]
        self._move(trip, TripStatus.CANCELLED)
        self.drivers[trip.driver_id].status = DriverStatus.AVAILABLE

    def rate_driver(self, trip_id: int, stars: int) -> None:
        trip = self.trips[trip_id]
        if trip.status is not TripStatus.COMPLETED or not 1 <= stars <= 5:
            raise RideError("invalid rating")
        self.drivers[trip.driver_id].ratings.append(stars)

def demand_surge(svc: RideService) -> float:
    busy = sum(d.status is DriverStatus.ON_TRIP for d in svc.drivers.values())
    return 1.5 if busy / max(1, len(svc.drivers)) >= 0.8 else 1.0

svc = RideService(distance_pricing({"mini": 50, "sedan": 80}, {"mini": 10, "sedan": 15}), surge=demand_surge)
svc.add_driver(Driver("d1", "mini", (0, 1)))
svc.add_driver(Driver("d2", "mini", (0, 3)))
svc.add_driver(Driver("d3", "sedan", (0, 0.5)))
trip = svc.request_ride("r1", (0, 0), (0, 4), "mini")
# nearest mini, not the nearer sedan
assert trip.driver_id == "d1"
svc.decline(trip.id)
assert trip.driver_id == "d2" and svc.drivers["d1"].status is DriverStatus.AVAILABLE
svc.start(trip.id)
# 50 + 10 × 4 km, no surge (1 of 3 busy at completion)
assert svc.complete(trip.id) == 90
svc.rate_driver(trip.id, 4)
assert svc.drivers["d2"].rating == 4.0 and svc.drivers["d2"].location == (0, 4)
try:
    svc.request_ride("r2", (100, 100), (0, 0), "mini"); assert False
except RideError:
    pass
```

**Follow-ups:** driver offers with timeouts (offer state + expiry) · pooled rides · real geo index instead of scanning · concurrency: two requests grabbing the same driver → atomic status flip (lock or conditional update).

#### Matching is the part to defend

Everything else is a lifecycle and some arithmetic; matching is where the design choices live. "Nearest available driver" scanned over a list is fine for the interview, but say what changes at scale: a geo index (grid or geohash) to find nearby drivers, an **offer with a timeout** instead of instant assignment (drivers can decline), and an atomic "available → assigned" flip so two simultaneous requests can't take the same driver. Each of these slots into the `MatchingStrategy` and driver-status code without changing the trip model.

For the distributed version, see [Problem: Ride hailing (Uber / Lyft)](hld-problems.md#problem-ride-hailing-uber--lyft).


## Problem: Customer issue resolution system

**How often asked:** occasional · **Builds on:** [Behavioral](lld-oop.md#behavioral), [Machine-coding: layout, errors, tests](lld-oop.md#machine-coding-layout-errors-tests) · Reported in machine-coding rounds at PhonePe and Atlassian (candidate reports).

**Clarify:** customers raise issues against a transaction (type: payment, mutual fund, gold, insurance); agents have expertise in some types; assign an issue to a free agent with matching expertise, otherwise waitlist it on such an agent; agents resolve issues and automatically pick the next from their waitlist; search issues by email/type; view agents' work history.

**Entities:** `Issue(id, txn_id, type, subject, email, status, agent_id, resolution)` · `Agent(id, name, expertise, current, waitlist, history)` · `AssignmentStrategy` (free-first, then shortest waitlist).

**Invariants:** an agent works on at most one issue; every OPEN issue is either assigned or waiting in exactly one agent's waitlist (or unassignable).

```python
from collections import deque
from dataclasses import dataclass, field
from enum import Enum, auto
from itertools import count

class IssueType(Enum):
    PAYMENT = auto()
    MUTUAL_FUND = auto()
    GOLD = auto()
    INSURANCE = auto()

class IssueStatus(Enum):
    OPEN = auto()
    WAITING = auto()
    IN_PROGRESS = auto()
    RESOLVED = auto()

@dataclass
class Issue:
    id: str
    txn_id: str
    type: IssueType
    subject: str
    email: str
    status: IssueStatus = IssueStatus.OPEN
    agent_id: str | None = None
    resolution: str | None = None

@dataclass
class Agent:
    id: str
    name: str
    expertise: set[IssueType]
    current: str | None = None
    waitlist: deque = field(default_factory=deque)
    history: list[str] = field(default_factory=list)

def free_then_shortest_queue(agents, issue_type):
    capable = [a for a in agents if issue_type in a.expertise]
    if not capable:
        return None
    free = [a for a in capable if a.current is None]
    pool = free or capable
    return min(pool, key=lambda a: (a.current is not None, len(a.waitlist), a.id))

class IssueService:
    def __init__(self, strategy=free_then_shortest_queue):
        self.issues: dict[str, Issue] = {}
        self.agents: dict[str, Agent] = {}
        self._strategy = strategy
        self._issue_ids, self._agent_ids = count(1), count(1)

    def create_issue(self, txn_id, type_, subject, email) -> str:
        issue = Issue(f"I{next(self._issue_ids)}", txn_id, type_, subject, email)
        self.issues[issue.id] = issue
        return issue.id

    def add_agent(self, name, expertise) -> str:
        agent = Agent(f"A{next(self._agent_ids)}", name, set(expertise))
        self.agents[agent.id] = agent
        return agent.id

    def assign_issue(self, issue_id: str) -> str:
        issue = self.issues[issue_id]
        if issue.status is not IssueStatus.OPEN:
            raise ValueError("issue already assigned or closed")
        agent = self._strategy(self.agents.values(), issue.type)
        if agent is None:
            raise LookupError("no agent with this expertise")
        issue.agent_id = agent.id
        if agent.current is None:
            agent.current, issue.status = issue.id, IssueStatus.IN_PROGRESS
        else:
            agent.waitlist.append(issue.id)
            issue.status = IssueStatus.WAITING
        return agent.id

    def resolve_issue(self, issue_id: str, resolution: str) -> None:
        issue = self.issues[issue_id]
        if issue.status is not IssueStatus.IN_PROGRESS:
            raise ValueError("only in-progress issues can be resolved")
        agent = self.agents[issue.agent_id]
        issue.status, issue.resolution = IssueStatus.RESOLVED, resolution
        agent.history.append(issue.id)
        agent.current = None
        if agent.waitlist:                                  # auto-pick next
            nxt = self.issues[agent.waitlist.popleft()]
            agent.current, nxt.status = nxt.id, IssueStatus.IN_PROGRESS

    def get_issues(self, email: str | None = None, type_: IssueType | None = None) -> list[str]:
        return [i.id for i in self.issues.values()
                if (email is None or i.email == email) and (type_ is None or i.type is type_)]

    def work_history(self) -> dict[str, list[str]]:
        return {a.id: list(a.history) for a in self.agents.values()}

svc = IssueService()
i1 = svc.create_issue("T1", IssueType.PAYMENT, "failed", "a@x.com")
i2 = svc.create_issue("T2", IssueType.PAYMENT, "refund", "b@x.com")
i3 = svc.create_issue("T3", IssueType.GOLD, "price", "a@x.com")
a1 = svc.add_agent("Ann", [IssueType.PAYMENT, IssueType.GOLD])
a2 = svc.add_agent("Bob", [IssueType.GOLD])
assert svc.assign_issue(i1) == a1
assert svc.assign_issue(i3) == a2                       # Ann busy; Bob free and capable
assert svc.assign_issue(i2) == a1 and svc.issues[i2].status is IssueStatus.WAITING
svc.resolve_issue(i1, "retried")
assert svc.agents[a1].current == i2                     # auto-picked from waitlist
assert svc.get_issues(email="a@x.com") == [i1, i3]
assert svc.work_history() == {a1: [i1], a2: []}
```

**Follow-ups:** SLA-based priority (waitlist as a heap by deadline) · agent shifts/capacity > 1 · reassign on agent leave · notify customers on status change (Observer).

#### What evaluators look for in this one

This is a real machine-coding prompt, usually with a fixed set of commands to implement in 90 minutes. Evaluators typically check:
- **All commands work end to end**, with a runnable driver — partial but working beats complete but broken.
- **The assignment strategy is swappable** (first-free, least-loaded, round-robin) without touching the service.
- **Waitlist behaviour is right:** resolving an issue automatically pulls the agent's next waiting issue.
- **Clean separation:** models, repositories, services, strategies — not one class with every method.
- **Edge cases:** an issue type no agent can handle, resolving an issue twice, filtering by multiple criteria.


## Problem: Task tracker (Jira-style)

**How often asked:** occasional · **Builds on:** [State machines with a transition table](lld-oop.md#state-machines-with-a-transition-table), [Behavioral](lld-oop.md#behavioral)

A task tracker looks like CRUD, but three things make it a design problem: **workflows differ per project**, every change must be **auditable**, and people **watch** issues and expect notifications.

**Clarify:** projects with keys (PAY, OPS); issues with type, title, status, assignee, priority; status changes follow the project's workflow; comments; history of every change; watchers notified; search with filters. Out of scope: sprints and boards (mention as extensions).

**Entities**
- `Workflow` — allowed transitions between statuses (data, not code, so each project can have its own).
- `Project(key, workflow)` — issues are numbered per project: PAY-1, PAY-2.
- `Issue(key, title, type, status, assignee, priority, watchers)`.
- `Change(issue, field, old, new, by, at)` — append-only history.
- `Tracker` — the service; notifies watchers on every change (Observer). Search takes composable filters (Specification).

```python
from dataclasses import dataclass, field
from itertools import count

class TrackerError(Exception): ...

@dataclass(frozen=True)
class Workflow:
    initial: str
    transitions: dict[str, frozenset[str]]

    def check(self, old: str, new: str) -> None:
        if new not in self.transitions.get(old, frozenset()):
            raise TrackerError(f"can't move {old} → {new}")

SOFTWARE = Workflow("TODO", {"TODO": frozenset({"IN_PROGRESS"}),
                             "IN_PROGRESS": frozenset({"IN_REVIEW", "TODO"}),
                             "IN_REVIEW": frozenset({"DONE", "IN_PROGRESS"}),
                             "DONE": frozenset({"TODO"})})                      # reopen
SIMPLE = Workflow("OPEN", {"OPEN": frozenset({"CLOSED"}), "CLOSED": frozenset({"OPEN"})})

@dataclass
class Issue:
    key: str
    title: str
    type: str
    status: str
    reporter: str
    priority: str = "MEDIUM"
    assignee: str | None = None
    watchers: set[str] = field(default_factory=set)

@dataclass(frozen=True)
class Change:
    key: str
    field: str
    old: object
    new: object
    by: str
    at: int

class Tracker:
    def __init__(self, clock=lambda: 0):
        self._clock = clock
        self._projects: dict[str, tuple[Workflow, count]] = {}
        self.issues: dict[str, Issue] = {}
        self.history: list[Change] = []
        self.notifications: list[tuple[str, str]] = []      # (user, message)

    def create_project(self, key: str, workflow: Workflow) -> None:
        if key in self._projects:
            raise TrackerError("project exists")
        self._projects[key] = (workflow, count(1))

    def create_issue(self, project: str, title: str, type: str, reporter: str, **kw) -> Issue:
        workflow, numbers = self._projects[project]
        issue = Issue(f"{project}-{next(numbers)}", title, type, workflow.initial, reporter, **kw)
        issue.watchers.add(reporter)
        self.issues[issue.key] = issue
        return issue

    def _change(self, issue: Issue, name: str, new, by: str) -> None:
        old = getattr(issue, name)
        setattr(issue, name, new)
        self.history.append(Change(issue.key, name, old, new, by, self._clock()))
        for user in issue.watchers - {by}:                  # don't notify yourself
            self.notifications.append((user, f"{issue.key} {name}: {old} → {new} by {by}"))

    def assign(self, key: str, user: str, by: str) -> None:
        issue = self.issues[key]
        issue.watchers.add(user)
        self._change(issue, "assignee", user, by)

    def transition(self, key: str, new_status: str, by: str) -> None:
        issue = self.issues[key]
        self._projects[key.split("-")[0]][0].check(issue.status, new_status)
        self._change(issue, "status", new_status, by)

    def search(self, *filters) -> list[str]:
        return sorted(k for k, i in self.issues.items() if all(f(i) for f in filters))

status_is = lambda s: lambda i: i.status == s
assigned_to = lambda u: lambda i: i.assignee == u

t = Tracker()
t.create_project("PAY", SOFTWARE)
t.create_project("OPS", SIMPLE)
bug = t.create_issue("PAY", "Refund fails for UPI", "BUG", reporter="asha", priority="HIGH")
t.create_issue("PAY", "Add wallet top-up limit", "TASK", reporter="asha")
ops = t.create_issue("OPS", "Rotate DB password", "TASK", reporter="ravi")
assert (bug.key, ops.key, ops.status) == ("PAY-1", "OPS-1", "OPEN")

t.assign("PAY-1", "vikram", by="asha")
try:
    t.transition("PAY-1", "DONE", by="vikram"); raise AssertionError
except TrackerError:
    pass                                                    # TODO → DONE skips review
t.transition("PAY-1", "IN_PROGRESS", by="vikram")
# a different workflow per project
t.transition("OPS-1", "CLOSED", by="ravi")
assert t.search(status_is("IN_PROGRESS"), assigned_to("vikram")) == ["PAY-1"]
assert ("asha", "PAY-1 status: TODO → IN_PROGRESS by vikram") in t.notifications
assert [c.field for c in t.history if c.key == "PAY-1"] == ["assignee", "status"]
```

**Why it's built this way**
- **Workflows are data.** A transition table per project means a new workflow is configuration, not a new class — the same idea as the order state machines elsewhere in this book, made editable.
- **History is append-only**, written in the same place every change goes through (`_change`), so no code path can update an issue without leaving a record. The current issue is effectively a cache of its history.
- **Notifications go through one place** too; in a real system `_change` would publish an event and a separate notifier would send emails — so a slow mail server never slows down updating an issue.

**Extensions:** custom fields per project (a `dict` of typed field definitions on the project) · sprints (an issue belongs to at most one active sprint; a sprint has start/end) · transition rules ("only the assignee can move to IN_REVIEW", "resolution required to close") as validators attached to transitions · search at scale → an inverted index or a search engine ([Search](caching-and-search.md#search)).


## Problem: Online auction

**How often asked:** occasional · **Builds on:** [Modeling techniques that come up in every problem](lld-oop.md#modeling-techniques-that-come-up-in-every-problem), [Design patterns](lld-oop.md#design-patterns)

**Clarify:** sellers create auctions (start price, minimum increment, end time, optional reserve price); users place bids; seller can't bid; no bids after the end; **anti-sniping**: a bid in the last minute extends the end; closing picks the winner if the reserve is met.

**Invariant:** the highest bid is strictly increasing by at least the increment; bids are accepted only while OPEN and before `ends_at`.

```python
from dataclasses import dataclass, field
from itertools import count
from threading import Lock

class AuctionError(Exception): ...

@dataclass
class Bid:
    user: str
    amount: int
    at: float

@dataclass
class Auction:
    id: int
    item: str
    seller: str
    start_price: int
    increment: int
    ends_at: float
    reserve: int = 0
    bids: list[Bid] = field(default_factory=list)
    closed: bool = False
    winner: str | None = None
    lock: Lock = field(default_factory=Lock, repr=False)

    @property
    def highest(self) -> Bid | None:
        return self.bids[-1] if self.bids else None

class AuctionHouse:
    SNIPE_WINDOW = 60

    def __init__(self, clock):
        self.auctions: dict[int, Auction] = {}
        self._clock, self._ids = clock, count(1)

    def create(self, item, seller, start_price, increment, duration, reserve=0) -> int:
        if start_price <= 0 or increment <= 0 or duration <= 0:
            raise AuctionError("invalid auction parameters")
        a = Auction(next(self._ids), item, seller, start_price, increment, self._clock() + duration, reserve)
        self.auctions[a.id] = a
        return a.id

    def bid(self, auction_id: int, user: str, amount: int) -> None:
        a = self.auctions[auction_id]
        # check-then-act on the highest bid
        with a.lock:
            now = self._clock()
            if a.closed or now >= a.ends_at:
                raise AuctionError("auction ended")
            if user == a.seller:
                raise AuctionError("seller can't bid")
            minimum = a.start_price if a.highest is None else a.highest.amount + a.increment
            if amount < minimum:
                raise AuctionError(f"bid at least {minimum}")
            a.bids.append(Bid(user, amount, now))
            if a.ends_at - now < self.SNIPE_WINDOW:
                a.ends_at = now + self.SNIPE_WINDOW        # anti-sniping extension

    def close(self, auction_id: int) -> str | None:
        a = self.auctions[auction_id]
        with a.lock:
            if self._clock() < a.ends_at:
                raise AuctionError("not over yet")
            if not a.closed:
                a.closed = True
                if a.highest and a.highest.amount >= a.reserve:
                    a.winner = a.highest.user
            return a.winner

now = [0.0]
house = AuctionHouse(clock=lambda: now[0])
aid = house.create("vintage watch", "seller", start_price=1000, increment=100, duration=600, reserve=1500)
house.bid(aid, "u1", 1000)
try:
    house.bid(aid, "u2", 1050); assert False          # below 1000 + 100
except AuctionError:
    pass
house.bid(aid, "u2", 1200)
now[0] = 570                                          # last 30 seconds
house.bid(aid, "u1", 1600)
assert house.auctions[aid].ends_at == 630             # extended
now[0] = 600
try:
    house.close(aid); assert False
except AuctionError:
    pass
now[0] = 630
assert house.close(aid) == "u1"
try:
    house.bid(aid, "u3", 5000); assert False
except AuctionError:
    pass
```

**Follow-ups:** proxy/auto-bidding (each user sets a max; the system bids the minimum needed — Strategy) · notifications when outbid (Observer) · payments and escrow on close · scheduled closing (task scheduler) · scale (bids per auction serialized per auction; shard by auction_id).

#### Hard close vs soft close

eBay auctions end at a fixed time (a "hard close"), which is why **sniping** exists: bidders — often software — place a bid in the last few seconds so others can't respond. Many other auction platforms use a **soft close** instead, extending the end time whenever a bid lands near it, which is what this chapter implements. Neither is wrong: hard closes are predictable for buyers; soft closes tend to extract a price closer to what bidders are really willing to pay. eBay's answer to sniping was **proxy bidding** — you tell the system your maximum and it bids the minimum needed on your behalf — which reduces the advantage of last-second bids.


## Problem: Cricket scoreboard

**How often asked:** occasional (popular in Indian machine-coding rounds) · **Builds on:** [State machines with a transition table](lld-oop.md#state-machines-with-a-transition-table), [Behavioral](lld-oop.md#behavioral)

The trap is storing lots of counters (score, wickets, overs, each batter's runs) and updating all of them on every ball — then a scorer's mistake ("that was a wide, not a dot ball") is painful to undo. The cleaner design: **store the balls, and compute everything else from them.** Undo becomes "remove the last ball".

**Rules that matter for the model**
- An over has 6 **legal** deliveries. Wides and no-balls add 1 extra run each and don't count towards the over.
- Batters swap ends after an odd number of runs, and again at the end of each over.
- A wicket brings the next batter in; the innings ends when the overs run out or there's only one batter left.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Ball:
    runs: int = 0                    # runs off the bat
    extra: str | None = None         # "wide", "no_ball", "bye", "leg_bye"
    extra_runs: int = 0              # byes/leg byes, or runs taken off a wide
    # striker out (run-outs of the other batter: an extension)
    wicket: bool = False

class InningsOver(Exception): ...

class Innings:
    def __init__(self, batting_order: list[str], overs: int):
        self.order, self.max_balls = batting_order, overs * 6
        self.balls: list[Ball] = []

    def add(self, ball: Ball) -> None:
        if self.summary()["complete"]:
            raise InningsOver()
        self.balls.append(ball)

    def undo(self) -> None:
        self.balls.pop()                         # everything else is recomputed

    def summary(self) -> dict:
        striker, non_striker, next_in = self.order[0], self.order[1], 2
        runs = wickets = legal = 0
        batters = {name: [0, 0] for name in self.order}          # runs, balls faced
        for b in self.balls:
            is_legal = b.extra not in ("wide", "no_ball")
            runs += b.runs + b.extra_runs + (0 if is_legal else 1)
            batters[striker][0] += b.runs
            if b.extra != "wide":
                # a no-ball is still faced
                batters[striker][1] += 1
            legal += is_legal
            if b.wicket:
                wickets += 1
                striker = self.order[next_in] if next_in < len(self.order) else None
                next_in += 1
            elif (b.runs + b.extra_runs) % 2:
                striker, non_striker = non_striker, striker       # ran an odd number
            if is_legal and legal % 6 == 0:
                striker, non_striker = non_striker, striker       # end of the over
        complete = legal >= self.max_balls or wickets >= len(self.order) - 1
        return {"score": f"{runs}/{wickets}", "overs": f"{legal // 6}.{legal % 6}",
                "striker": striker, "batters": batters, "complete": complete}

inn = Innings(["Rohit", "Gill", "Kohli"], overs=2)
for ball in [Ball(1), Ball(4), Ball(extra="wide"), Ball(0), Ball(wicket=True), Ball(2), Ball(1)]:
    inn.add(ball)
s = inn.summary()
assert (s["score"], s["overs"], s["striker"]) == ("9/1", "1.0", "Kohli")
assert s["batters"] == {"Rohit": [1, 1], "Gill": [4, 3], "Kohli": [3, 2]}
# the scorer fixes a mistake
inn.undo()
assert (inn.summary()["score"], inn.summary()["overs"]) == ("8/1", "0.5")
```

**Why compute instead of store?** The ball list is the truth; every number on the scoreboard is a view of it. That gives undo for free, makes every statistic consistent with every other, and lets you add new views (run rate, partnership, a bowler's figures) without touching how balls are recorded — event sourcing in miniature. Recomputing 120 balls per update is nothing; for a live service with millions of viewers you'd compute once per ball and push the summary out ([Problem: Notification system](hld-problems.md#problem-notification-system)).

**Extensions:** bowlers (who bowled each over; a bowler can't bowl consecutive overs) · second innings with a target · run-outs of the non-striker (the `Ball` records who is out) · commentary as another view of the same events.


## Problem: Logging framework

**How often asked:** very common · **Builds on:** [Design patterns](lld-oop.md#design-patterns)

**Clarify:** levels (DEBUG < INFO < WARN < ERROR); multiple destinations (console, file, remote); formats (text, JSON); per-module loggers (`app.db`) inheriting settings; must not slow down requests.

**Entities**
- `LogRecord(logger, level, message, ts)`.
- `Formatter` (Strategy): `TextFormatter`, `JsonFormatter`.
- `Handler` (sink) with its own level + formatter; `MemoryHandler` here (stands in for console/file); `AsyncHandler` wraps another handler with a queue + background thread.
- `Logger(name, level, handlers, parent, propagate)` — hierarchy by dotted names; a record goes to this logger's handlers and **propagates** to ancestors (Chain of Responsibility).
- `LogManager.get_logger(name)` — one logger per name (registry/singleton per name).

```python
import json
import queue
import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import IntEnum
from time import time

class Level(IntEnum):
    DEBUG = 10
    INFO = 20
    WARN = 30
    ERROR = 40

@dataclass(frozen=True)
class LogRecord:
    logger: str
    level: Level
    message: str
    ts: float

class Formatter(ABC):
    @abstractmethod
    def format(self, r: LogRecord) -> str: ...

class TextFormatter(Formatter):
    def format(self, r): return f"{r.level.name} {r.logger}: {r.message}"

class JsonFormatter(Formatter):
    def format(self, r): return json.dumps({"level": r.level.name, "logger": r.logger, "msg": r.message})

class Handler(ABC):
    def __init__(self, level: Level = Level.DEBUG, formatter: Formatter | None = None):
        self.level, self.formatter = level, formatter or TextFormatter()
        # lines from threads don't interleave
        self._lock = threading.Lock()

    def handle(self, r: LogRecord) -> None:
        if r.level >= self.level:
            line = self.formatter.format(r)
            with self._lock:
                self.emit(line)

    @abstractmethod
    def emit(self, line: str) -> None: ...

class MemoryHandler(Handler):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.lines: list[str] = []
    def emit(self, line): self.lines.append(line)

class AsyncHandler(Handler):
    """Producer-consumer: callers enqueue; one background thread writes to the inner handler."""
    _STOP = object()

    def __init__(self, inner: Handler, capacity: int = 10_000):
        super().__init__(inner.level, inner.formatter)
        self._inner, self._q, self.dropped = inner, queue.Queue(capacity), 0
        # daemon so a missing close() can't hang exit; close() still drains the queue
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def handle(self, r):
        try:
            self._q.put_nowait(r)                   # never block the request path
        except queue.Full:
            self.dropped += 1

    def emit(self, line): raise NotImplementedError

    def _run(self):
        while (r := self._q.get()) is not self._STOP:
            self._inner.handle(r)

    def close(self):
        self._q.put(self._STOP)
        self._thread.join()

class Logger:
    def __init__(self, name: str, parent: "Logger | None" = None, level: Level | None = None):
        self.name, self.parent, self.level = name, parent, level
        self.handlers: list[Handler] = []
        self.propagate = True

    def effective_level(self) -> Level:
        logger = self
        while logger.level is None:
            logger = logger.parent
        return logger.level

    def log(self, level: Level, message: str) -> None:
        if level < self.effective_level():
            return
        record = LogRecord(self.name, level, message, time())
        logger = self
        while logger:
            for h in logger.handlers:
                h.handle(record)
            if not logger.propagate:
                break
            logger = logger.parent

    def debug(self, m): self.log(Level.DEBUG, m)
    def info(self, m): self.log(Level.INFO, m)
    def warn(self, m): self.log(Level.WARN, m)
    def error(self, m): self.log(Level.ERROR, m)

class LogManager:
    def __init__(self):
        self.root = Logger("root", level=Level.INFO)
        self._loggers = {"root": self.root}
        self._lock = threading.Lock()

    def get_logger(self, name: str) -> Logger:
        with self._lock:
            if name in self._loggers:
                return self._loggers[name]
            parent, parts = self.root, name.split(".")
            for i in range(1, len(parts) + 1):
                key = ".".join(parts[:i])
                if key not in self._loggers:
                    self._loggers[key] = Logger(key, parent)
                parent = self._loggers[key]
            return parent

mgr = LogManager()
everything = MemoryHandler(Level.DEBUG)
errors_json = MemoryHandler(Level.ERROR, JsonFormatter())
mgr.root.handlers += [everything, errors_json]
db = mgr.get_logger("app.db")
db.level = Level.DEBUG
http = mgr.get_logger("app.http")                    # inherits INFO from root
assert mgr.get_logger("app.db") is db and db.parent is mgr.get_logger("app")
db.debug("query took 3ms")
http.debug("dropped")                                 # below effective level
http.error("500 on /orders")
assert everything.lines == ["DEBUG app.db: query took 3ms", "ERROR app.http: 500 on /orders"]
assert json.loads(errors_json.lines[0])["logger"] == "app.http"

sink = MemoryHandler()
async_h = AsyncHandler(sink)
worker = mgr.get_logger("worker"); worker.handlers.append(async_h); worker.propagate = False
for i in range(100):
    worker.info(f"job {i}")
async_h.close()
assert len(sink.lines) == 100 and async_h.dropped == 0
```

**Follow-ups**
- *Log file rotation?* A `RotatingFileHandler` decorator: when size > N, rename and reopen.
- *Queue full policy?* Drop DEBUG/INFO, block or write synchronously for ERROR.
- *Structured context (request_id)?* Thread-local/contextvars context merged into every record.
- *Configuration from file?* A builder/factory reads config and creates handlers/formatters by name.

#### This design is Python's own logging module

The hierarchy (`app` → `app.db`), propagation to parent loggers, per-handler levels and formatters in this chapter mirror Python's standard `logging` module (and Java's Log4j/Logback, which inspired it). If you're asked to design a logger, it's fair to say so — then show you understand *why* each piece exists.

#### The cautionary tale: Log4Shell

In December 2021, a vulnerability in Apache Log4j 2 (CVE-2021-44228, "Log4Shell") let attackers run code on servers just by getting a crafted string logged — for example in a username or HTTP header. Log4j's message lookup feature interpreted `${jndi:ldap://…}` inside log messages and fetched remote content. It affected a huge number of Java applications. The design lesson fits any logging framework: **log messages are data**; the formatter must never interpret or execute their contents.


## Problem: Notification / pub-sub system

**How often asked:** very common · **Builds on:** [Design patterns](lld-oop.md#design-patterns)

**Clarify:** topics; publishers; subscribers; push (callbacks) or pull (consumers read at their own pace)? replay? Ordering? This version is Kafka-like **pull with offsets**, the more common machine-coding ask ("design a message queue").

**Entities**
- `Message(offset, payload, timestamp)`
- `Topic(name, messages)` — append-only log
- `Broker` — creates topics, publishes, tracks **per-subscriber offsets per topic**
- Subscriber is just an ID here; push mode would add a callback per subscriber (Observer)

**Invariants:** messages in a topic are ordered by offset; each subscriber reads each message once unless it resets its offset (replay).

```python
from dataclasses import dataclass
from threading import Lock

@dataclass(frozen=True)
class Message:
    offset: int
    payload: object

class Broker:
    def __init__(self, retention: int | None = None):
        self._topics: dict[str, list[Message]] = {}
        # offset of the first retained message
        self._base: dict[str, int] = {}
        self._offsets: dict[tuple[str, str], int] = {}
        self._retention = retention
        self._lock = Lock()

    def create_topic(self, topic: str) -> None:
        with self._lock:
            if topic in self._topics:
                raise ValueError("topic exists")
            self._topics[topic], self._base[topic] = [], 0

    def subscribe(self, subscriber: str, topic: str, from_beginning: bool = False) -> None:
        with self._lock:
            log = self._log(topic)
            start = self._base[topic] if from_beginning else self._base[topic] + len(log)
            self._offsets[(subscriber, topic)] = start

    def publish(self, topic: str, payload) -> int:
        with self._lock:
            log = self._log(topic)
            offset = self._base[topic] + len(log)
            log.append(Message(offset, payload))
            if self._retention is not None and len(log) > self._retention:
                drop = len(log) - self._retention
                del log[:drop]
                self._base[topic] += drop
            return offset

    def poll(self, subscriber: str, topic: str, max_messages: int = 10) -> list[Message]:
        with self._lock:
            key = (subscriber, topic)
            if key not in self._offsets:
                raise KeyError("not subscribed")
            log, base = self._log(topic), self._base[topic]
            start = max(self._offsets[key], base)     # skip messages lost to retention
            batch = log[start - base: start - base + max_messages]
            self._offsets[key] = start + len(batch)   # auto-commit after read
            return batch

    def seek(self, subscriber: str, topic: str, offset: int) -> None:
        with self._lock:
            if (subscriber, topic) not in self._offsets:
                raise KeyError("not subscribed")
            self._offsets[(subscriber, topic)] = offset

    def _log(self, topic):
        if topic not in self._topics:
            raise KeyError(f"unknown topic {topic}")
        return self._topics[topic]

b = Broker(retention=3)
b.create_topic("orders")
b.subscribe("billing", "orders")
b.publish("orders", "o1"); b.publish("orders", "o2")
b.subscribe("late", "orders")                       # only sees new messages
b.subscribe("audit", "orders", from_beginning=True)
b.publish("orders", "o3")
assert [m.payload for m in b.poll("billing", "orders")] == ["o1", "o2", "o3"]
assert [m.payload for m in b.poll("late", "orders")] == ["o3"]
assert b.poll("billing", "orders") == []
b.seek("billing", "orders", 1)                      # replay
assert [m.payload for m in b.poll("billing", "orders", 1)] == ["o2"]
b.publish("orders", "o4")                           # retention drops o1
assert [m.payload for m in b.poll("audit", "orders")] == ["o2", "o3", "o4"]
```

**Follow-ups**
- *Push delivery?* Subscribers register callbacks; a dispatcher thread per subscriber calls them (a slow subscriber must not block others → per-subscriber queue).
- *At-least-once?* Don't auto-commit: `poll` returns messages, the consumer calls `commit(offset)` after processing. A crash before commit → redelivery.
- *Consumer groups?* Partition the topic; each partition assigned to one consumer in the group.
- *Blocking poll (wait for new messages)?* Condition variable: `poll` waits on `cond` until the log grows; `publish` calls `notify_all`. See [concurrency part](concurrency.md#concurrency-what-gets-asked).
- *Notification-service flavor (email/SMS/push)?* Channels as strategies (`EmailSender`, `SmsSender`) behind a `NotificationSender` interface; user preferences decide channels; retry with backoff; templates.

#### Pull or push?

This chapter builds a **pull** design: subscribers ask for messages from their offset. Push (the broker calls a subscriber's callback) feels simpler but makes the broker responsible for slow and failing subscribers — it needs a queue and a thread per subscriber, retries, and a policy for when a queue fills up. Pull pushes that responsibility to the consumer, which reads at its own pace and can replay by moving its offset. That's why Kafka chose pull; [Problem: In-memory pub-sub with concurrent subscribers](concurrency.md#problem-in-memory-pub-sub-with-concurrent-subscribers) shows the push version with per-subscriber queues.


## Problem: In-memory file system

**How often asked:** common · **Builds on:** [Structural](lld-oop.md#structural), [Files, inodes and links](os.md#files-inodes-and-links) · Reported at Atlassian and Uber (candidate reports).

**Design:** **Composite** — `Directory` and `File` share a `Node` base; a directory holds children by name. Paths are parsed into parts and walked from the root.

**Operations:** `mkdir(path)` (create parents like `mkdir -p`), `write(path, content, append=False)`, `read(path)`, `ls(path)` (sorted names; for a file, just its name), `rm(path)`, `size(path)` (recursive for directories).

```python
class Node:
    def __init__(self, name: str):
        self.name = name

class File(Node):
    def __init__(self, name: str):
        super().__init__(name)
        self.content = ""

    def size(self) -> int:
        return len(self.content)

class Directory(Node):
    def __init__(self, name: str):
        super().__init__(name)
        self.children: dict[str, Node] = {}

    def size(self) -> int:
        return sum(child.size() for child in self.children.values())

class FileSystem:
    def __init__(self):
        self.root = Directory("")

    @staticmethod
    def _parts(path: str) -> list[str]:
        if not path.startswith("/"):
            raise ValueError("path must be absolute")
        return [p for p in path.split("/") if p]

    def _walk(self, parts, create_dirs=False) -> Directory:
        node = self.root
        for part in parts:
            child = node.children.get(part)
            if child is None:
                if not create_dirs:
                    raise FileNotFoundError("/" + "/".join(parts))
                child = node.children[part] = Directory(part)
            if not isinstance(child, Directory):
                raise NotADirectoryError(part)
            node = child
        return node

    def mkdir(self, path: str) -> None:
        self._walk(self._parts(path), create_dirs=True)

    def write(self, path: str, content: str, append: bool = False) -> None:
        *dirs, name = self._parts(path)
        parent = self._walk(dirs, create_dirs=True)
        node = parent.children.get(name)
        if isinstance(node, Directory):
            raise IsADirectoryError(path)
        if node is None:
            node = parent.children[name] = File(name)
        node.content = node.content + content if append else content

    def read(self, path: str) -> str:
        node = self._get(path)
        if not isinstance(node, File):
            raise IsADirectoryError(path)
        return node.content

    def ls(self, path: str) -> list[str]:
        node = self._get(path)
        return [node.name] if isinstance(node, File) else sorted(node.children)

    def rm(self, path: str) -> None:
        *dirs, name = self._parts(path)
        parent = self._walk(dirs)
        if name not in parent.children:
            raise FileNotFoundError(path)
        del parent.children[name]

    def size(self, path: str) -> int:
        return self._get(path).size()

    def _get(self, path: str) -> Node:
        parts = self._parts(path)
        if not parts:
            return self.root
        *dirs, name = parts
        parent = self._walk(dirs)
        if name not in parent.children:
            raise FileNotFoundError(path)
        return parent.children[name]

fs = FileSystem()
fs.mkdir("/a/b")
fs.write("/a/b/notes.txt", "hello")
fs.write("/a/b/notes.txt", " world", append=True)
fs.write("/a/c.txt", "xyz")
assert fs.read("/a/b/notes.txt") == "hello world"
assert fs.ls("/a") == ["b", "c.txt"] and fs.ls("/a/c.txt") == ["c.txt"]
assert fs.size("/a") == 14
fs.rm("/a/b")
assert fs.ls("/a") == ["c.txt"]
try:
    fs.read("/a/b/notes.txt"); assert False
except FileNotFoundError:
    pass
```

**Follow-ups:** `mv` (detach from one parent, attach to another; reject moving a dir into itself) · permissions (owner + mode on `Node`, checked in `_walk`) · search by name/extension (DFS with a filter strategy) · thread safety (one lock for the tree, or a read-write lock since reads dominate).

#### Why Composite fits

Most operations need to treat "a file" and "a directory full of things" the same way: `size()` of a file is its length; of a directory, the sum of its children's sizes. With a shared `Node` base, that recursion is two short methods instead of `if isinstance(...)` checks in every operation. The parts that need care are all in **path handling** — `"/a//b/"`, `.` and `..`, and refusing to `mv` a directory into its own subtree — so write one `_walk(path)` helper and test it hard.


## Problem: Stack Overflow / Q&A

**How often asked:** occasional · **Builds on:** [Design patterns](lld-oop.md#design-patterns)

**Clarify:** users post questions (with tags), answers, comments; upvote/downvote questions and answers (one vote per user per post, changeable); the asker accepts one answer; reputation changes; search by tag/keyword.

**Reputation rules (example):** question upvote +5, answer upvote +10, any downvote −2, accepted answer +15 to the answerer. Changing a vote reverses the old effect first.

```python
from collections import defaultdict
from dataclasses import dataclass, field
from itertools import count

class QAError(Exception): ...

@dataclass
class Post:
    id: int
    author: str
    body: str
    score: int = 0
    comments: list[tuple[str, str]] = field(default_factory=list)

@dataclass
class Question(Post):
    title: str = ""
    tags: set[str] = field(default_factory=set)
    answer_ids: list[int] = field(default_factory=list)
    accepted: int | None = None

@dataclass
class Answer(Post):
    question_id: int = 0

REP = {("Question", 1): 5, ("Answer", 1): 10, ("Question", -1): -2, ("Answer", -1): -2}
ACCEPT_REP = 15

class QA:
    def __init__(self):
        self.reputation: dict[str, int] = defaultdict(int)
        self.posts: dict[int, Post] = {}
        self._votes: dict[tuple[str, int], int] = {}
        self._by_tag: dict[str, set[int]] = defaultdict(set)
        self._ids = count(1)

    def ask(self, user, title, body, tags) -> int:
        q = Question(next(self._ids), user, body, title=title, tags={t.lower() for t in tags})
        self.posts[q.id] = q
        for t in q.tags:
            self._by_tag[t].add(q.id)
        return q.id

    def answer(self, user, question_id, body) -> int:
        q = self.posts.get(question_id)
        if not isinstance(q, Question):
            raise QAError("unknown question")
        a = Answer(next(self._ids), user, body, question_id=question_id)
        self.posts[a.id] = a
        q.answer_ids.append(a.id)
        return a.id

    def comment(self, user, post_id, text) -> None:
        self.posts[post_id].comments.append((user, text))

    def vote(self, user, post_id, value: int) -> None:
        if value not in (1, -1, 0):
            raise QAError("vote must be +1, -1 or 0 (remove)")
        post = self.posts[post_id]
        if post.author == user:
            raise QAError("can't vote on your own post")
        kind = type(post).__name__
        old = self._votes.get((user, post_id), 0)
        if old == value:
            return
        if old:                                         # reverse previous vote
            post.score -= old
            self.reputation[post.author] -= REP[(kind, old)]
        if value:
            post.score += value
            self.reputation[post.author] += REP[(kind, value)]
            self._votes[(user, post_id)] = value
        else:
            self._votes.pop((user, post_id), None)

    def accept(self, user, answer_id) -> None:
        a = self.posts[answer_id]
        q = self.posts[a.question_id]
        if q.author != user:
            raise QAError("only the asker can accept")
        if q.accepted is not None:
            self.reputation[self.posts[q.accepted].author] -= ACCEPT_REP
        q.accepted = answer_id
        self.reputation[a.author] += ACCEPT_REP

    def search(self, tag: str | None = None, keyword: str = "") -> list[int]:
        ids = self._by_tag.get(tag.lower(), set()) if tag else {p for p in self.posts if isinstance(self.posts[p], Question)}
        kw = keyword.lower()
        return sorted(i for i in ids if kw in self.posts[i].title.lower() or kw in self.posts[i].body.lower())

qa = QA()
q = qa.ask("asha", "How does GIL work?", "Threads in CPython...", ["Python", "concurrency"])
a1 = qa.answer("ravi", q, "It's a mutex around bytecode execution")
a2 = qa.answer("meera", q, "Use multiprocessing")
qa.vote("ravi", q, 1); qa.vote("meera", a1, 1); qa.vote("asha", a2, -1)
assert qa.reputation == {"asha": 5, "ravi": 10, "meera": -2}
qa.vote("asha", a2, 1)                                   # change vote: -(-2) + 10
assert qa.reputation["meera"] == 10 and qa.posts[a2].score == 1
qa.accept("asha", a1)
assert qa.reputation["ravi"] == 25
try:
    qa.vote("ravi", a1, 1); assert False
except QAError:
    pass
assert qa.search(tag="python") == [q] and qa.search(keyword="gil") == [q] and qa.search(tag="java") == []
```

**Follow-ups:** badges (Observer on reputation events) · close/duplicate questions (state) · bounty (escrowed reputation) · search ranking (score + recency) · moderation queues.

#### Votes are the tricky part

Store votes as **one row per (user, post)** with a value of +1 or −1, not as counters you increment. Then "change my vote" is: look up the old value, reverse its reputation effect, apply the new one — and a user can never vote twice. The post's score is the sum of its votes (kept as a cached counter for speed, updated in the same operation). Reputation works the same way: an append-only list of reputation events makes it easy to recompute, audit, and award badges by watching the event stream.


## Problem: LRU cache and LFU cache (with TTL)

**How often asked:** very common · **Builds on:** [OOP in depth](lld-oop.md#oop-in-depth), [Modeling techniques that come up in every problem](lld-oop.md#modeling-techniques-that-come-up-in-every-problem)

**Clarify:** capacity; `get` returns value or miss; `put` inserts/updates and evicts when full; O(1) required; thread-safe?

**LRU design:** hashmap `key → node` + **doubly linked list** ordered by recency (head = most recent). Sentinel head/tail nodes remove edge cases. `get`: move node to front. `put`: update or insert at front; if over capacity remove `tail.prev`.

Interviewers usually want the linked list written by hand (not `OrderedDict`):

```python
class _Node:
    __slots__ = ("key", "val", "prev", "next")
    def __init__(self, key=None, val=None):
        self.key, self.val, self.prev, self.next = key, val, None, None

class LRUCache:
    def __init__(self, capacity: int):
        if capacity < 0:
            raise ValueError("capacity must be >= 0")
        self._cap = capacity
        self._map: dict = {}
        self._head, self._tail = _Node(), _Node()          # sentinels
        self._head.next, self._tail.prev = self._tail, self._head

    def _unlink(self, node: _Node) -> None:
        node.prev.next, node.next.prev = node.next, node.prev

    def _push_front(self, node: _Node) -> None:
        node.prev, node.next = self._head, self._head.next
        self._head.next.prev = node
        self._head.next = node

    def get(self, key):
        node = self._map.get(key)
        if node is None:
            return None
        self._unlink(node)
        self._push_front(node)
        return node.val

    def put(self, key, val) -> None:
        if self._cap == 0:
            return
        node = self._map.get(key)
        if node:
            node.val = val
            self._unlink(node)
            self._push_front(node)
            return
        if len(self._map) == self._cap:
            lru = self._tail.prev
            self._unlink(lru)
            del self._map[lru.key]
        node = _Node(key, val)
        self._map[key] = node
        self._push_front(node)

    def keys_most_recent_first(self) -> list:
        out, node = [], self._head.next
        while node is not self._tail:
            out.append(node.key)
            node = node.next
        return out

c = LRUCache(2)
c.put(1, "a"); c.put(2, "b")
assert c.get(1) == "a"                 # 1 becomes most recent
c.put(3, "c")                          # evicts 2
assert c.get(2) is None and c.keys_most_recent_first() == [3, 1]
c.put(1, "A")                          # update moves to front
assert c.get(1) == "A" and c.keys_most_recent_first() == [1, 3]
```

**LFU design (O(1)):**
- `vals: key → (value, freq, expires_at)`
- `freqs: freq → OrderedDict of keys` (LRU order within the same frequency for tie-breaks)
- `min_freq` — the lowest frequency present; eviction pops the oldest key from `freqs[min_freq]`.
- On access: move the key from `freqs[f]` to `freqs[f+1]`; if `freqs[f]` becomes empty and `f == min_freq`, then `min_freq = f + 1`. A new key has freq 1 → `min_freq = 1`.
- **TTL:** store `expires_at`; check lazily on `get`. Active expiry (a min-heap of expiry times or random sampling like Redis) is an extension.

```python
from collections import OrderedDict, defaultdict
from time import monotonic

class LFUCache:
    def __init__(self, capacity: int, clock=monotonic):
        if capacity < 0:
            raise ValueError("capacity must be >= 0")
        self._cap, self._clock = capacity, clock
        # key -> (value, freq, expires_at | None)
        self._vals = {}
        self._freqs = defaultdict(OrderedDict)   # freq -> keys, least recent first
        self._min_freq = 0

    def get(self, key):
        item = self._vals.get(key)
        if item is None:
            return None
        if item[2] is not None and item[2] <= self._clock():
            self._remove(key)                    # lazy expiry
            return None
        self._bump(key)
        return self._vals[key][0]

    def put(self, key, value, ttl: float | None = None) -> None:
        if self._cap == 0:
            return
        expires = None if ttl is None else self._clock() + ttl
        if key in self._vals:
            _, freq, _ = self._vals[key]
            self._vals[key] = (value, freq, expires)
            self._bump(key)
            return
        if len(self._vals) >= self._cap:
            self._evict()
        self._vals[key] = (value, 1, expires)
        self._freqs[1][key] = None
        self._min_freq = 1

    def _bump(self, key):
        value, freq, expires = self._vals[key]
        del self._freqs[freq][key]
        if not self._freqs[freq]:
            del self._freqs[freq]
            if self._min_freq == freq:
                self._min_freq = freq + 1
        self._vals[key] = (value, freq + 1, expires)
        self._freqs[freq + 1][key] = None

    def _remove(self, key):
        _, freq, _ = self._vals.pop(key)
        del self._freqs[freq][key]
        if not self._freqs[freq]:
            del self._freqs[freq]

    def _evict(self):
        if self._min_freq not in self._freqs:    # stale after an expiry removal
            self._min_freq = min(self._freqs)
        key, _ = self._freqs[self._min_freq].popitem(last=False)
        if not self._freqs[self._min_freq]:
            del self._freqs[self._min_freq]
        del self._vals[key]

now = [0.0]
cache = LFUCache(2, clock=lambda: now[0])
cache.put("a", 1); cache.put("b", 2)
assert cache.get("a") == 1           # a: freq 2, b: freq 1
cache.put("c", 3)                    # evicts b (lowest freq)
assert cache.get("b") is None and cache.get("c") == 3
# a: 2, c: 2 -> tie, evict least recent at freq 2 = a
cache.put("d", 4, ttl=5)
assert cache.get("a") is None
now[0] = 6
assert cache.get("d") is None        # expired
assert cache.get("c") == 3
```

**Follow-ups**
- *Thread-safe?* One lock around every public method — even `get` mutates recency, so a read-write lock doesn't help. Higher throughput: a **segmented cache** (N independent caches by `hash(key) % N`, each with its own lock). See the [concurrency part](concurrency.md#problem-thread-safe-lru-cache).
- *LRU vs LFU?* LRU adapts quickly to changing access patterns; LFU protects consistently popular items but old popular items can stick around → age/decay frequencies.
- *Write-back to a DB?* Mark entries dirty; on eviction flush dirty values (decorate the cache with a `on_evict` callback).
- *Distributed?* Consistent hashing across nodes (HLD).

#### What real caches do instead of exact LRU

- **Redis** doesn't keep a global linked list — that would cost memory per key across millions of keys. Its LRU is **approximate**: on eviction it samples a few keys and evicts the best candidate among them (and keeps a small pool of good candidates across samples). Since Redis 4.0 there's also an LFU mode that stores a tiny **logarithmic counter** per key (a probabilistic counter that grows slowly, so 8 bits can represent very large access counts) and **decays** it over time, so yesterday's popular keys eventually become evictable.
- **The Linux page cache** classically uses two lists — "active" and "inactive" — so a one-time scan of a big file doesn't flush the pages that are genuinely hot. Since Linux 6.1, the multi-generational LRU (MGLRU) can replace them with several "generations" of pages, aged in the background, which tracks hotness more precisely.
- **Caffeine** (Java) uses W-TinyLFU: a small "window" LRU for new items plus a frequency sketch to decide whether a newcomer deserves to evict an established entry.

The common thread: exact LRU is easy to code and expensive to run at scale, so production caches approximate it — and add frequency information to resist scans.


## Problem: Key-value store with transactions

**How often asked:** common · **Builds on:** [OOP in depth](lld-oop.md#oop-in-depth), [Modeling techniques that come up in every problem](lld-oop.md#modeling-techniques-that-come-up-in-every-problem)

**Classic machine-coding ask:** `set`, `get`, `delete`, `begin`, `commit`, `rollback`, with **nested** transactions.

**Key idea:** an **undo log** per transaction level. On the first write to a key inside a level, record its old value (or "missing"). Rollback restores those values. Commit merges the level's undo log into its parent (keeping the parent's older value if it already has one), so a later rollback of the parent still restores correctly.

```python
_MISSING = object()

class TransactionalKV:
    def __init__(self):
        self._data: dict = {}
        self._undo: list[dict] = []          # one undo log per open transaction

    def get(self, key):
        return self._data.get(key)

    def set(self, key, value) -> None:
        self._remember(key)
        self._data[key] = value

    def delete(self, key) -> None:
        if key in self._data:
            self._remember(key)
            del self._data[key]

    def begin(self) -> None:
        self._undo.append({})

    def rollback(self) -> None:
        if not self._undo:
            raise RuntimeError("no transaction")
        for key, old in self._undo.pop().items():
            if old is _MISSING:
                self._data.pop(key, None)
            else:
                self._data[key] = old

    def commit(self) -> None:
        if not self._undo:
            raise RuntimeError("no transaction")
        top = self._undo.pop()
        if self._undo:                       # nested: parent must still be able to undo
            parent = self._undo[-1]
            for key, old in top.items():
                parent.setdefault(key, old)

    def _remember(self, key):
        if self._undo and key not in self._undo[-1]:
            self._undo[-1][key] = self._data.get(key, _MISSING)

kv = TransactionalKV()
kv.set("a", 1)
kv.begin()
kv.set("a", 2); kv.set("b", 3)
kv.begin()
kv.delete("a")
kv.rollback()                       # undo inner only
assert kv.get("a") == 2 and kv.get("b") == 3
kv.begin()
kv.set("a", 5)
kv.commit()                         # merged into outer
kv.rollback()                       # undo outer, including merged change
assert kv.get("a") == 1 and kv.get("b") is None
```

**Follow-ups**
- *`count(value)` in O(1)?* Maintain `value → count` alongside `_data`; update it in `set`/`delete` and rollback.
- *Concurrent clients with isolation?* Each client gets its own transaction buffer (writes kept private until commit) + optimistic concurrency check at commit (key versions). That's MVCC-lite.
- *Undo log vs copy-on-begin?* Copying the whole dict per `begin` is O(n); the undo log is O(keys touched).

#### Not every "transaction" rolls back

Redis has `MULTI`/`EXEC` "transactions", and interviewers sometimes ask how they differ from this design. Redis queues the commands and executes them together without interleaving other clients — but if one command fails at runtime (say, incrementing a string), the others still apply; there's **no rollback**. Isolation without atomicity-on-error. Databases with undo logs (like this chapter's) or MVCC provide real rollback. Knowing this difference is a good sign you understand what "transaction" actually promises.


## Problem: Task scheduler / job scheduler

**How often asked:** common · **Builds on:** [OOP in depth](lld-oop.md#oop-in-depth), [Modeling techniques that come up in every problem](lld-oop.md#modeling-techniques-that-come-up-in-every-problem)

**Clarify:** schedule a task to run after a delay or at a fixed interval; cancel; retry failed tasks a limited number of times; order by run time; ties by insertion order.

**Design**
- Min-heap of `(run_at, seq, task_id)`; `seq` breaks ties deterministically.
- `Task(id, fn, interval, retries_left, retry_delay, max_retries, due)` — `due` is the scheduled time of the current run, so retries don't shift later runs; `retries_left` resets to `max_retries` after each run.
- **Cancel is lazy:** remove from the task map; skip heap entries whose task is gone.
- This version is driven by a **simulated clock** (`run_until(t)`) → fully deterministic. The real-thread version (condition variable + worker thread) is in the [concurrency part](concurrency.md#problem-delayed-task-scheduler).

```python
import heapq
from dataclasses import dataclass
from itertools import count
from typing import Callable

@dataclass
class Task:
    id: int
    fn: Callable[[], None]
    interval: float | None
    retries_left: int
    retry_delay: float
    max_retries: int
    due: float                                              # scheduled time of the current run

class Scheduler:
    def __init__(self):
        self.now = 0.0
        self._heap: list[tuple[float, int, int]] = []
        self._tasks: dict[int, Task] = {}
        self._ids, self._seq = count(1), count()
        self.failures: list[tuple[int, str]] = []

    def schedule(self, fn, delay: float = 0, interval: float | None = None,
                 retries: int = 0, retry_delay: float = 1.0) -> int:
        if delay < 0 or (interval is not None and interval <= 0):
            raise ValueError("invalid timing")
        task = Task(next(self._ids), fn, interval, retries, retry_delay, retries, self.now + delay)
        self._tasks[task.id] = task
        self._push(task.due, task.id)
        return task.id

    def cancel(self, task_id: int) -> bool:
        return self._tasks.pop(task_id, None) is not None

    def _push(self, run_at: float, task_id: int) -> None:
        heapq.heappush(self._heap, (run_at, next(self._seq), task_id))

    def run_until(self, t: float) -> None:
        while self._heap and self._heap[0][0] <= t:
            run_at, _, task_id = heapq.heappop(self._heap)
            task = self._tasks.get(task_id)
            if task is None:
                continue                                    # cancelled
            self.now = run_at
            try:
                task.fn()
            except Exception as exc:
                if task.retries_left > 0:
                    task.retries_left -= 1
                    self._push(run_at + task.retry_delay, task_id)
                    continue
                self.failures.append((task_id, str(exc)))
            task.retries_left = task.max_retries            # fresh retry budget for the next run
            if task.interval is not None and task_id in self._tasks:
                task.due += task.interval                   # from the scheduled time, not the retry
                self._push(task.due, task_id)
            elif task.interval is None:
                self._tasks.pop(task_id, None)
        self.now = t

log = []
s = Scheduler()
s.schedule(lambda: log.append(("b", s.now)), delay=5)
s.schedule(lambda: log.append(("a", s.now)), delay=2)
c = s.schedule(lambda: log.append(("c", s.now)), delay=3)
tick = s.schedule(lambda: log.append(("tick", s.now)), delay=0, interval=4)
s.cancel(c)
attempts = []
def flaky():
    attempts.append(s.now)
    if len(attempts) < 3:
        raise RuntimeError("boom")
s.schedule(flaky, delay=1, retries=2, retry_delay=0.5)
s.schedule(lambda: 1 / 0, delay=6)
s.run_until(9)
assert log == [("tick", 0), ("a", 2), ("tick", 4), ("b", 5), ("tick", 8)]
assert attempts == [1, 1.5, 2.0]                    # 2 retries, then success
assert len(s.failures) == 1 and "division" in s.failures[0][1]
s.cancel(tick)
s.run_until(20)
assert log[-1] == ("tick", 8)

runs, s2 = [], Scheduler()
def always_fails():
    runs.append(s2.now)
    raise RuntimeError("down")
s2.schedule(always_fails, interval=10, retries=1, retry_delay=1)
s2.run_until(35)
assert runs == [0, 1, 10, 11, 20, 21, 30, 31]       # retries reset each run; no drift
```

**Follow-ups:** cron expressions (compute next run with a parser) · priorities (add priority to the heap key) · persistence and multiple nodes (DB table + `SELECT ... FOR UPDATE SKIP LOCKED`, see HLD job scheduler) · long tasks shouldn't block others (hand off to a worker pool).

#### Heaps, timer wheels and hierarchical timer wheels

A min-heap is the textbook structure: O(log n) to add or pop, and it's what Java's `ScheduledThreadPoolExecutor` uses (its `DelayedWorkQueue` is a heap). When you have **millions** of timers that are mostly cancelled before they fire — request timeouts are the classic case — a heap's log n per operation adds up.

A **timing wheel** is a circular array of buckets, one per tick. Adding a timer drops it into the bucket `ticks_from_now % size` in O(1); each tick processes one bucket. **Hierarchical** wheels (seconds wheel, minutes wheel, …) handle long delays without a giant array. The Linux kernel uses a timer wheel for kernel timers, and Kafka uses a hierarchical timing wheel for its "purgatory" of delayed requests (e.g., produce requests waiting for replicas to acknowledge). If an interviewer asks "what if there are 10 million timers?", this is the answer.
