#!/usr/bin/env python3
"""
Mindgage Equation Sorting practice tool.

A terminal simulation of a timed "sort three expressions from largest to
smallest" aptitude task. Standard library only.

Run with:
    python mindgage_practice.py

Modes:
    1 = Practice Mode    (25 questions or 6 minutes, feedback after each)
    2 = Exam Mode        (25 questions or 6 minutes, feedback at the end)
    3 = Continuous Mode  (untimed, endless questions, Q to finish)
    4 = Warm-up Mode     (10 untimed questions with feedback and pace check)
"""

# To Do:
# - Reverse the order so that they must be ranked from smallest to largest (or allow both).

import csv
import itertools
import os
import queue
import random
import sys
import threading
import time
from datetime import datetime

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

TEST_DURATION_SECONDS = 360          # Hard limit for the whole assessment
MAX_QUESTIONS = 25                   # Scoring always assumes 25 questions
VALID_ANSWERS = {"".join(p) for p in itertools.permutations("ABC")}
WARMUP_QUESTIONS = 10                # Length of the warm-up
TARGET_PACE = TEST_DURATION_SECONDS / MAX_QUESTIONS   # 14.4 seconds each
QUIT_KEY = "Q"                       # Ends an untimed session early
RECENT_WINDOW = 10                   # Questions in the "recent average"

# Chance that a question is built around single-decimal-place values.
DECIMAL_QUESTION_RATE = 0.25

# Gap between neighbouring values: (probability, min gap, max gap).
GAP_BANDS = [
    (0.55, 1, 5),     # often 1-5 apart
    (0.30, 5, 10),    # frequently 5-10 apart
    (0.15, 11, 20),   # occasionally larger, easier questions
]


def _pick_symbols():
    """Use proper maths symbols if the terminal can display them."""
    fancy = {"mul": "×", "div": "÷", "sq": "²"}
    plain = {"mul": "x", "div": "/", "sq": "^2"}
    encoding = getattr(sys.stdout, "encoding", None) or "ascii"
    try:
        "".join(fancy.values()).encode(encoding)
        return fancy
    except (UnicodeEncodeError, LookupError):
        return plain


SYMBOLS = _pick_symbols()


# ---------------------------------------------------------------------------
# Numbers and expressions
# ---------------------------------------------------------------------------
# All arithmetic is done in whole "tenths" (e.g. 8.4 is stored as 84). This
# avoids floating point rounding errors, guarantees one decimal place at
# most, and makes tie detection exact.

def format_tenths(tenths, force_decimal=False):
    """Format a tenths value as text, e.g. 84 -> '8.4', 70 -> '7'."""
    sign = "-" if tenths < 0 else ""
    whole, frac = divmod(abs(tenths), 10)
    if frac or force_decimal:
        return f"{sign}{whole}.{frac}"
    return f"{sign}{whole}"


class Operand:
    """A number shown in an expression."""

    def __init__(self, tenths, show_decimal=False):
        self.tenths = tenths
        # A number with a non-zero tenth must always be shown as a decimal.
        self.show_decimal = show_decimal or tenths % 10 != 0

    @property
    def category(self):
        """Category used to check the number-size distribution."""
        if self.show_decimal:
            return "decimal"
        return "single" if self.tenths < 100 else "double"

    def __str__(self):
        return format_tenths(self.tenths, self.show_decimal)


class Expression:
    """One expression (A, B or C) with its displayed text and true value."""

    def __init__(self, text, value_tenths, operands):
        self.text = text
        self.value = value_tenths
        self.operands = operands


