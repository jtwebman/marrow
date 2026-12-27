"""Turns the rules of a language, as CLDR writes them, into weights between those of the root order.

The rules and what they mean: https://www.unicode.org/reports/tr35/tr35-collation.html
Every weight that a rule mentions is a node in a list that's in order. A new one goes in where the rule says, and only when
all the rules are read do the new ones get their numbers, so that they fit between their neighbours.
"""
import re

from collation_root import COMMON, Table

PRIMARY, SECONDARY, TERTIARY, QUATERNARY, IDENTICAL = range(5)
BEFORE = 0x0100
SPACE = " \t\r\n\u0085\u200e\u200f\u2028\u2029"
SYNTAX = set("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~")


class Rules:
    """A tailoring as a list of steps: ('reset', strength, text or place), ('add', strength, before, text, longer) and settings."""

    def __init__(self, find):
        self.find, self.steps, self.settings, self.suppressed = find, [], {}, set()

    def read(self, text):
        i, n = 0, len(text)

        def skip(i):
            while i < n and (text[i] in SPACE or text[i] == "#"):
                if text[i] == "#":
                    while i < n and text[i] not in "\n\r":
                        i += 1
                else:
                    i += 1
            return i

        def word(i):
            out = []
            i = skip(i)
            while i < n:
                c = text[i]
                if c == "'":
                    if text[i + 1] == "'":
                        out.append(0x27)
                        i += 2
                        continue
                    i += 1
                    while text[i] != "'":
                        c, i = escape(i) if text[i] == "\\" else (ord(text[i]), i + 1)
                        out.append(c)
                        # Two quotes inside quotes are one.
                        while text[i:i + 2] == "''":
                            out.append(0x27)
                            i += 2
                    i += 1
                elif c == "\\":
                    c, i = escape(i)
                    out.append(c)
                elif c in SPACE:
                    j = skip(i)
                    if j >= n or text[j] in SYNTAX and text[j] not in "'\\":
                        break
                    i = j
                elif c in SYNTAX:
                    break
                else:
                    out.append(ord(c))
                    i += 1
            return tuple(out), skip(i)

        def escape(i):
            c = text[i + 1]
            if c == "u":
                return int(text[i + 2:i + 6], 16), i + 6
            if c == "U":
                return int(text[i + 2:i + 10], 16), i + 10
            return ord(c), i + 2

        while (i := skip(i)) < n:
            c = text[i]
            if c == "[":
                j = closing(text, i)
                self.setting(text[i + 1:j].strip())
                i = j + 1
            elif c == "&":
                i = skip(i + 1)
                strength = IDENTICAL
                if m := re.compile(r"\[before\s+([123])\]").match(text, i):
                    strength, i = int(m[1]) - 1, skip(m.end())
                if text[i] == "[":
                    j = closing(text, i)
                    self.steps.append(("reset", strength, " ".join(text[i + 1:j].split())))
                    i = j + 1
                else:
                    place, i = word(i)
                    assert place, text[i - 40:i + 40]
                    self.steps.append(("reset", strength, place))
            elif c in "<=":
                m = re.compile(r"<{1,4}|=").match(text, i)
                strength = IDENTICAL if m[0] == "=" else len(m[0]) - 1
                i = m.end()
                if text[i:i + 1] == "*":
                    i = skip(i + 1)
                    while True:
                        run, i = word(i)
                        assert run, text[i - 40:i + 40]
                        for x in run:
                            self.steps.append(("add", strength, (), (x,), ()))
                        if text[i:i + 1] != "-":
                            break
                        end, i = word(i + 1)
                        for x in list(range(run[-1] + 1, end[0] + 1)) + list(end[1:]):
                            self.steps.append(("add", strength, (), (x,), ()))
                        if text[i:i + 1] != "-":
                            break
                        raise ValueError("a range after a range")
                else:
                    got, i = word(i)
                    before, longer = (), ()
                    if text[i:i + 1] == "|":
                        before = got
                        got, i = word(i + 1)
                    if text[i:i + 1] == "/":
                        longer, i = word(i + 1)
                    assert got, ascii(text[i - 40:i + 40])
                    self.steps.append(("add", strength, before, got, longer))
            else:
                raise ValueError(f"what's {ascii(text[i:i + 30])}?")

    def setting(self, text):
        name, _, value = text.partition(" ")
        if name == "import":
            self.read(self.find(value.strip()))
        elif name == "suppressContractions":
            self.suppressed |= characters(value.strip())
            self.steps.append(("suppress", characters(value.strip())))
        elif name not in ("optimize", "normalization"):  # text is always normalised, and nothing needs a hint
            assert name in ("reorder", "caseFirst", "caseLevel", "alternate", "backwards", "strength"), text
            self.settings[name] = value.split() if name == "reorder" else value.strip()


