"""The Countdown reward of es-at-scale (commit 574a9d13, es_at_scale/reward_function/countdown_grader.py), unchanged in
# numbers are stored as a space-separated string (HeteroES dataset columns are scalars)
logic, as a HeteroES Python reward: total = 0.1 * format_reward("<think>" + response) + answer_reward."""
import re


def _format_reward(response):
    if re.match(r"^<think>.*?<\/think>\n<answer>.*?<\/answer>$", response, re.DOTALL):
        return 1.0
    reward = 0.0
    if re.search(r"<think>.*?<\/think>", response, re.DOTALL):
        reward += 0.1
    if re.search(r"<answer>.*?<\/answer>", response, re.DOTALL):
        reward += 0.5
    return reward


def _answer_reward(response, numbers, target):
    matches = re.findall(r"<answer>(.*?)<\/answer>", response, re.DOTALL)
    if not matches:
        return 0.0
    content = matches[-1].strip()
    if not content or not re.match(r"^[0-9+\-*/() ]+$", content):
        return 0.0
    if sorted(int(n) for n in re.findall(r"\d+", content)) != sorted(numbers):
        return 0.0
    try:
        result = eval(content, {"__builtins__": None}, {})
        if abs(float(result) - float(target)) < 1e-5:
            return 1.0
    except Exception:
        return 0.0
    return 0.0


def esgoc_countdown(completions, rows):
    return [
        0.1 * _format_reward("<think>" + text) + _answer_reward(text, [int(n) for n in str(row["numbers"]).split()], row["target"])
        for text, row in zip(completions, rows)
    ]
