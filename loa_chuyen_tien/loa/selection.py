"""Chọn các đoạn giọng cho một câu từ kho câu đọc liền (unit selection).

Mỗi từ trong câu đọc liền là một ứng viên. Chọn chuỗi ứng viên có tổng chi phí nhỏ nhất
bằng thuật toán Viterbi:
- chi phí ngữ cảnh: từ đứng trước và đứng sau có giống lúc thu không;
- chi phí nối: phổ, độ lớn và pitch ở hai bên chỗ nối lệch nhau bao nhiêu.
Hai từ vốn liền nhau trong cùng một câu thu thì không mất chi phí nối.
"""

from dataclasses import dataclass

import numpy as np

# Âm đầu và âm cuối, xếp theo nhóm có ảnh hưởng gần giống nhau lên âm bên cạnh
_INITIALS = {
    "mui": {"mootj", "nawm", "moots", "lawm", "muwowif", "muwowi", "linh", "nghinf"},
    "bat_huu_thanh": {"ba", "boons", "bayr", "ddoongf", "ddax_nhaanj"},
    "vo_thanh": {"khoong", "hai", "saus", "tams", "chins", "tuw", "trawm", "trieeuj", "tyr"},
}
_FINALS = {
    "mui": {"khoong", "boons", "nawm", "tams", "chins", "lawm", "trawm", "linh", "nghinf", "ddoongf", "ddax_nhaanj"},
    "nguyen_am": {"hai", "ba", "saus", "bayr", "tuw", "muwowif", "muwowi", "trieeuj", "tyr"},
    "tac": {"mootj", "moots"},
}
ISOLATED_COST = 4.0  # chỉ dùng bản đọc rời khi không còn cách khác


@dataclass(frozen=True)
class Token:
    unit: str
    source: str        # tên câu, hoặc tên đơn vị nếu là bản đọc rời
    index: int         # vị trí trong câu
    start: int
    stop: int
    before: str | None  # đơn vị đứng trước và sau lúc thu
    after: str | None
    isolated: bool = False


@dataclass(frozen=True)
class Edge:
    """Đặc điểm âm thanh quanh một vị trí cắt."""

    spectrum: np.ndarray
    level: float  # dB
    f0: float


def _group(groups, unit):
    return next((name for name, members in groups.items() if unit in members), None)


def _context_cost(recorded, wanted, groups):
    if recorded == wanted:
        return 0.0
    if recorded is None or wanted is None:
        return 1.5
    return 0.4 if _group(groups, recorded) == _group(groups, wanted) else 1.0


def target_cost(token, before, after):
    if token.isolated:
        return ISOLATED_COST
    return _context_cost(token.before, before, _FINALS) + _context_cost(token.after, after, _INITIALS)


def are_adjacent(a, b):
    return not a.isolated and a.source == b.source and b.index == a.index + 1


def join_cost(a, b, edge):
    """edge(tên nguồn, vị trí) trả về Edge."""
    if are_adjacent(a, b):
        return 0.0
    left, right = edge(a.source, a.stop), edge(b.source, b.start)
    cost = 0.6 + 0.3 * float(np.sqrt(np.mean((left.spectrum - right.spectrum) ** 2)))
    cost += 0.04 * abs(left.level - right.level)
    if left.f0 > 0 and right.f0 > 0:
        cost += 0.08 * abs(12 * np.log2(left.f0 / right.f0))
    return cost


def select(units, tokens, edge):
    """Trả về danh sách Token, mỗi đơn vị một token."""
    columns = [[t for t in tokens if t.unit == unit] for unit in units]
    costs, back = [], []
    for i, column in enumerate(columns):
        before = units[i - 1] if i else None
        after = units[i + 1] if i + 1 < len(units) else None
        own = np.array([target_cost(t, before, after) for t in column])
        if i == 0:
            costs.append(own)
            continue
        joins = np.array([[join_cost(a, b, edge) for a in columns[i - 1]] for b in column])
        total = joins + costs[-1]
        back.append(total.argmin(axis=1))
        costs.append(own + total.min(axis=1))
    best = int(costs[-1].argmin())
    chosen = [columns[-1][best]]
    for i in range(len(units) - 1, 0, -1):
        best = int(back[i - 1][best])
        chosen.append(columns[i - 1][best])
    return chosen[::-1]