def closing(text, i):
    depth = 0
    while True:
        depth += {"[": 1, "]": -1}.get(text[i], 0)
        if text[i] == "\\":
            i += 1
        elif depth == 0:
            return i
        i += 1


def characters(text):
    """A set such as [a-z \\u1234]."""
    assert text[0] == "[" and text[-1] == "]"
    body = re.sub(r"\\u([0-9A-Fa-f]{4})", lambda m: chr(int(m[1], 16)), text[1:-1]).replace(" ", "")
    out, i = set(), 0
    while i < len(body):
        end = body[i + 2] if body[i + 1:i + 2] == "-" else body[i]
        out |= set(range(ord(body[i]), ord(end) + 1))
        i += 3 if body[i + 1:i + 2] == "-" else 1
    return out


class Node:
    __slots__ = ("strength", "weight", "new", "before2", "before3", "prev", "next", "ce")

    def __init__(self, strength, weight, new=False):
        self.strength, self.weight, self.new = strength, weight, new
        self.before2 = self.before3 = False
        self.prev = self.next = self.ce = None


class Pending:
    """An element whose weights aren't known yet: it's the node's."""

    def __init__(self, node, strength, case=0):
        self.node, self.strength, self.case = node, strength, case


def strength_of(ce):
    if isinstance(ce, Pending):
        return ce.strength
    return PRIMARY if ce[0] else SECONDARY if ce[1] else TERTIARY if ce[2] else IDENTICAL