class ExpressionBuilder:
    """Builds a simple expression that evaluates exactly to a target value.

    Every builder returns None when it cannot produce a realistic expression
    for the target, so the caller can try another shape.
    """

    MAX_OPERAND = 999  # 99.9 in tenths, so operands never reach three digits

    def build(self, shape, target, decimal_style):
        method = getattr(self, "_" + shape)
        expr = method(target, decimal_style)
        if expr is None:
            return None
        # Safety net: reject anything with a large or non-positive operand.
        if any(not 0 < op.tenths <= self.MAX_OPERAND for op in expr.operands):
            return None
        return expr

    @staticmethod
    def _small_int():
        """Free integer operand: weighted towards a single/two digit mix."""
        if random.random() < 0.35:
            return random.randint(2, 9)
        return random.randint(10, 30)

    def _literal(self, target, decimal_style):
        op = Operand(target, decimal_style and random.random() < 0.5)
        return Expression(str(op), target, [op])

    def _add(self, target, decimal_style):
        if decimal_style:
            if target < 20:
                return None
            a = random.randint(10, min(target - 10, 300))
        else:
            if target % 10 or target < 30:
                return None
            a = self._small_int() * 10
        b = target - a
        if b <= 0:
            return None
        ops = [Operand(a, decimal_style), Operand(b, decimal_style)]
        random.shuffle(ops)
        return Expression(f"{ops[0]} + {ops[1]}", target, ops)

    def _sub(self, target, decimal_style):
        if decimal_style:
            b = random.randint(10, 99)            # 1.0 to 9.9
        else:
            if target % 10:
                return None
            b = self._small_int() * 10
        a = target + b
        ops = [Operand(a, decimal_style), Operand(b, decimal_style)]
        return Expression(f"{ops[0]} - {ops[1]}", target, ops)

    def _mul(self, target, decimal_style):
        mul = SYMBOLS["mul"]
        if decimal_style:
            # Easy decimal products such as 8.5 x 2 or 4.2 x 3.
            ks = [k for k in (2, 3, 4) if target % k == 0]
            if not ks:
                return None
            k = random.choice(ks)
            a = Operand(target // k, show_decimal=True)
            b = Operand(k * 10)
            return Expression(f"{a} {mul} {b}", target, [a, b])
        if target % 10:
            return None
        n = target // 10
        pairs = [(a, n // a) for a in range(2, 13)
                 if n % a == 0 and 2 <= n // a <= 25 and a <= n // a]
        if not pairs:
            return None
        a, b = random.choice(pairs)
        if random.random() < 0.5:
            a, b = b, a
        ops = [Operand(a * 10), Operand(b * 10)]
        return Expression(f"{ops[0]} {mul} {ops[1]}", target, ops)

    def _div(self, target, decimal_style):
        div = SYMBOLS["div"]
        divisors = range(2, 6) if decimal_style else range(2, 10)
        options = [d for d in divisors if target * d <= self.MAX_OPERAND]
        if not options:
            return None
        d = random.choice(options)
        a = Operand(target * d, decimal_style)
        b = Operand(d * 10)
        return Expression(f"{a} {div} {b}", target, [a, b])

    def _square(self, target, decimal_style):
        if target % 10:
            return None
        n = int(round((target // 10) ** 0.5))
        if n * n * 10 != target or not 2 <= n <= 12:
            return None
        op = Operand(n * 10)
        return Expression(f"{op}{SYMBOLS['sq']}", target, [op])


class Question:
    """Three labelled expressions and the correct ranking."""

    def __init__(self, expressions):
        self.expressions = dict(zip("ABC", expressions))
        ranked = sorted(self.expressions, key=lambda k: self.expressions[k].value,
                        reverse=True)
        self.correct_answer = "".join(ranked)

    def values_text(self):
        return [f"{k} = {format_tenths(e.value)}" for k, e in self.expressions.items()]


class QuestionGenerator:
    """Creates realistic questions with close but never equal values."""

    SHAPES = ["literal", "add", "sub", "mul", "div", "square"]
    # squares are chosen deliberately below
    SHAPE_WEIGHTS = [2, 3, 3, 3, 2, 0]

    def __init__(self):
        self.builder = ExpressionBuilder()

    @staticmethod
    def _gap():
        """Draw a gap (whole units) from the target difference bands."""
        r, total = random.random(), 0.0
        for prob, lo, hi in GAP_BANDS:
            total += prob
            if r <= total:
                return random.randint(lo, hi)
        return random.randint(1, 5)

    def _pick_values(self, decimal_q):
        """Pick three distinct target values, in tenths, close together."""
        gaps = []
        for _ in range(2):
            g = self._gap() * 10
            if decimal_q and random.random() < 0.6:
                g += random.choice([-5, -3, -1, 1, 3, 5])   # e.g. 2.5 apart
            gaps.append(max(g, 5))
        if random.random() < 0.25:
            # Build the question around a perfect square such as 8 squared.
            anchor = random.randint(4, 10) ** 2 * 10
        elif decimal_q:
            anchor = random.randint(60, 500)
        else:
            anchor = random.randint(8, 80) * 10
        # Place the anchor as the low, middle or high value.
        position = random.randint(0, 2)
        low = anchor - sum(gaps[:position])
        values = [low, low + gaps[0], low + gaps[0] + gaps[1]]
        # Keep values in a mental-arithmetic range (a square like 10 squared
        # may naturally reach 100).
        if values[0] < 20 or values[2] > max(anchor, 990):
            return None
        return values

    def _build_for(self, value, decimal_q, allow_literal):
        """Try shapes in a weighted random order until one fits the value."""
        decimal_style = decimal_q or value % 10 != 0
        square = self.builder.build("square", value, False)
        if square and random.random() < 0.8:
            return square
        shapes = list(self.SHAPES)
        weights = list(self.SHAPE_WEIGHTS)
        if not allow_literal:
            weights[shapes.index("literal")] = 0
        order = []
        while any(weights):
            pick = random.choices(range(len(shapes)), weights)[0]
            order.append(shapes[pick])
            weights[pick] = 0
        for shape in order:
            expr = self.builder.build(shape, value, decimal_style)
            if expr:
                return expr
        return None

    def generate(self):
        while True:
            decimal_q = random.random() < DECIMAL_QUESTION_RATE
            values = self._pick_values(decimal_q)
            if not values or len(set(values)) != 3:
                continue
            exprs, literals = [], 0
            for v in values:
                expr = self._build_for(
                    v, decimal_q, allow_literal=literals < 1)
                if expr is None:
                    break
                # A bare number (not a square) counts as a literal; allow one
                # per question so most items still need some arithmetic.
                if len(expr.operands) == 1 and SYMBOLS["sq"] not in expr.text:
                    literals += 1
                exprs.append(expr)
            if len(exprs) == 3:
                random.shuffle(exprs)
                return Question(exprs)


# ---------------------------------------------------------------------------
# Timing and input
# ---------------------------------------------------------------------------

class AssessmentTimer:
    """Tracks the fixed overall time limit."""

    def __init__(self, duration):
        self.duration = duration
        self.started_at = None

    def start(self):
        self.started_at = time.monotonic()

    def elapsed(self):
        if self.started_at is None:
            return 0.0
        return min(time.monotonic() - self.started_at, self.duration)

    def remaining(self):
        return max(0.0, self.duration - self.elapsed())

    def expired(self):
        return self.remaining() <= 0


class TimedInput:
    """Reads stdin on a background thread so waits can time out.

    input() blocks with no timeout, and select() does not work on stdin in
    Windows. Reading lines on a daemon thread into a queue works on every
    platform: the main thread waits on the queue with a timeout, so the
    assessment ends exactly on time even mid-typing.
    """

    _EOF = object()

    def __init__(self):
        self._lines = queue.Queue()
        threading.Thread(target=self._reader, daemon=True).start()

    def _reader(self):
        while True:
            line = sys.stdin.readline()
            if not line:                      # Ctrl+D / Ctrl+Z or closed pipe
                self._lines.put(self._EOF)
                return
            self._lines.put(line)

    def read(self, prompt, timeout=None):
        """Return a line, or None if the timeout passed. Raises EOFError."""
        print(prompt, end="", flush=True)
        try:
            line = self._lines.get(timeout=timeout)
        except queue.Empty:
            return None
        if line is self._EOF:
            raise EOFError
        return line.rstrip("\r\n")


# ---------------------------------------------------------------------------
# Scoring and reporting
# ---------------------------------------------------------------------------

class Scorecard:
    """Records each completed question and derives the statistics."""

    def __init__(self):
        self.results = []   # list of (is_correct, seconds)
        self.mistakes = []  # list of (number, question, answer, seconds)

    def record(self, is_correct, seconds, number=None, question=None, answer=None):
        self.results.append((is_correct, seconds))
        if not is_correct and question is not None:
            self.mistakes.append((number, question, answer, seconds))

    @property
    def correct(self):
        return sum(1 for ok, _ in self.results if ok)

    @property
    def answered(self):
        return len(self.results)

    @property
    def incorrect(self):
        return self.answered - self.correct

    @property
    def unanswered(self):
        return max(0, MAX_QUESTIONS - self.answered)

    @property
    def accuracy(self):
        return self.correct / MAX_QUESTIONS * 100

    @property
    def answered_accuracy(self):
        """Accuracy of answered questions only (used in Continuous Mode)."""
        return self.correct / self.answered * 100 if self.answered else 0.0

    def within_pace(self, target=TARGET_PACE):
        """Number of answers given within the target pace."""
        return sum(1 for _, t in self.results if t <= target)

    def recent_average(self, window=RECENT_WINDOW):
        """Average time of the last few answers, or None if no answers."""
        times = [t for _, t in self.results[-window:]]
        return sum(times) / len(times) if times else None

    def timing(self):
        """Average, fastest and slowest response, or None if no answers."""
        times = [t for _, t in self.results]
        if not times:
            return None, None, None
        return sum(times) / len(times), min(times), max(times)


class Report:
    """Builds the end-of-test summary for screen and CSV."""

    LINE = "=" * 50

    def __init__(self, mode_name, scorecard, elapsed_seconds, continuous=False):
        self.timestamp = datetime.now()
        self.continuous = continuous
        avg, fastest, slowest = scorecard.timing()
        minutes = elapsed_seconds / 60
        self.stats = {
            "Timestamp": self.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "Mode": mode_name,
            "Questions Answered": scorecard.answered,
            "Correct Answers": scorecard.correct,
            "Incorrect Answers": scorecard.incorrect,
            "Unanswered Questions": scorecard.unanswered,
            "Score Out Of 25": scorecard.correct,
            "Assessment Accuracy": round(scorecard.accuracy, 1),
            "Average Response Time": self._round(avg),
            "Fastest Response Time": self._round(fastest),
            "Slowest Response Time": self._round(slowest),
            "Questions Per Minute": round(scorecard.answered / minutes, 2)
            if minutes > 0 else 0.0,
        }
        if continuous:
            # Untimed modes: score against answered questions, not 25.
            self.stats.update({
                "Unanswered Questions": None,
                "Score Out Of 25": None,
                "Assessment Accuracy": round(scorecard.answered_accuracy, 1),
            })
            self.stats["Session Length (s)"] = round(elapsed_seconds, 1)
            self.stats[f"Last {RECENT_WINDOW} Average Time"] = \
                self._round(scorecard.recent_average())
            self.stats["Within Target Pace"] = scorecard.within_pace()

    @staticmethod
    def _round(value):
        return round(value, 2) if value is not None else None

    @staticmethod
    def _secs(value):
        return f"{value:.2f} seconds" if value is not None else "N/A"

    def display(self):
        if self.continuous:
            self._display_continuous()
            return
        s = self.stats
        print()
        print(self.LINE)
        print("TEST COMPLETE")
        print(self.LINE)
        print()
        print(f"Mode: {s['Mode']}")
        print()
        print(f"Questions Answered: {s['Questions Answered']}")
        print(f"Correct Answers: {s['Correct Answers']}")
        print(f"Incorrect Answers: {s['Incorrect Answers']}")
        print(f"Unanswered Questions: {s['Unanswered Questions']}")
        print()
        print(f"Score (out of 25): {s['Score Out Of 25']} / 25")
        print()
        print(f"Assessment Accuracy: {s['Assessment Accuracy']:.1f}%")
        print()
        print(
            f"Average Response Time: {self._secs(s['Average Response Time'])}")
        print(
            f"Fastest Response Time: {self._secs(s['Fastest Response Time'])}")
        print(
            f"Slowest Response Time: {self._secs(s['Slowest Response Time'])}")
        print()
        print(
            f"Questions Answered Per Minute: {s['Questions Per Minute']:.2f}")
        print()
        print(self.LINE)

    def _display_continuous(self):
        s = self.stats
        mins, secs = divmod(int(s["Session Length (s)"]), 60)
        print()
        print(self.LINE)
        print(f"{s['Mode'].upper()} COMPLETE")
        print(self.LINE)
        print()
        print(f"Session Length: {mins}:{secs:02d}")
        print()
        print(f"Questions Answered: {s['Questions Answered']}")
        print(f"Correct Answers: {s['Correct Answers']}")
        print(f"Incorrect Answers: {s['Incorrect Answers']}")
        print(f"Accuracy (of answered): {s['Assessment Accuracy']:.1f}%")
        print()
        print(
            f"Average Response Time: {self._secs(s['Average Response Time'])}")
        print(f"Last {RECENT_WINDOW} Average Time: "
              f"{self._secs(s[f'Last {RECENT_WINDOW} Average Time'])}")
        print(
            f"Fastest Response Time: {self._secs(s['Fastest Response Time'])}")
        print(
            f"Slowest Response Time: {self._secs(s['Slowest Response Time'])}")
        print()
        print(
            f"Questions Answered Per Minute: {s['Questions Per Minute']:.2f}")
        print(f"Exam pace target: {MAX_QUESTIONS} questions in "
              f"{TEST_DURATION_SECONDS // 60} minutes = {TARGET_PACE:.1f} seconds each")
        print(f"Answers within target pace: {s['Within Target Pace']} / "
              f"{s['Questions Answered']}")
        print()
        print(self.LINE)

    def save_csv(self, directory=None):
        """Write the summary to results_YYYYMMDD_HHMMSS.csv and return the path."""
        directory = directory or os.path.dirname(os.path.abspath(__file__))
        name = f"results_{self.timestamp.strftime('%Y%m%d_%H%M%S')}.csv"
        path = os.path.join(directory, name)
        row = {k: ("N/A" if v is None else v) for k, v in self.stats.items()}
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(row))
            writer.writeheader()
            writer.writerow(row)
        return path


# ---------------------------------------------------------------------------
# Session control
# ---------------------------------------------------------------------------

class AssessmentSession:
    """Runs one session in Practice, Exam, Continuous or Warm-up mode."""

    MODES = {"1": "Practice", "2": "Exam", "3": "Continuous", "4": "Warm-up"}
    # Question cap per mode (None means unlimited).
    LIMITS = {"Practice": MAX_QUESTIONS, "Exam": MAX_QUESTIONS,
              "Continuous": None, "Warm-up": WARMUP_QUESTIONS}

    def __init__(self, reader=None, generator=None, duration=None):
        self.reader = reader or TimedInput()
        self.generator = generator or QuestionGenerator()
        self.timer = AssessmentTimer(duration or TEST_DURATION_SECONDS)
        self.scorecard = Scorecard()
        self.mode = None

    @property
    def continuous(self):
        return self.mode == "Continuous"

    @property
    def untimed(self):
        """Continuous and Warm-up have no overall time limit."""
        return self.mode in ("Continuous", "Warm-up")

    @property
    def question_limit(self):
        return self.LIMITS.get(self.mode)

    def choose_mode(self):
        print("=" * 50)
        print("MINDGAGE EQUATION SORTING PRACTICE")
        print("=" * 50)
        print("Rank A, B and C from largest to smallest (e.g. ACB).")
        print(f"Modes 1 and 2 last {TEST_DURATION_SECONDS // 60} minutes. "
              "The timer starts with the first question.\n")
        print(f"1 = Practice Mode ({MAX_QUESTIONS} questions)")
        print(f"2 = Exam Mode ({MAX_QUESTIONS} questions)")
        print("3 = Continuous Practice (untimed, enter Q to finish)")
        print(
            f"4 = Warm-up ({WARMUP_QUESTIONS} untimed questions with pace check)")
        while True:
            choice = self.reader.read("\nSelect mode (1, 2, 3 or 4): ").strip()
            if choice in self.MODES:
                self.mode = self.MODES[choice]
                return
            print("Please enter 1, 2, 3 or 4.")

    def _ask(self, number, question):
        """Show a question and return (answer, seconds).

        Returns None on time-out, or QUIT_KEY if Q is entered in an
        untimed mode.
        """
        print("\n" + "-" * 50)
        heading = f"Question {number}"
        if self.question_limit:
            heading += f" of {self.question_limit}"
        if self.untimed:
            print(f"{heading}    (enter {QUIT_KEY} to finish)")
        else:
            left = int(self.timer.remaining())
            print(f"{heading}    Time left: {left // 60}:{left % 60:02d}")
        print("-" * 50)
        for label, expr in question.expressions.items():
            print(f"  {label} = {expr.text}")
        shown_at = time.monotonic()
        prompt = "\nYour ranking (largest to smallest): "
        while True:
            if self.untimed:
                line = self.reader.read(prompt)          # no time limit
            else:
                line = self.reader.read(prompt, timeout=self.timer.remaining())
                if line is None or self.timer.expired():
                    return None
            answer = line.replace(" ", "").upper()
            if self.untimed and answer == QUIT_KEY:
                return QUIT_KEY
            if answer in VALID_ANSWERS:
                return answer, time.monotonic() - shown_at
            extra = f", or {QUIT_KEY} to finish" if self.untimed else ""
            print(
                f"Invalid. Enter one of: ABC, ACB, BAC, BCA, CAB, CBA{extra}.")
            prompt = "Your ranking: "

    def _running_stats(self):
        """Running timing line shown after each answer in Continuous Mode."""
        card = self.scorecard
        avg, fastest, _ = card.timing()
        print(f"\nRunning: {card.correct}/{card.answered} correct | "
              f"Average {avg:.2f}s | Last {RECENT_WINDOW} {card.recent_average():.2f}s"
              f" | Best {fastest:.2f}s")

    @staticmethod
    def _pace_check(seconds):
        """Warm-up: compare this answer's time with the exam pace."""
        diff = seconds - TARGET_PACE
        verdict = (f"on pace ({-diff:.1f}s to spare)" if diff <= 0
                   else f"{diff:.1f}s slower than exam pace")
        print(f"Pace: {seconds:.1f}s vs {TARGET_PACE:.1f}s target, {verdict}")

    @staticmethod
    def _feedback(question, answer, seconds):
        """Practice mode feedback after each answer."""
        print()
        if answer == question.correct_answer:
            print("Correct!")
        else:
            print("Incorrect")
            print(f"\nYour Answer:\n{answer}")
            print(f"\nCorrect Answer:\n{question.correct_answer}")
        print()
        for line in question.values_text():
            print(line)
        if answer == question.correct_answer:
            print("\nCorrect Order:\n" + " > ".join(question.correct_answer))
        print(f"\nTime Taken:\n{seconds:.2f} seconds")

    def _review_mistakes(self):
        """List every incorrectly answered question at the end of a test."""
        mistakes = self.scorecard.mistakes
        print()
        print("INCORRECT ANSWERS REVIEW")
        print("=" * 50)
        if not self.scorecard.answered:
            print("\nNo questions were answered.")
        elif not mistakes:
            print("\nNo incorrect answers. Well done!")
        for number, question, answer, seconds in mistakes:
            print(f"\nQuestion {number}")
            # Show each expression next to its true value.
            width = max(len(e.text) for e in question.expressions.values())
            for label, expr in question.expressions.items():
                print(
                    f"  {label} = {expr.text:<{width}}   = {format_tenths(expr.value)}")
            print(f"  Your Answer: {answer}    Correct Answer: "
                  f"{question.correct_answer}    Time: {seconds:.2f}s")
        print()
        print("=" * 50)

    def run(self):
        self.choose_mode()
        if self.untimed:
            # Untimed: give the timer an effectively unlimited duration so it
            # still measures the session length for the report.
            self.timer = AssessmentTimer(float("inf"))
        self.timer.start()
        number = 0
        ending = "\n\nTime is up! The assessment has ended."
        try:
            while not self.timer.expired():
                # Stop at the mode's question cap (25 in timed modes).
                limit = self.question_limit
                if limit and number >= limit:
                    ending = f"\n\nAll {limit} questions completed."
                    if not self.untimed:
                        ending += " The assessment has ended."
                    break
                number += 1
                question = self.generator.generate()
                result = self._ask(number, question)
                if result is None:
                    break
                if result == QUIT_KEY:
                    ending = f"\n\n{self.mode} finished."
                    break
                answer, seconds = result
                self.scorecard.record(answer == question.correct_answer, seconds,
                                      number, question, answer)
                if self.mode != "Exam":
                    self._feedback(question, answer, seconds)
                if self.mode == "Warm-up":
                    self._pace_check(seconds)
                if self.continuous:
                    self._running_stats()
        except (EOFError, KeyboardInterrupt):
            ending = "\n\nSession ended early."
        print(ending)
        report = Report(self.mode, self.scorecard, self.timer.elapsed(),
                        continuous=self.untimed)
        report.display()
        if not self.continuous:
            self._review_mistakes()
        try:
            path = report.save_csv()
            print(f"Results saved to {path}")
        except OSError as exc:
            print(f"Could not save results CSV: {exc}")


def main():
    try:
        AssessmentSession().run()
    except (EOFError, KeyboardInterrupt):
        # Input closed before a mode was chosen.
        print("\nNo mode selected. Exiting.")


if __name__ == "__main__":
    main()