class Tailoring(Table):
    def __init__(self, root, rules):
        super().__init__(root.chars, root)
        self.root, self.nodes, self.rules = root, {}, rules
        self.list_of(0)
        self.at = None
        for step in rules.steps:
            if step[0] == "reset":
                self.reset(*step[1:])
            elif step[0] == "suppress":
                self.dropped |= step[1]
            else:
                self.add(*step[1:])
        self.number()
        for key in list(self.maps):
            self.maps[key] = [self.settle(ce) for ce in self.maps[key]]
        for key in list(self.after):
            self.after[key] = [self.settle(ce) for ce in self.after[key]]

    # Finding and making nodes.

    def list_of(self, p):
        if p not in self.nodes:
            self.nodes[p] = Node(PRIMARY, p)
        return self.nodes[p]

    @staticmethod
    def insert(prev, node):
        node.prev, node.next = prev, prev.next
        if prev.next:
            prev.next.prev = node
        prev.next = node
        return node

    @staticmethod
    def common(node, strength):
        if node.strength >= strength or not (node.before2 if strength == SECONDARY else node.before3):
            return node
        node = node.next
        while True:
            node = node.next
            if not node.new and node.strength <= strength and node.weight >= COMMON:
                return node

    def weak(self, node, weight, strength):
        if weight == COMMON:
            return self.common(node, strength)
        if 0 < weight < COMMON and not (node.before2 if strength == SECONDARY else node.before3):
            middle = Node(strength, COMMON)
            if strength == SECONDARY:
                middle.before3, node.before3 = node.before3, False
                node.before2 = True
            else:
                node.before3 = True
            low = self.insert(node, Node(strength, weight))
            self.insert(low, middle)
            return low
        at = node
        while following := at.next:
            if following.strength < strength:
                break
            if following.strength == strength and not following.new:
                if following.weight == weight:
                    return following
                if following.weight > weight:
                    break
            at = following
        return self.insert(at, Node(strength, weight))

    def root_node(self, ce, strength):
        node = self.list_of(ce[0])
        if strength >= SECONDARY:
            node = self.weak(node, ce[1], SECONDARY)
            if strength >= TERTIARY:
                node = self.weak(node, ce[2] & 0x3F3F, TERTIARY)
        return node

    def node_for(self, strength):
        while self.at and strength_of(self.at[-1]) > strength:
            self.at.pop()
        if not self.at:
            self.at = [(0, 0, 0)]
        ce = self.at[-1]
        if isinstance(ce, Pending):
            return ce.node
        assert ce[0] >> 24 != 0xE4, "after a character that isn't assigned"
        return self.root_node(ce, strength)

    def add(self, strength, before, text, longer):
        if strength != IDENTICAL:
            node = self.node_for(strength)
            ce = self.at[-1]
            assert strength != PRIMARY or isinstance(ce, Pending) or ce[0], "after what has no primary weight"
            if strength >= SECONDARY:
                node = self.common(node, SECONDARY)
            if strength >= TERTIARY:
                node = self.common(node, TERTIARY)
            while node.next and node.next.strength > strength:
                node = node.next
            node = self.insert(node, Node(strength, None, True))
            self.at[-1] = Pending(node, min(strength, strength_of(ce)))
        self.set_case(text)
        ces = self.at + (self.pending_elements(longer) if longer else [])
        self.set(text, ces, before)

    def pending_elements(self, text):
        # Elements of what the rules added so far are pending ones, which `elements` passes on as they are.
        return [ce for ce in self.elements(text)]

    def set_case(self, text):
        mine = sum(strength_of(ce) == PRIMARY for ce in self.at)
        cases = [ce[2] >> 14 for ce in self.root.elements(text) if ce[0]]
        if mine and len(cases) >= mine:
            last = cases[mine - 1]
            if any(c != last for c in cases[mine:]):
                last = 1
            cases = cases[:mine - 1] + [last]
        cases = iter(cases + [0] * mine)
        for i, ce in enumerate(self.at):
            strength = strength_of(ce)
            case = next(cases) if strength == PRIMARY else 2 if strength == TERTIARY else 0
            if isinstance(ce, Pending):
                self.at[i] = Pending(ce.node, ce.strength, case)
            else:
                self.at[i] = (ce[0], ce[1], ce[2] & 0x3FFF | case << 14)

    def reset(self, strength, place):
        self.at = [self.special(place)] if isinstance(place, str) else list(self.root.markers.get(place) or self.pending_elements(place))
        if strength == IDENTICAL:
            return
        node = self.node_for(strength)
        while node.strength > strength:
            node = node.prev
        if node.strength == strength and node.new:
            node = node.prev
        elif strength == PRIMARY:
            node = self.list_of(self.root.previous_primary(node.weight))
            while node.next:
                node = node.next
        else:
            node = self.common(node, SECONDARY)
            if strength >= TERTIARY:
                node = self.common(node, TERTIARY)
            if node.strength == strength:
                assert node.weight
                weight = self.weight_before(node, strength)
                previous = at = node.prev
                while True:
                    if at.strength < strength:
                        previous = self.insert(previous, Node(strength, weight))
                        break
                    if at.strength == strength and not at.new:
                        if at.weight != weight:
                            previous = self.insert(previous, Node(strength, weight))
                        break
                    at = at.prev
                node = previous
            else:
                node = self.weak(node, self.weight_before(node, strength), strength)
            strength = strength_of(self.at[-1])
        self.at[-1] = Pending(node, strength)

    def weight_before(self, node, strength):
        t = node.weight if node.strength == TERTIARY else COMMON
        while node.strength > SECONDARY:
            node = node.prev
        if node.new:
            return BEFORE
        s = node.weight if node.strength == SECONDARY else COMMON
        while node.strength > PRIMARY:
            node = node.prev
        if node.new:
            return BEFORE
        known = self.root.weights.get(node.weight, {(COMMON, COMMON)})
        if strength == SECONDARY:
            return max([x for x, _ in known if x < s], default=BEFORE)
        return max([y for x, y in known if x == s and y < t], default=BEFORE)

    def special(self, place):
        root = self.root
        ignorable = root.weights[0]
        if place == "last tertiary ignorable":
            return (0, 0, 0)
        if place == "last regular":
            ce, first = (0x82020200, COMMON, COMMON), False
        elif place in ("first primary ignorable", "last primary ignorable"):
            first = place.startswith("first")
            known = [(s, t) for s, t in ignorable if s]
            ce = (0,) + (min(known) if first else max(known))
        elif place in ("first secondary ignorable", "last secondary ignorable"):
            first = place.startswith("first")
            known = [t for s, t in ignorable if not s and t] or [0x3D02]
            ce = (0, 0, min(known) if first else max(known))
        else:
            raise ValueError(place)
        strength = strength_of(ce)
        node = self.root_node(ce, strength)
        if not first:
            while node.next and node.next.strength >= strength:
                node = node.next
            if node.new:
                return Pending(node, strength)
        return ce

    # Giving the nodes their numbers.

    def number(self):
        for start in list(self.nodes.values()):
            p, s = start.weight, COMMON if start.weight else 0
            t, q = s, 0
            new = [False] * 3
            fresh = [None] * 3
            node = start.next
            known = self.root.weights.get(p, {(COMMON, COMMON)})
            while node:
                k = node.strength
                if k == QUATERNARY:
                    q += 1
                    assert q <= 3
                elif not node.new:
                    if k == SECONDARY:
                        s, t = node.weight, 0 if node.weight == 0 else COMMON
                        new[SECONDARY] = False
                    else:
                        t = node.weight
                    new[TERTIARY] = False
                    q = 0
                else:
                    if not new[k]:
                        new[k] = True
                        count = 1
                        at = node.next
                        while at and at.strength >= k and (at.strength > k or at.new):
                            count += at.strength == k
                            at = at.next
                        fresh[k] = iter(self.room(k, p, s, t, new, known, count))
                    if k == PRIMARY:
                        p, s, t = next(fresh[k]), COMMON, COMMON
                        new[SECONDARY] = new[TERTIARY] = False
                    elif k == SECONDARY:
                        s, t = next(fresh[k]), COMMON
                        new[TERTIARY] = False
                    else:
                        t = next(fresh[k])
                    q = 0
                node.ce = (p, s, t | q << 6)
                node = node.next
            start.ce = (start.weight, COMMON, COMMON) if start.weight else (0, 0, 0)

    def room(self, strength, p, s, t, new, known, count):
        if strength == PRIMARY:
            lead = p >> 24
            second = (4, 254) if 0x61 <= lead < 0xE0 else (2, 255)
            return between(p, self.root.next_primary(p), count, 4, [(3, 255), second, (2, 255), (2, 255)])
        if strength == SECONDARY:
            if s == 0:
                low, high = 0x7F00, min(x for x, _ in known if x)
            elif not new[PRIMARY]:
                low, high = s, min([x for x, _ in known if x > s], default=0x8000 if p else 0x10000)
            else:
                low, high = s, COMMON if s == BEFORE else 0x8000
            if low == COMMON:
                low = 0x4500
            return between(low, high, count, 2, [(2, 255), (2, 255)])
        if t == 0:
            low, high = 0x3B00, min([y for x, y in known if x == 0 and y], default=0x4000)
        elif not new[PRIMARY] and not new[SECONDARY]:
            low, high = t, min([y for x, y in known if x == s and y > t], default=0x3C00 if s else 0x4000)
        else:
            low, high = t, COMMON if t == BEFORE else 0x3C00
        return between(low, high, count, 2, [(2, 63), (2, 63)])

    def settle(self, ce):
        if not isinstance(ce, Pending):
            return ce
        p, s, t = ce.node.ce
        return (p, s, t & 0x3FFF | ce.case << 14)


def between(low, high, count, size, digits):
    """The shortest weights there's room for between two others. None may be the start of another, or keys couldn't be read."""
    low_bytes, high_bytes = low.to_bytes(size, "big").rstrip(b"\0"), high.to_bytes(size + 1, "big")[1:].rstrip(b"\0")
    if high >= 1 << 8 * size:
        high_bytes = b"\xff\xff\xff\xff\xff"
    for length in range(1, size + 1):
        weight = first_after(low_bytes, length, digits)
        out = []
        while weight and weight < high_bytes and not high_bytes.startswith(weight):
            out.append(int.from_bytes(weight.ljust(size, b"\0"), "big"))
            if len(out) == count:
                return out
            weight = up(weight, digits)
    raise ValueError(f"no room for {count} between {low:x} and {high:x}")


def up(weight, digits):
    weight = bytearray(weight)
    for i in reversed(range(len(weight))):
        if weight[i] < digits[i][1]:
            weight[i] += 1
            for k in range(len(weight)):
                if weight[k] < digits[k][0]:
                    return bytes(weight[:k]) + bytes(low for low, _ in digits[k:len(weight)])
            return bytes(weight)
        weight[i] = digits[i][0]
    return None


def first_after(low, length, digits):
    """The first weight of so many bytes that's after low and doesn't start with it."""
    if len(low) >= length:
        return up(low[:length], digits)
    start = up(low, digits[:len(low)])
    return start and start + bytes(digits[i][0] for i in range(len(low), length))
